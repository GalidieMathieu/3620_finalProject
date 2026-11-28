"""Bounded, read-only historical context for Simulation."""

from datetime import date, datetime, time

from django.db.models import Q, Subquery
from django.utils import timezone

from ..foundation_models import CoverageRule
from ..models import DatasetPublication, MarketObservation

METRICS = {
    "home_value": ("zhvi_typical_home_value_usd", "usd_home_value"),
    "rent": ("zori_typical_observed_rent_usd_month", "usd_monthly_rent"),
    "mortgage": ("pmms_30y_fixed_rate_percent", "percent_not_fraction"),
    "inflation": ("cpi_u_sa_1982_84_100", "index_1982_84_equals_100"),
    "regional_income": ("acs_median_household_income_2024_usd", "usd_2024"),
}
NATIONAL = {"mortgage", "inflation"}
COUNTIES = {"49011", "49029", "49035", "49057"}
COUNTY_NAMESPACES = {"us_county_fips", "ugrc_county_fips"}
POLICY_CODES = {
    "northstar_municipal_display_reference",
    "northstar_postal_zip_display_reference",
}


def covered(geography, as_of):
    if geography.level == "county":
        return (
            geography.namespace in COUNTY_NAMESPACES
            and geography.external_code in COUNTIES,
            None,
        )
    if geography.level not in {"city", "zip"}:
        return False, None
    # Effective dated rules may revoke older coverage. Conflicting latest rules
    # with the same effective date are treated conservatively.
    rules = list(
        CoverageRule.objects.filter(geography=geography, policy__code__in=POLICY_CODES)
        .filter(
            Q(policy__effective_from__isnull=True)
            | Q(policy__effective_from__lte=as_of)
        )
        .filter(
            Q(policy__effective_to__isnull=True) | Q(policy__effective_to__gte=as_of)
        )
        .select_related("policy")
        .order_by("-policy__effective_from", "-policy_id")
    )
    if not rules:
        return False, None
    latest = max(rule.policy.effective_from or date.min for rule in rules)
    active = [
        rule for rule in rules if (rule.policy.effective_from or date.min) == latest
    ]
    if not all(
        rule.display_allowed and not rule.requires_boundary_review for rule in active
    ):
        return False, None
    return True, active[0].policy


def historical_references(selectors, geography_id, as_of):
    cutoff = timezone.make_aware(datetime.combine(as_of, time.max))
    published = DatasetPublication.objects.filter(activated_at__lte=cutoff).values(
        "active_release_id"
    )
    results = []
    for selector in selectors:
        kind, series_id = selector["kind"], selector["series_id"]
        code, unit = METRICS[kind]
        entry = {
            "kind": kind,
            "series_id": series_id,
            "status": "unavailable",
            "reason": "no_eligible_published_observation",
        }
        rows = (
            MarketObservation.objects.filter(
                series_id=series_id,
                series__metric__code=code,
                series__metric__unit=unit,
                series__is_active=True,
                series__dataset__active=True,
                release_id__in=Subquery(published),
                release__validation_state="validated",
                reference_date__lte=as_of,
            )
            .filter(Q(period_end__isnull=True) | Q(period_end__lte=as_of))
            .filter(
                Q(release__source_published_at__lte=cutoff)
                | Q(
                    release__source_published_at__isnull=True,
                    release__first_seen_at__lte=cutoff,
                )
            )
            .select_related(
                "release",
                "series__metric",
                "series__geography",
                "series__dataset__source",
            )
            .order_by("-reference_date")
        )
        if kind in NATIONAL:
            rows = rows.filter(
                series__geography__level="nation",
                series__geography__external_code="US",
                series__geography__namespace__in=("nation", "fred_nation"),
            )
        elif geography_id is None:
            results.append(entry)
            continue
        else:
            rows = rows.filter(series__geography_id=geography_id)

        row = rows.first()
        if row:
            series, release = row.series, row.release
            restrictions = release.validation_summary
            if (
                restrictions.get("usage_restriction")
                in {"research_only", "internal_only"}
                or restrictions.get("publication_approved") is False
            ):
                results.append(entry)
                continue
            geo = series.geography
            allowed, policy = (True, None) if kind in NATIONAL else covered(geo, as_of)
            if allowed:
                metric = series.metric
                entry = {
                    "kind": kind,
                    "series_id": series_id,
                    "status": "available",
                    "role": "historical_context",
                    "value": row.value,
                    "unit": metric.unit,
                    "metric": metric.code,
                    "definition": metric.definition,
                    "frequency": series.frequency,
                    "segment": series.segment_code,
                    "seasonal_adjustment": series.seasonal_adjustment,
                    "methodology": series.methodology_code,
                    "validation_status": row.validation_status,
                    "geography": {
                        "id": geo.pk,
                        "name": geo.name,
                        "level": geo.level,
                        "namespace": geo.namespace,
                        "code": geo.external_code,
                        "boundary_version": geo.boundary_version,
                    },
                    "geography_role": (
                        "national_benchmark"
                        if kind in NATIONAL
                        else "selected_geography"
                    ),
                    "coverage_policy_id": policy.pk if policy else None,
                    "coverage_policy_version": policy.version if policy else None,
                    "observation_date": row.reference_date,
                    "period_start": row.period_start,
                    "period_end": row.period_end,
                    "source": series.dataset.source.code,
                    "source_name": series.dataset.source.name,
                    "dataset": series.dataset.code,
                    "release_id": release.pk,
                    "release_fingerprint": release.release_fingerprint,
                    "preparation_version": release.preparation_version,
                    "source_published_at": release.source_published_at,
                    "available_at": release.source_published_at
                    or release.first_seen_at,
                    "availability_basis": (
                        "source_published"
                        if release.source_published_at
                        else "first_seen"
                    ),
                }
        results.append(entry)
    return results
