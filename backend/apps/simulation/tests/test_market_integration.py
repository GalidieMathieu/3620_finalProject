from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.market_data.models import (
    DatasetPublication,
    Geography,
    MarketMetric,
    MarketObservation,
    MarketSeries,
    ReleaseUseDecision,
)
from apps.market_data.prepared_import.errors import ImportRejected
from apps.market_data.services.analytics import month_number, month_start
from apps.market_data.services.publication import publish_release
from apps.market_data.services.query import MarketDataQueryService
from apps.market_data.tests.helpers import make_fixture, make_release, validate_release
from apps.simulation.models import Comparison, MarketInput, Run
from apps.simulation.tests.test_api import API, PASSWORD, config, house


class MarketSimulationTests(TestCase):
    def test_account_erasure_preserves_shared_release_and_other_owners(self):
        publish_release(self.release)
        self.user.set_password(PASSWORD)
        self.user.save(update_fields=["password"])
        self.client.force_login(self.user)
        data = self.strategy()
        scenario = data.pop("scenario")
        self.post("comparisons/", {
            **data, "name": "Private housing choices", "labels": ["Now", "Later"],
            "scenarios": [scenario, {**scenario, "key": "later", "strategy": "scheduled", "purchase_month": 3}],
        }, 201)
        other = get_user_model().objects.create_user("another-planner")
        with self.settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]):
            self.client.force_login(other)
        self.post("scenarios/", {"name": "Other household", "configuration": config()}, 201)
        self.client.force_login(self.user)
        response = self.client.post("/api/customer/delete/", {"password": PASSWORD}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(Run.objects.filter(owner_user_id=self.user.pk).exists())
        self.assertFalse(Comparison.objects.filter(owner_user_id=self.user.pk).exists())
        self.assertTrue(Run.objects.filter(owner_user=other).exists())
        self.assertTrue(DatasetPublication.objects.filter(active_release=self.release).exists())
        self.assertEqual(MarketObservation.objects.filter(release=self.release).count(), 108)

    def test_revocation_keeps_prior_replay_but_blocks_a_new_copy(self):
        publish_release(self.release)
        data = self.strategy()
        data["scenario"]["references"] = [
            {"kind": "home_value", "series_id": str(self.series.pk)}
        ]
        projected = self.post("preview/", data)
        saved = self.post(
            "scenarios/", {"name": "Original", "configuration": data}, 201
        )
        path = f"scenarios/{saved['id']}/"
        self.post(path + "duplicate/", {"name": "Approved copy"}, 201)
        ReleaseUseDecision.objects.create(
            release=self.release,
            approved=False,
            reviewer="synthetic-reviewer",
            evidence_reference="synthetic-revocation",
        )
        self.assertEqual(self.post(path + "run/", {}), projected)
        self.post(path + "duplicate/", {"name": "Unavailable copy"}, 409)

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("synthetic-owner")
        _, cls.dataset, _, _, _, cls.release = make_fixture()
        cls.geo = Geography.objects.create(
            namespace="us_county_fips",
            external_code="49035",
            boundary_version="test",
            level="county",
            name="Synthetic Salt Lake County",
        )
        metric = MarketMetric.objects.create(
            code="zhvi_typical_home_value_usd",
            unit="usd_home_value",
            name="Synthetic value",
            definition="Synthetic typical value",
            measurement_type="level",
        )
        cls.series = MarketSeries.objects.create(
            dataset=cls.dataset,
            metric=metric,
            geography=cls.geo,
            frequency="monthly",
            source_series_key="test-housing",
            segment_code="test",
            seasonal_adjustment="test",
            methodology_code="test",
        )
        cls.start = month_start(month_number(timezone.localdate()) + 1)
        cls.first = month_start(month_number(cls.start) - 108)
        cls.last = cls.start - timedelta(days=1)
        MarketObservation.objects.bulk_create(
            [
                MarketObservation(
                    release=cls.release,
                    series=cls.series,
                    reference_date=month_start(month_number(cls.first) + index),
                    value=(Decimal("100000") * Decimal("1.01") ** index).quantize(
                        Decimal(".00000001")
                    ),
                )
                for index in range(108)
            ]
        )
        cls.release.validation_summary = {"publication_approved": True}
        validate_release(cls.release)

    def setUp(self):
        self.client.force_login(self.user)

    def strategy(self):
        data = config()
        data.update(start_period=str(self.start), horizon_months=6)
        data["scenario"] = {
            "key": "own",
            "strategy": "buy",
            "home": house(),
            "geography_id": str(self.geo.pk),
            "historical_assumptions": [
                {
                    "kind": "home_value",
                    "series_id": str(self.series.pk),
                    "lookback_years": 9,
                }
            ],
        }
        return data

    def post(self, route, body, status=200):
        response = self.client.post(API + route, body, content_type="application/json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def test_eligible_history_to_projection_comparison_and_sealed_replay(self):
        data = self.strategy()
        fallback = self.post("preview/", data)
        self.assertEqual(
            fallback["growth_provenance"]["home_value"]["source_type"],
            "manual_fallback",
        )
        self.assertTrue(publish_release(self.release))
        parameters = {
            "kind": "home_value",
            "series_id": str(self.series.pk),
            "geography_id": str(self.geo.pk),
            "start_date": str(self.first),
            "end_date": str(self.last),
            "as_of": str(self.start),
        }
        response = self.client.get(API + "market/history/", parameters)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["indicators"]["observation_count"], 108)
        discovery = self.client.get(
            API + "market/series/", {"kind": "home_value"}
        ).json()
        self.assertEqual(discovery["series"][0]["series_id"], str(self.series.pk))
        area = discovery["series"][0]["display_geography"]["name"]
        search = self.client.get(API + "market/series/", {"kind": "home_value", "area": area.lower()})
        self.assertIn(str(self.series.pk), [item["series_id"] for item in search.json()["series"]])
        missing = self.client.get(API + "market/series/", {"kind": "home_value", "area": "No Such Area"})
        self.assertEqual(missing.json()["series"], [])
        projected = self.post("preview/", data)
        derived = projected["growth_provenance"]["home_value"]
        self.assertEqual(derived["source_type"], "historical_reference")
        self.assertEqual(derived["release_id"], str(self.release.pk))
        self.assertEqual(projected["timeline"][0]["property_value"], "121200.00")
        compare = deepcopy(data)
        immediate = compare.pop("scenario")
        scheduled = {
            **immediate,
            "key": "later",
            "strategy": "scheduled",
            "purchase_month": 4,
        }
        compare["scenarios"] = [immediate, scheduled]
        compared = self.post("compare/", compare)
        self.assertEqual(compared, self.post("compare/", compare))
        self.assertEqual(compared["scenarios"][1]["summary"]["purchase_month"], 4)
        self.assertTrue(compared["differences_from_first"][0]["same_effective_growth"])
        saved = self.post(
            "scenarios/",
            {"name": "Synthetic history", "configuration": data},
            status=201,
        )
        self.assertEqual(
            MarketInput.objects.get(revision__scenario_id=saved["id"]).release_id,
            self.release.pk,
        )
        with patch(
            "apps.simulation.services.simulate",
            side_effect=AssertionError("Replay recalculated"),
        ):
            self.assertEqual(self.post(f"scenarios/{saved['id']}/run/", {}), projected)
        stress = self.post(
            "sensitivity/",
            {
                "configuration": data,
                "cases": [
                    {
                        "key": "loss",
                        "growth": {"home_value": "-0.20"},
                        "events": [
                            {
                                "kind": "income_interruption",
                                "month": 2,
                                "duration_months": 2,
                            },
                        ],
                    },
                ],
            },
        )
        self.assertEqual(
            stress["cases"][0]["growth_provenance"]["home_value"]["source_type"],
            "manual_override",
        )
        self.assertLess(Decimal(stress["cases"][0]["net_worth_difference"]), 0)

    def test_forecast_only_drives_its_short_evaluated_horizon(self):
        publish_release(self.release)
        with TemporaryDirectory() as directory, override_settings(
            MARKET_FORECAST_ROOT=directory
        ):
            call_command(
                "market_evaluate_forecast",
                "home_value",
                self.series.pk,
                self.first,
                self.last,
                as_of=self.start,
                geography_id=self.geo.pk,
            )
            data = self.strategy()
            data["scenario"]["historical_assumptions"][0].update(
                method="evaluated_forecast", forecast_horizon=3
            )
            projection = self.post("preview/", data)
            growth = projection["growth_provenance"]["home_value"]
            self.assertEqual(growth["source_type"], "evaluated_forecast")
            self.assertEqual(growth["applied_months"], 3)
            self.assertEqual(projection["timeline"][2]["property_value"], "123636.12")
            self.assertEqual(projection["timeline"][5]["property_value"], "123636.12")

    def test_research_release_cannot_be_published_and_history_is_as_of(self):
        publish_release(self.release)
        as_published = timezone.now()
        research = make_release(self.dataset, "research-test")
        research.validation_summary = {
            "publication_approved": False,
            "usage_restriction": "research_only",
        }
        validate_release(research)
        with self.assertRaises(ImportRejected):
            publish_release(research)
        queryset = MarketDataQueryService()
        eligible = queryset.get_history_as_published(
            "home_value",
            self.series.pk,
            as_published,
            self.first,
            self.last,
            geography_id=self.geo.pk,
        )
        self.assertEqual(eligible["release_id"], str(self.release.pk))
        previous = queryset.get_history_as_published(
            "home_value",
            self.series.pk,
            as_published - timedelta(days=1),
            self.first,
            self.last,
            geography_id=self.geo.pk,
        )
        self.assertEqual(previous["status"], "unavailable")
