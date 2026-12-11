"""Bounded, read-only historical context for Simulation."""

from datetime import date

from django.db.models import Q

from ..foundation_models import CoverageRule, GeographyRelation

METRICS = {
    "home_value": ("zhvi_typical_home_value_usd", "usd_home_value"),
    "home_price_index": (
        "fhfa_all_transactions_hpi_1995q1_100",
        "index_1995Q1_equals_100",
    ),
    "rent": ("zori_typical_observed_rent_usd_month", "usd_monthly_rent"),
    "mortgage": ("pmms_30y_fixed_rate_percent", "percent_not_fraction"),
    "inflation": ("cpi_u_sa_1982_84_100", "index_1982_84_equals_100"),
    "regional_income": ("acs_median_household_income_2024_usd", "usd_2024"),
}
NATIONAL = {"mortgage", "inflation"}
COUNTIES = {"49011", "49029", "49035", "49057"}
COUNTY_NAMESPACES = {"us_county_fips", "ugrc_county_fips", "census_county"}
POLICY_CODES = {
    "northstar_municipal_display_reference",
    "northstar_postal_zip_display_reference",
}


def direct_coverage(geography, as_of):
    if geography.level == "county":
        external_code = geography.external_code
        if geography.namespace == "census_county":
            external_code = external_code.removeprefix("0500000US")
        return (
            geography.namespace in COUNTY_NAMESPACES and external_code in COUNTIES,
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
        return None, None
    latest = max(rule.policy.effective_from or date.min for rule in rules)
    active = [
        rule for rule in rules if (rule.policy.effective_from or date.min) == latest
    ]
    if not all(
        rule.display_allowed and not rule.requires_boundary_review for rule in active
    ):
        return False, None
    return True, active[0].policy


def display_geography(geography, as_of):
    allowed, policy = direct_coverage(geography, as_of)
    if allowed is not None or geography.namespace not in {"zillow_city", "zillow_zip"}:
        return (geography, policy, None) if allowed else (None, None, None)
    namespace = {
        "zillow_city": "ugrc_municipality_fips",
        "zillow_zip": "ugrc_approximate_postal_zip",
    }[geography.namespace]
    relations = list(
        GeographyRelation.objects.filter(
            from_geography=geography,
            to_geography__namespace=namespace,
            to_geography__level=geography.level,
            release__dataset__payload_kind="relations",
            release__validation_state="validated",
            release__validated_at__date__lte=as_of,
            relation_kind="customer_display_scope",
            method_code="reviewed_provider_scope",
            review_state__in=("reviewed", "rejected"),
            effective_from__lte=as_of,
        )
        .filter(Q(effective_to__isnull=True) | Q(effective_to__gte=as_of))
        .select_related("to_geography")
        .order_by("-effective_from", "-id")[:2]
    )
    if len(relations) != 1 or relations[0].review_state != "reviewed":
        return None, None, None
    relation = relations[0]
    allowed, policy = direct_coverage(relation.to_geography, as_of)
    return (relation.to_geography, policy, relation) if allowed else (None, None, None)


def covered(geography, as_of):
    target, policy, _ = display_geography(geography, as_of)
    return target is not None, policy


def historical_references(selectors, geography_id, as_of):
    from .query import MarketDataQueryService, day_cutoff

    query = MarketDataQueryService()
    results = []
    for selector in selectors:
        kind, series_id = selector["kind"], selector["series_id"]
        result = query.get_latest_observation(
            kind,
            series_id,
            as_of,
            geography_id=geography_id,
            published_at=day_cutoff(as_of),
        )
        if result["status"] == "available":
            result["series_id"] = series_id
            result["geography"]["id"] = int(result["geography"]["id"])
            result["release_id"] = int(result["release_id"])
            if result["coverage_policy_id"] is not None:
                result["coverage_policy_id"] = int(result["coverage_policy_id"])
            result["role"] = "historical_context"
            result["observation_date"] = result.pop("reference_date")
        else:
            result = {
                "kind": kind,
                "series_id": series_id,
                "status": "unavailable",
                "reason": "no_eligible_published_observation",
            }
        results.append(result)
    return results
