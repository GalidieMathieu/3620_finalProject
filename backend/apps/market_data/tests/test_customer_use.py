from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.market_data.foundation_models import (
    CoveragePolicy,
    CoverageRule,
    GeographyRelation,
)
from apps.market_data.models import (
    DataArtifact,
    DatasetPublication,
    Geography,
    MarketMetric,
    MarketSeries,
    ReleaseArtifact,
    ReleaseUseDecision,
)
from apps.market_data.services.customer_use import customer_permission, usage_allowed
from apps.market_data.services.query import MarketDataQueryService
from apps.market_data.services.simulation_references import display_geography
from apps.market_data.tests.helpers import (
    add_artifact,
    make_fixture,
    make_observation,
    make_release,
    publish_for_test,
    validate_release,
)


class CustomerUseTests(TestCase):
    def test_fully_qualified_census_ids_cover_only_approved_whole_counties(self):
        today = timezone.localdate()
        cases = (
            ("census_county", "0500000US49011", True),
            ("census_county", "0500000US49029", True),
            ("census_county", "0500000US49035", True),
            ("census_county", "0500000US49057", True),
            ("census_county", "49057", True),
            ("census_county", "0500000US49049", False),
            ("census_county", "0500000US49005", False),
            ("census_county", "1600000US49011", False),
            ("ugrc_county_fips", "0500000US49011", False),
        )
        for namespace, external_code, allowed in cases:
            with self.subTest(namespace=namespace, external_code=external_code):
                geography = Geography(
                    namespace=namespace, external_code=external_code, level="county"
                )
                self.assertEqual(
                    display_geography(geography, today)[0] is not None, allowed
                )

    def test_metadata_requires_explicit_boolean_approval(self):
        for metadata in (
            {},
            {"publication_approved": False},
            {"publication_approved": 1},
            {"publication_approved": True, "usage_restriction": "research_only"},
        ):
            self.assertFalse(usage_allowed(metadata))
        self.assertTrue(usage_allowed({"publication_approved": True}))
        self.assertTrue(
            usage_allowed({"publication_approved": True, "usage_restriction": "public"})
        )

    def test_old_internal_pointer_requires_current_and_historical_customer_approval(
        self,
    ):
        from apps.market_data.models import DataSource, MarketDataset

        provider = DataSource.objects.create(
            code="fred", name="Synthetic FRED fixture", access_method="local"
        )
        dataset = MarketDataset.objects.create(
            source=provider, code="fred_cpiaucsl", name="Synthetic CPI"
        )
        release = make_release(dataset, "synthetic-review")
        geo = Geography.objects.create(
            namespace="nation",
            external_code="US",
            boundary_version="test",
            name="United States",
            level="nation",
        )
        metric = MarketMetric.objects.create(
            code="cpi_u_sa_1982_84_100",
            name="CPI",
            definition="Synthetic CPI",
            unit="index_1982_84_equals_100",
            measurement_type="level",
        )
        series = MarketSeries.objects.create(
            dataset=dataset,
            metric=metric,
            geography=geo,
            frequency="monthly",
            source_series_key="test-cpi",
            segment_code="test",
            seasonal_adjustment="test",
            methodology_code="test",
        )
        make_observation(release, series)
        original = DataArtifact.objects.create(
            sha256="a" * 64,
            storage_path="sha256/synthetic-cpi",
            kind="raw_source",
            content_type="text/csv",
            size_bytes=100,
            original_filename="synthetic.csv",
            source_url="https://fred.stlouisfed.org/series/CPIAUCSL",
        )
        ReleaseArtifact.objects.create(
            release=release, artifact=original, role="source_input"
        )
        manifest = add_artifact(release, "manifest", "manifest")
        add_artifact(release, "prepared_observations", "prepared")
        release.validation_state = "validated"
        release.validated_at = timezone.now()
        release.validation_summary = {
            "scope_id": "national_benchmarks_v1",
            "manifest_sha256": manifest.artifact.sha256,
        }
        release.save()
        old_event = publish_for_test(release)
        query = MarketDataQueryService()
        self.assertEqual(
            query.get_latest_observation("inflation", series.pk)["status"],
            "unavailable",
        )
        self.assertEqual(
            query.get_available_series("inflation", timezone.localdate())["series"], []
        )
        options = dict(
            fingerprint=release.release_fingerprint,
            reviewer="test-reviewer",
            evidence_reference="SYNTHETIC-TEST-only",
            attribution="Synthetic attribution",
            stdout=StringIO(),
        )
        call_command("market_publish_reviewed", "approve", release.pk, **options)
        self.assertFalse(ReleaseUseDecision.objects.exists())
        call_command(
            "market_publish_reviewed", "approve", release.pk, apply=True, **options
        )
        decision = ReleaseUseDecision.objects.get()
        visible = query.get_latest_observation("inflation", series.pk)
        self.assertEqual(visible["status"], "available")
        self.assertEqual(visible["customer_use"]["decision_id"], str(decision.pk))
        self.assertIsNone(customer_permission(release, old_event.activated_at))
        allowed_at = timezone.now()
        self.assertEqual(
            query.get_latest_observation(
                "inflation", series.pk, published_at=allowed_at
            )["status"],
            "available",
        )
        call_command(
            "market_publish_reviewed", "approve", release.pk, apply=True, **options
        )
        self.assertEqual(ReleaseUseDecision.objects.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReleaseUseDecision.objects.filter(pk=decision.pk).update(approved=False)
        call_command(
            "market_publish_reviewed", "revoke", release.pk, apply=True, **options
        )
        self.assertEqual(
            query.get_latest_observation(
                "inflation", series.pk, published_at=allowed_at
            )["status"],
            "unavailable",
        )
        self.assertEqual(DatasetPublication.objects.get().active_release_id, release.pk)

    def test_review_command_rejects_unverified_sources(self):
        _, _, _, _, _, release = make_fixture()
        validate_release(release)
        with self.assertRaises(CommandError):
            call_command(
                "market_publish_reviewed",
                "approve",
                release.pk,
                fingerprint=release.release_fingerprint,
                reviewer="test",
                evidence_reference="test-only",
                attribution="test",
                apply=True,
            )
        self.assertFalse(ReleaseUseDecision.objects.exists())

    def test_reviewed_geography_relation_serves_only_exact_display_scope(self):
        _, dataset, _, _, _, policy_release = make_fixture()
        provider = Geography.objects.create(
            namespace="zillow_city",
            external_code="6909",
            name="Synthetic city",
            level="city",
            boundary_version="provider-test",
        )
        official = Geography.objects.create(
            namespace="ugrc_municipality_fips",
            external_code="12345",
            name="Synthetic city",
            level="city",
            boundary_version="official-test",
        )
        policy = CoveragePolicy.objects.create(
            code="northstar_municipal_display_reference",
            version="synthetic",
            release=policy_release,
            description="Synthetic geographic fixture",
        )
        rule = CoverageRule.objects.create(
            policy=policy,
            geography=official,
            display_allowed=True,
            requires_boundary_review=False,
        )
        today = timezone.localdate()
        self.assertIsNone(display_geography(provider, today)[0])
        from apps.market_data.models import MarketDataset

        relations = MarketDataset.objects.create(
            source=dataset.source,
            code="synthetic-relations",
            name="Synthetic mapping",
            payload_kind="relations",
        )
        release = make_release(relations, "synthetic-geography")
        evidence = add_artifact(release, "prepared_relations", "prepared").artifact
        add_artifact(release, "manifest", "manifest")
        relation = GeographyRelation.objects.create(
            release=release,
            from_geography=provider,
            to_geography=official,
            relation_kind="customer_display_scope",
            method_code="reviewed_provider_scope",
            review_state="reviewed",
            effective_from=today,
            evidence_artifact=evidence,
        )
        self.assertIsNone(display_geography(provider, today)[0])
        release.validation_state = "validated"
        release.validated_at = timezone.now()
        release.save()
        self.assertEqual(
            display_geography(provider, today), (official, policy, relation)
        )
        self.assertEqual(rule.property_eligibility_state, "not_assessed")
        metric = MarketMetric.objects.create(
            code="zhvi_typical_home_value_usd",
            name="Home value",
            definition="Synthetic ZHVI",
            unit="usd_home_value",
            measurement_type="level",
        )
        series = MarketSeries.objects.create(
            dataset=dataset,
            metric=metric,
            geography=provider,
            frequency="monthly",
            source_series_key="test-zhvi",
            segment_code="test",
            seasonal_adjustment="test",
            methodology_code="test",
        )
        numerics = make_release(dataset, "test-customer-zhvi")
        make_observation(numerics, series)
        numerics.validation_summary = {"publication_approved": True}
        validate_release(numerics)
        publish_for_test(numerics)
        query = MarketDataQueryService()
        latest = query.get_latest_observation(
            "home_value", series.pk, geography_id=official.pk
        )
        self.assertEqual(latest["status"], "available")
        self.assertEqual(latest["geography"]["id"], str(provider.pk))
        self.assertEqual(latest["display_relation_id"], str(relation.pk))
        discovered = query.get_available_series(
            "home_value", today, geography_id=official.pk
        )
        self.assertEqual(
            [item["series_id"] for item in discovered["series"]], [str(series.pk)]
        )
        rule.display_allowed = False
        rule.save()
        self.assertIsNone(display_geography(provider, today)[0])
        self.assertEqual(
            query.get_latest_observation(
                "home_value", series.pk, geography_id=official.pk
            )["status"],
            "unavailable",
        )
