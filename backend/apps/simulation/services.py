"""Orchestration and immutable, owner-scoped scenario storage."""

import hashlib
import json
from pathlib import Path

from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.generics import get_object_or_404

from apps.market_data.services.simulation_references import historical_references

from .engine import CONVENTIONS_VERSION, ENGINE_VERSION, simulate
from .models import MarketInput, Revision, Run, Scenario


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
            for name in ("engine.py", "finance.py")
        }
    )


def resolve(configuration):
    scenario = configuration["scenario"]
    return historical_references(
        scenario["references"],
        scenario.get("geography_id"),
        configuration["start_period"],
    )


def comparison(data):
    common = {key: value for key, value in data.items() if key != "scenarios"}
    scenarios = []
    for scenario in data["scenarios"]:
        configuration = {**common, "scenario": scenario}
        scenarios.append(simulate(configuration, resolve(configuration)))
    return {
        "schema_version": common["schema_version"],
        "opening": scenarios[0]["opening"],
        "scenarios": scenarios,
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
        result = simulate({**common, "scenario": scenario}, references)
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
        "earliest_feasible_month": earliest,
        "earliest_sustainable_month": earliest_sustainable,
        "candidates": candidates,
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


def revision_run(revision):
    run = (
        Run.objects.filter(
            revision=revision, owner_user_id=revision.owner_user_id, status="succeeded"
        )
        .order_by("-id")
        .first()
    )
    if not run:
        raise Conflict("This revision has no completed simulation run.")
    return run


def append_revision(scenario, number, configuration, references):
    result = simulate(configuration, references)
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
            observed = reference["observation_date"]
            MarketInput.objects.create(
                revision=revision,
                owner_user_id=scenario.owner_user_id,
                input_key=reference["kind"],
                series_id=reference["series_id"],
                release_id=reference["release_id"],
                start_on=observed,
                end_on=observed,
                selection_version="published-context/1",
                resolution_role="context_reference",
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
        run_summary=frozen(
            {"metrics": result["summary"], "warnings": result["warnings"]}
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
    pins = resolve(configuration) if references is None else references
    scenario = Scenario.objects.create(
        owner_user=owner,
        name=name,
        scenario_type=configuration["scenario"]["strategy"],
        state="saved",
    )
    return append_revision(scenario, 1, configuration, pins)


@transaction.atomic
def edit_scenario(owner, pk, *, name=None, configuration=None):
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
    configuration, pins = saved_inputs(revision)
    run = revision_run(revision)
    if (
        run.engine_version != ENGINE_VERSION
        or run.conventions_version != CONVENTIONS_VERSION
        or run.engine_artifact_sha256 != engine_digest()
        or run.configuration_sha256 != revision.input_sha256
    ):
        raise Conflict("This revision requires its original calculation engine.")
    return simulate(configuration, pins)


@transaction.atomic
def erase_scenario(owner, pk):
    scenario = get_object_or_404(owned_scenarios(owner).select_for_update(), pk=pk)
    try:
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("SELECT current_setting('northstar.owner_erasure', true)")
            previous = cursor.fetchone()[0]
            cursor.execute("SELECT set_config('northstar.owner_erasure', 'true', true)")
            scenario.delete()
            cursor.execute(
                "SELECT set_config('northstar.owner_erasure', %s, true)",
                [previous or ""],
            )
    except ProtectedError as error:
        raise Conflict(
            "Remove dependent saved comparisons before deleting this scenario."
        ) from error
