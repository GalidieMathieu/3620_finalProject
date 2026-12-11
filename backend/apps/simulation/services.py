"""Orchestration and immutable, owner-scoped scenario storage."""

import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.generics import get_object_or_404

from apps.market_data.services.simulation_references import historical_references
from apps.market_data.services.analytics import historical_rates, month_number
from apps.market_data.models import DatasetRelease
from apps.market_data.services.customer_use import customer_permission
from apps.market_data.services.forecast_artifacts import read_forecast
from apps.market_data.services.query import MarketDataQueryService, day_cutoff

from .engine import CONVENTIONS_VERSION, ENGINE_VERSION, simulate
from .models import Comparison, ComparisonItem, MarketInput, Revision, RuleEvidence, Run, Scenario


class Conflict(APIException):
    status_code = 409
    default_code = "scenario_conflict"
    default_detail = "The requested scenario operation cannot be completed."


def frozen(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder, allow_nan=False))


def digest(value):
    canonical = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def engine_digest():
    directory = Path(__file__).parent
    return digest(
        {
            name: hashlib.sha256(
                (directory / name).read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for name in ("engine.py", "finance.py", "rental.py")
        }
    )


def resolve(configuration):
    scenario = configuration["scenario"]
    as_of = configuration["start_period"]
    pins = historical_references(
        scenario["references"],
        scenario.get("geography_id"),
        as_of,
    )
    query = MarketDataQueryService()
    for selection in scenario.get("historical_assumptions", ()):
        kind = selection["kind"]
        history = query.get_history_as_published(
            kind,
            selection["series_id"],
            day_cutoff(as_of),
            date(max(1, as_of.year - selection["lookback_years"]), as_of.month, 1),
            as_of - timedelta(days=1) if as_of > date.min else as_of,
            geography_id=scenario.get("geography_id"),
        )
        method = selection.get("method", "historical_reference")
        if method == "evaluated_forecast":
            horizon = int(selection["forecast_horizon"])
            forecast = read_forecast(history)
            proposal = {
                "status": "unavailable",
                "reason": forecast.get("reason", "forecast_origin_mismatch"),
                "model_version": forecast.get("model_version"),
            }
            candidate = None
            if forecast["status"] == "available":
                origin = date.fromisoformat(forecast["forecast_origin"])
                if month_number(as_of) == month_number(origin) + 1:
                    with localcontext() as context:
                        context.prec = 40
                        growth = Decimal(
                            forecast["horizons"][str(horizon)][
                                "forecast_growth_fraction"
                            ]
                        )
                        candidate = (1 + growth) ** (Decimal(12) / horizon) - 1
                    proposal = {
                        "status": "available",
                        "forecast_horizon": horizon,
                        "first_observation": next(
                            row["reference_date"]
                            for row in history["observations"]
                            if month_number(row["reference_date"])
                            == month_number(
                                date.fromisoformat(forecast["first_period"])
                            )
                        ),
                        "last_observation": history["observations"][-1][
                            "reference_date"
                        ],
                        "calculation_version": "forecast-equivalent-rate/1",
                        "methodology": "Annual-equivalent rate applied over evaluated forecast horizon.",
                        "model_version": forecast["model_version"],
                        "forecast": forecast,
                    }
        else:
            proposal = historical_rates(history)
            candidate = proposal.get("rates", {}).get(selection["tier"])
        floor = Decimal("-0.20") if kind == "inflation" else Decimal("-0.99")
        if candidate is not None:
            if not floor <= candidate <= 1:
                proposal.update(
                    status="unavailable", reason="outside_supported_rate_range"
                )
                candidate = None
            else:
                candidate = candidate.quantize(Decimal("0.00000001"))
        pins.append(
            {
                **{
                    key: value
                    for key, value in history.items()
                    if key != "observations"
                },
                **proposal,
                "kind": kind,
                "role": "derived_assumption",
                "series_id": str(selection["series_id"]),
                "method": method,
                "tier": selection["tier"],
                "proposed_value": candidate,
            }
        )
    return pins


def calculate(configuration, references):
    growth = configuration["growth"].copy()
    forecast_growth = {}
    provenance = {
        key: {
            "value": value,
            "source_type": "manual",
            "unit": "effective_annual_fraction",
        }
        for key, value in growth.items()
    }
    requests = {
        item["kind"]: item
        for item in configuration["scenario"].get("historical_assumptions", ())
    }
    for pin in references:
        if pin.get("role") != "derived_assumption":
            continue
        kind = pin["kind"]
        override = requests[kind].get("override")
        candidate = pin["proposed_value"]
        method = pin.get("method", "historical_reference")
        if override is not None:
            growth[kind] = override
        elif candidate is not None and method == "evaluated_forecast":
            forecast_growth[kind] = {
                "rate": Decimal(candidate),
                "months": pin["forecast_horizon"],
            }
        elif candidate is not None:
            growth[kind] = Decimal(candidate)
        provenance[kind] = {
            **pin,
            "value": growth[kind],
            "unit": "effective_annual_fraction",
            "source_type": (
                "manual_override"
                if override is not None
                else method if candidate is not None else "manual_fallback"
            ),
            "user_overrode": override is not None,
        }
        if kind in forecast_growth:
            provenance[kind].update(
                value=Decimal(candidate),
                long_term_planning_value=growth[kind],
                applied_months=pin["forecast_horizon"],
            )
    effective = {**configuration, "growth": growth}
    if forecast_growth:
        effective["forecast_growth"] = forecast_growth
    result = simulate(effective, references)
    result["growth_provenance"] = provenance
    return result


def comparison(data):
    common = {key: value for key, value in data.items() if key != "scenarios"}
    scenarios = []
    resolved = {}
    for scenario in data["scenarios"]:
        configuration = {**common, "scenario": scenario}
        key = digest(
            frozen(
                {
                    name: scenario.get(name)
                    for name in ("references", "historical_assumptions", "geography_id")
                }
            )
        )
        if key not in resolved:
            resolved[key] = resolve(configuration)
        scenarios.append(calculate(configuration, resolved[key]))
    baseline = scenarios[0]["summary"]
    return {
        "schema_version": common["schema_version"],
        "opening": scenarios[0]["opening"],
        "scenarios": scenarios,
        "differences_from_first": [
            {
                "scenario_key": scenario["scenario_key"],
                **{
                    key: scenario["summary"][key] - baseline[key]
                    for key in (
                        "net_worth",
                        "liquid_assets",
                        "ending_debt",
                        "home_equity",
                        "total_housing_economic_cost",
                        "total_housing_transaction_costs",
                    )
                },
                "same_effective_growth": scenario["assumption_snapshot"]["growth"]
                == scenarios[0]["assumption_snapshot"]["growth"]
                and scenario["assumption_snapshot"].get("forecast_growth")
                == scenarios[0]["assumption_snapshot"].get("forecast_growth"),
                "same_growth_methods": all(
                    assumption["source_type"]
                    == scenarios[0]["growth_provenance"][kind]["source_type"]
                    for kind, assumption in scenario["growth_provenance"].items()
                ),
            }
            for scenario in scenarios[1:]
        ],
    }


def purchase_timing(data):
    common = {
        key: value
        for key, value in data.items()
        if key not in ("purchase_months", "scenario")
    }
    references = resolve(data)
    candidates = []
    for month in sorted(data["purchase_months"]):
        scenario = {
            **data["scenario"],
            "strategy": "scheduled",
            "purchase_month": month,
            "key": f"purchase-{month}",
        }
        result = calculate({**common, "scenario": scenario}, references)
        candidates.append(
            {
                "purchase": result["purchase_attempts"][0],
                "summary": result["summary"],
                "warnings": result["warnings"],
            }
        )
    earliest = next(
        (
            item["purchase"]["month"]
            for item in candidates
            if item["purchase"]["status"] == "feasible"
        ),
        None,
    )
    earliest_sustainable = next(
        (
            item["purchase"]["month"]
            for item in candidates
            if item["purchase"].get("sustainable_over_horizon")
        ),
        None,
    )
    return {
        "schema_version": common["schema_version"],
        "engine_version": ENGINE_VERSION,
        "opening": result["opening"],
        "assumption_snapshot": data,
        "market_references": references,
        "growth_provenance": result["growth_provenance"],
        "earliest_feasible_month": earliest,
        "earliest_sustainable_month": earliest_sustainable,
        "candidates": candidates,
    }


def risk_summary(result):
    ending, rows, summary = result["ending"], result["timeline"], result["summary"]
    assets = ending["net_worth"] + ending["total_liabilities"]
    return {
        "net_worth": summary["net_worth"],
        "liquidity": {
            "liquid_assets": ending["liquid_assets"],
            "minimum_cash": summary["minimum_cash"],
            "minimum_emergency_months": min(
                (
                    row["emergency_months"]
                    for row in rows
                    if row["emergency_months"] is not None
                ),
                default=None,
            ),
        },
        "cash_flow": {
            "worst_monthly_cash_flow": min(row["cash_flow"] for row in rows),
            "months_with_negative_cash_flow": sum(row["cash_flow"] < 0 for row in rows),
            "months_with_shortfall": summary["months_with_shortfall"],
        },
        "leverage": {
            "ending_debt": ending["total_liabilities"],
            "mortgage": ending["mortgage_balance"],
        },
        "concentration": {
            "primary_home_share_of_assets": (
                ending["property_value"] / assets if assets else None
            ),
            "all_property_share_of_assets": (
                (ending["property_value"] + ending["rental_property_value"]) / assets
                if assets
                else None
            ),
        },
        "financing": {
            "purchase_month": summary["purchase_month"],
            "purchase_sustainable": summary["purchase_sustainable"],
        },
        "model_uncertainty": {"probability_estimates": "unavailable"},
        "operations": {
            "rental_management_hours_supplied": any(
                statement["management_hours"] is not None
                for row in rows
                for statement in row["rental_operations"].values()
            ),
            "ending_rental_debt": ending["rental_mortgage_balance"],
        },
        "goals": result["goals"],
        "warnings": result["warnings"],
    }


def sensitivity(data):
    configuration = data["configuration"]
    references = resolve(configuration)
    baseline = calculate(configuration, references)
    cases = []
    for case, variant in data["variants"]:
        result = calculate(variant, references)
        cases.append(
            {
                "key": case["key"],
                "changes": {key: value for key, value in case.items() if key != "key"},
                "risk": risk_summary(result),
                "growth_provenance": result["growth_provenance"],
                "net_worth_difference": result["summary"]["net_worth"]
                - baseline["summary"]["net_worth"],
                "liquid_assets_difference": result["summary"]["liquid_assets"]
                - baseline["summary"]["liquid_assets"],
            }
        )
    return {
        "schema_version": configuration["schema_version"],
        "data_kind": "hypothetical_stress",
        "engine_version": ENGINE_VERSION,
        "base": risk_summary(baseline),
        "cases": cases,
    }


def owned_scenarios(owner):
    return Scenario.objects.filter(owner_user=owner, state="saved")


def latest_revision(scenario, number=None):
    owned = Revision.objects.filter(
        scenario=scenario, owner_user_id=scenario.owner_user_id, sealed_at__isnull=False
    )
    if number is not None:
        return get_object_or_404(owned, revision_number=number)
    revision = owned.order_by("-revision_number").first()
    if not revision:
        raise Conflict("This scenario has no sealed revision.")
    return revision


def revision_run(revision, *, include_snapshot=False):
    queryset = Run.objects.filter(
        revision=revision, owner_user_id=revision.owner_user_id, status="succeeded"
    )
    if not include_snapshot:
        queryset = queryset.defer("result_snapshot")
    run = queryset.order_by("-id").first()
    if not run:
        raise Conflict("This revision has no completed simulation run.")
    return run


def append_revision(scenario, number, configuration, references):
    result = calculate(configuration, references)
    snapshot, pinned = frozen(configuration), frozen(references)
    snapshot_hash = digest({"configuration": snapshot, "market_references": pinned})
    started = timezone.now()
    revision = Revision.objects.create(
        scenario=scenario,
        owner_user_id=scenario.owner_user_id,
        revision_number=number,
        as_of=configuration["start_period"],
        horizon_months=configuration["horizon_months"],
        base_currency="USD",
        input_schema_version=configuration["schema_version"],
        input_sha256=snapshot_hash,
        household_snapshot=snapshot["baseline"],
        property_snapshot=snapshot["scenario"].get("home", {}),
        assumptions={"configuration": snapshot},
        input_provenance={
            "market_references": pinned,
            "baseline": "user_input",
            "growth": "assumption",
            "home": "user_input_or_assumption",
        },
        coverage_policy_id=next(
            (
                row["coverage_policy_id"]
                for row in pinned
                if row.get("coverage_policy_id")
            ),
            None,
        ),
    )
    for reference in references:
        if reference["status"] == "available":
            derived = reference.get("role") == "derived_assumption"
            start = (
                reference["first_observation"]
                if derived
                else reference["observation_date"]
            )
            end = reference["last_observation"] if derived else start
            MarketInput.objects.create(
                revision=revision,
                owner_user_id=scenario.owner_user_id,
                input_key=(
                    f'assumption-{reference["kind"]}' if derived else reference["kind"]
                ),
                series_id=reference["series_id"],
                release_id=reference["release_id"],
                start_on=start,
                end_on=end,
                selection_version=(
                    reference["calculation_version"]
                    if derived
                    else "published-context/1"
                ),
                resolution_role=(
                    "derived_assumption" if derived else "context_reference"
                ),
                missing_period_policy="unavailable",
            )
    revision.sealed_at = timezone.now()
    revision.save(update_fields=["sealed_at"])
    run = Run.objects.create(
        revision=revision,
        owner_user_id=scenario.owner_user_id,
        status="succeeded",
        engine_version=ENGINE_VERSION,
        engine_artifact_sha256=engine_digest(),
        conventions_version=CONVENTIONS_VERSION,
        configuration_sha256=snapshot_hash,
        started_at=started,
        finished_at=timezone.now(),
        result_snapshot=frozen(result),
        run_summary=frozen(
            {
                "metrics": result["summary"],
                "warnings": result["warnings"],
                "growth_provenance": result["growth_provenance"],
            }
        ),
    )
    return describe(scenario, revision, run)


def describe(scenario, revision, run):
    return {
        "id": scenario.pk,
        "name": scenario.name,
        "strategy": revision.assumptions.get("configuration", {})
        .get("scenario", {})
        .get("strategy"),
        "created_at": scenario.created_at,
        "updated_at": scenario.updated_at,
        "revision": revision.revision_number,
        "run_id": run.pk,
        "run_at": run.finished_at,
        "engine_version": run.engine_version,
        "conventions_version": run.conventions_version,
        "configuration_sha256": revision.input_sha256,
        "configuration": revision.assumptions.get("configuration"),
        "market_references": revision.input_provenance.get("market_references", []),
        "summary": run.run_summary,
    }


@transaction.atomic
def save_scenario(owner, name, configuration, references=None):
    lock_owner(owner)
    pins = resolve(configuration) if references is None else references
    if references is not None:
        release_ids = {
            int(pin["release_id"]) for pin in pins if pin["status"] == "available"
        }
        releases = DatasetRelease.objects.filter(pk__in=release_ids).select_related(
            "dataset"
        )
        now = timezone.now()
        if len(releases) != len(release_ids) or any(
            customer_permission(
                release, now, configuration=release.dataset.configuration
            )
            is None
            for release in releases
        ):
            raise Conflict(
                "A pinned market release is unavailable for a new calculation. Create a scenario with current market inputs."
            )
    scenario = Scenario.objects.create(
        owner_user=owner,
        name=name,
        scenario_type=configuration["scenario"]["strategy"],
        state="saved",
    )
    return append_revision(scenario, 1, configuration, pins)


@transaction.atomic
def edit_scenario(owner, pk, *, name=None, configuration=None):
    lock_owner(owner)
    scenario = get_object_or_404(owned_scenarios(owner).select_for_update(), pk=pk)
    previous = latest_revision(scenario)
    if name is not None:
        scenario.name = name
    scenario.updated_at = timezone.now()
    fields = ["name", "updated_at"]
    if configuration is not None:
        scenario.scenario_type = configuration["scenario"]["strategy"]
        fields.append("scenario_type")
    scenario.save(update_fields=fields)
    if configuration is None:
        return describe(scenario, previous, revision_run(previous))
    return append_revision(
        scenario, previous.revision_number + 1, configuration, resolve(configuration)
    )


def saved_inputs(revision):
    from .serializers import SimulationInput

    snapshot = revision.assumptions.get("configuration")
    pins = revision.input_provenance.get("market_references", [])
    if (
        snapshot is None
        or digest({"configuration": snapshot, "market_references": pins})
        != revision.input_sha256
    ):
        raise Conflict(
            "This revision does not have a verifiable simulation-v1 snapshot."
        )
    serializer = SimulationInput(data=snapshot)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data, pins


def replay(revision):
    run = revision_run(revision, include_snapshot=True)
    if run.configuration_sha256 != revision.input_sha256:
        raise Conflict("This run does not match the sealed revision.")
    if run.result_snapshot is not None:
        return run.result_snapshot
    configuration, pins = saved_inputs(revision)
    if (
        run.engine_version != ENGINE_VERSION
        or run.conventions_version != CONVENTIONS_VERSION
        or run.engine_artifact_sha256 != engine_digest()
    ):
        raise Conflict("This revision requires its original calculation engine.")
    return calculate(configuration, pins)


def lock_owner(owner):
    get_object_or_404(get_user_model().objects.select_for_update(), pk=owner.pk, is_active=True)


@transaction.atomic
def save_comparison(owner, data):
    lock_owner(owner)
    common = {key: value for key, value in data.items() if key not in ("name", "labels", "scenarios")}
    record = Comparison.objects.create(
        owner_user=owner, name=data["name"], comparison_policy_version="equal-start/1",
        compatibility_summary={"same_opening_resources": True, "same_start_period": True, "same_horizon": True},
    )
    for position, (label, scenario) in enumerate(zip(data["labels"], data["scenarios"])):
        member = save_scenario(owner, label, {**common, "scenario": scenario})
        ComparisonItem.objects.create(
            owner_user=owner, comparison=record, run_id=member["run_id"],
            role="baseline" if position == 0 else "alternative", display_order=position,
        )
    return record


def describe_comparison(owner, pk):
    comparison = get_object_or_404(Comparison, owner_user=owner, pk=pk)
    members = ComparisonItem.objects.filter(
        comparison=comparison, owner_user=owner, run__owner_user=owner,
        run__revision__owner_user=owner, run__revision__scenario__owner_user=owner,
    ).select_related("run__revision__scenario").order_by("display_order")[:11]
    results = []
    for item in members:
        run = item.run
        if (
            run.status != "succeeded" or run.result_snapshot is None
            or run.configuration_sha256 != run.revision.input_sha256
        ):
            raise Conflict("A saved comparison member does not have a verified result snapshot.")
        results.append({
            "scenario": describe(run.revision.scenario, run.revision, run),
            "result": run.result_snapshot,
        })
    if not 2 <= len(results) <= 10:
        raise Conflict("This saved comparison has an unsupported member count.")
    return {"id": comparison.pk, "name": comparison.name, "members": results}


def erase_with_snapshot_guards(delete):
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('northstar.owner_erasure', true)")
        previous = cursor.fetchone()[0]
        cursor.execute("SELECT set_config('northstar.owner_erasure', 'true', true)")
        delete()
        cursor.execute(
            "SELECT set_config('northstar.owner_erasure', %s, true)",
            [previous or ""],
        )


@transaction.atomic
def erase_scenario(owner, pk):
    lock_owner(owner)
    scenario = get_object_or_404(owned_scenarios(owner).select_for_update(), pk=pk)
    try:
        erase_with_snapshot_guards(scenario.delete)
    except ProtectedError as error:
        raise Conflict(
            "Remove dependent saved comparisons before deleting this scenario."
        ) from error


def erase_owner_data(owner):
    """Remove private dependents that protect runs or Customer evidence."""
    def delete():
        Comparison.objects.filter(owner_user=owner).delete()
        RuleEvidence.objects.filter(owner_user=owner).delete()
        Scenario.objects.filter(owner_user=owner).delete()

    erase_with_snapshot_guards(delete)
