from copy import deepcopy
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.market_data.foundation_models import CoveragePolicy, CoverageRule
from apps.market_data.models import Geography, MarketMetric, MarketSeries
from apps.market_data.services.simulation_references import (
    covered,
    historical_references,
)
from apps.market_data.tests.helpers import (
    make_fixture,
    make_observation,
    make_release,
    publish_for_test,
    validate_release,
)
from apps.simulation.models import MarketInput, Revision, Run, Scenario

API = "/api/simulation/v1/"
SESSION = "/api/customer/session/"
PASSWORD = "synthetic-test-password"


def config():
    return {
        "start_period": "2026-01-01",
        "horizon_months": 3,
        "baseline": {
            "income": [{"amount": "4000"}],
            "cash": "40000",
            "essential_expenses": "1000",
            "discretionary_expenses": "200",
            "rent": "1000",
        },
        "scenario": {"key": "stay", "strategy": "rent"},
    }


def house():
    return {
        "price": "120000",
        "down_payment": "24000",
        "apr": "0.06",
        "term_months": 360,
        "closing_costs": "2000",
        "monthly_property_tax": "150",
        "monthly_insurance": "50",
        "monthly_pmi": "0",
        "monthly_hoa": "0",
        "monthly_maintenance": "100",
    }


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SimulationApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("alice", password=PASSWORD)
        cls.other = get_user_model().objects.create_user("bob", password=PASSWORD)

    def setUp(self):
        self.client.force_login(self.user)

    def save(self, data=None):
        response = self.client.post(
            API + "scenarios/",
            {"name": "Housing", "configuration": data or config()},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_saved_comparison_persists_two_owned_frozen_runs(self):
        common = config()
        first = common.pop("scenario")
        second = {"key": "later", "strategy": "scheduled", "purchase_month": 2, "home": house()}
        payload = {**common, "name": "Housing choices", "labels": ["Rent", "Buy later"], "scenarios": [first, second]}
        response = self.client.post(API + "comparisons/", payload, content_type="application/json")
        self.assertEqual(response.status_code, 201, response.content)
        path = f"{API}comparisons/{response.json()['id']}/"
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.content)
        members = response.json()["members"]
        self.assertEqual([member["scenario"]["name"] for member in members], ["Rent", "Buy later"])
        self.assertEqual(members[0]["result"]["opening"], members[1]["result"]["opening"])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.delete(path).status_code, 404)
        self.assertEqual(self.client.get(API + "comparisons/").json()["count"], 0)
        self.client.force_login(self.user)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(Scenario.objects.filter(owner_user=self.user).count(), 2)

    @override_settings(CSRF_TRUSTED_ORIGINS=["http://localhost:5173"])
    def test_session_and_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(
            client.post(API + "preview/", config(), format="json").status_code, 403
        )
        cookie = client.get(SESSION).json()["csrf_token"]
        credentials = {"username": self.user.username, "password": PASSWORD}
        self.assertEqual(
            client.post(SESSION, credentials, format="json").status_code, 403
        )
        login = client.post(
            SESSION,
            credentials,
            format="json",
            HTTP_X_CSRFTOKEN=cookie,
            HTTP_HOST="api:8000",
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(login.status_code, 200, login.content)
        self.assertTrue(login.json()["authenticated"])
        self.assertEqual(
            client.post(API + "preview/", config(), format="json").status_code, 403
        )
        preview = client.post(
            API + "preview/",
            config(),
            format="json",
            HTTP_X_CSRFTOKEN=login.json()["csrf_token"],
            HTTP_HOST="api:8000",
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(preview.status_code, 200, preview.content)
        other_origin = client.post(
            API + "preview/",
            config(),
            format="json",
            HTTP_HOST="api:8000",
            HTTP_ORIGIN="https://untrusted.example",
            HTTP_X_CSRFTOKEN=login.json()["csrf_token"],
        )
        self.assertEqual(other_origin.status_code, 403)
        self.assertFalse(
            client.delete(SESSION, HTTP_X_CSRFTOKEN=login.json()["csrf_token"]).json()[
                "authenticated"
            ]
        )

    def test_preview_and_run_are_identical_and_do_not_write(self):
        previews = [
            self.client.post(API + endpoint, config(), content_type="application/json")
            for endpoint in ("preview/", "run/")
        ]
        self.assertEqual([item.status_code for item in previews], [200, 200])
        preview = previews[0].json()
        self.assertEqual(preview, previews[1].json())
        self.assertEqual(preview["ending"]["cash"], "45400.00")
        self.assertEqual(preview["timeline"][0]["period"], "2026-01-01")
        self.assertIn("no-store", previews[0]["Cache-Control"])
        self.assertFalse(Scenario.objects.exists())
        self.assertFalse(Run.objects.exists())

    def test_invalid_numeric_and_domain_assumptions(self):
        cases = [
            lambda c: c["growth"].update(inflation="-0.21"),
            lambda c: c["growth"].update(investment="NaN"),
            lambda c: c["baseline"].update(cash="-1"),
            lambda c: c.update(start_period="2026-01-02"),
            lambda c: c["scenario"].update(strategy="scheduled", purchase_month=4),
            lambda c: c["scenario"].update(
                allocations=[{"bucket": "debt", "key": "absent", "amount": "5"}]
            ),
            lambda c: c["scenario"].update(events=[{"kind": "income", "month": 2}]),
            lambda c: c["baseline"].update(cahs="2"),
            lambda c: c["baseline"].update(debts=None),
        ]
        for index, arrange in enumerate(cases):
            with self.subTest(case=index):
                data = config()
                data["growth"] = {}
                arrange(data)
                response = self.client.post(
                    API + "preview/", data, content_type="application/json"
                )
                self.assertEqual(response.status_code, 400, response.content)
        data = config()
        data["horizon_months"] = 601
        self.assertEqual(
            self.client.post(
                API + "preview/", data, content_type="application/json"
            ).status_code,
            400,
        )

    def test_comparison_uses_same_opening_and_timing_sorts_months(self):
        data = config()
        renter = data.pop("scenario")
        plan = {"key": "buy", "strategy": "buy", "home": house()}
        response = self.client.post(
            API + "compare/",
            {**data, "scenarios": [renter, plan]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        rent, buy = response.json()["scenarios"]
        self.assertEqual(rent["opening"], buy["opening"])
        self.assertEqual(buy["timeline"][0]["rent"], "0.00")
        timing = self.client.post(
            API + "purchase-timing/",
            {**data, "scenario": plan, "purchase_months": [3, 1, 2]},
            content_type="application/json",
        )
        self.assertEqual(timing.status_code, 200, timing.content)
        results = timing.json()
        self.assertEqual(results["earliest_feasible_month"], 1)
        self.assertEqual(
            [entry["purchase"]["month"] for entry in results["candidates"]], [1, 2, 3]
        )
        self.assertEqual(results["candidates"][-1]["purchase"]["period"], "2026-03-01")

    def test_save_edit_replay_duplicate_and_erase(self):
        saved = self.save()
        base = f"{API}scenarios/{saved['id']}/"
        self.assertEqual(self.client.get(base).json(), saved)
        self.assertEqual(saved["revision"], 1)
        changed = deepcopy(config())
        changed["baseline"]["rent"] = "1300"
        response = self.client.patch(
            base, {"configuration": changed}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["revision"], 2)
        self.assertEqual(Run.objects.count(), 2)
        self.assertEqual(
            self.client.patch(
                base, {"name": "Rename"}, content_type="application/json"
            ).json()["revision"],
            2,
        )
        initial = self.client.post(base + "revisions/1/run/").json()
        self.assertEqual(initial["timeline"][0]["rent"], "1000.00")
        self.assertEqual(
            self.client.post(base + "run/").json()["timeline"][0]["rent"], "1300.00"
        )
        duplicate = self.client.post(
            base + "duplicate/", {}, content_type="application/json"
        )
        self.assertEqual(duplicate.status_code, 201, duplicate.content)
        self.assertEqual(duplicate.json()["revision"], 1)
        self.assertEqual(
            duplicate.json()["configuration_sha256"],
            response.json()["configuration_sha256"],
        )
        self.assertEqual(self.client.delete(base).status_code, 204)
        self.assertEqual(self.client.get(base).status_code, 404)
        self.assertEqual(Revision.objects.count(), 1)
        self.assertEqual(Run.objects.count(), 1)

    def test_owner_isolation_for_every_saved_scenario_action(self):
        saved = self.save()
        base = f"{API}scenarios/{saved['id']}/"
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(API + "scenarios/").json()["count"], 0)
        attempts = [
            self.client.get(base),
            self.client.get(base + "revisions/1/"),
            self.client.post(base + "duplicate/", {}, content_type="application/json"),
            self.client.post(base + "run/"),
            self.client.post(base + "revisions/1/run/"),
            self.client.patch(
                base, {"name": "Denied"}, content_type="application/json"
            ),
            self.client.put(
                base,
                {"name": "Denied", "configuration": config()},
                content_type="application/json",
            ),
            self.client.delete(base),
        ]
        self.assertEqual(
            [response.status_code for response in attempts], [404] * len(attempts)
        )
        self.assertTrue(
            Scenario.objects.filter(pk=saved["id"], owner_user=self.user).exists()
        )

    def test_missing_reference_does_not_block_calculation_or_supply_an_assumption(self):
        data = config()
        data["scenario"]["references"] = [{"kind": "mortgage", "series_id": 17}]
        response = self.client.post(
            API + "preview/", data, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        result = response.json()
        self.assertEqual(result["market_references"][0]["status"], "unavailable")
        self.assertIn("market_reference_unavailable", result["warnings"])
        self.assertEqual(result["ending"]["cash"], "45400.00")

    def test_published_reference_pins_and_replays_after_publication_moves(self):
        _, dataset, _, _, _, release = make_fixture()
        geo = Geography.objects.create(
            namespace="fred_nation",
            external_code="US",
            boundary_version="source",
            name="United States",
            level="nation",
        )
        metric = MarketMetric.objects.create(
            code="pmms_30y_fixed_rate_percent",
            name="Mortgage benchmark",
            definition="Synthetic benchmark example",
            unit="percent_not_fraction",
            measurement_type="level",
        )
        series = MarketSeries.objects.create(
            dataset=dataset,
            metric=metric,
            geography=geo,
            source_series_key="test-rate",
            frequency="weekly",
            segment_code="all",
            seasonal_adjustment="none",
            methodology_code="test",
        )
        make_observation(release, series, value="6.75")
        release.validation_summary = {"publication_approved": True}
        validate_release(release)
        today = timezone.localdate()
        start = date(today.year + 1, 1, 1)
        selector = {"kind": "mortgage", "series_id": series.pk}
        self.assertEqual(
            historical_references([selector], None, start)[0]["status"], "unavailable"
        )
        publish_for_test(release)
        self.assertEqual(
            historical_references([selector], None, date(2025, 1, 2))[0]["status"],
            "unavailable",
        )
        data = config()
        data.update(start_period=start.isoformat())
        data["scenario"]["references"] = [selector]
        saved = self.save(data)
        pinned = saved["market_references"][0]
        self.assertEqual(pinned["value"], "6.750000000000000000")
        self.assertEqual(pinned["geography_role"], "national_benchmark")
        self.assertEqual(MarketInput.objects.get().release_id, release.pk)
        next_release = make_release(dataset, "test-release-v2")
        make_observation(next_release, series, value="7.25")
        next_release.validation_summary = {"publication_approved": True}
        validate_release(next_release)
        publish_for_test(next_release)
        replay = self.client.post(f"{API}scenarios/{saved['id']}/run/").json()
        self.assertEqual(replay["market_references"][0], pinned)
        self.assertEqual(
            historical_references([selector], None, start)[0]["release_id"],
            next_release.pk,
        )
        duplicate = self.client.post(
            f"{API}scenarios/{saved['id']}/duplicate/",
            {},
            content_type="application/json",
        )
        self.assertEqual(duplicate.status_code, 201, duplicate.content)
        self.assertEqual(duplicate.json()["market_references"][0], pinned)

    def test_coverage_requires_reviewed_city_and_excludes_full_utah_county(self):
        _, _, city, _, _, release = make_fixture()
        as_of = date(2026, 1, 1)
        self.assertEqual(covered(city, as_of), (False, None))
        policy = CoveragePolicy.objects.create(
            code="northstar_municipal_display_reference",
            version="test",
            description="Synthetic coverage rule",
            release=release,
        )
        rule = CoverageRule.objects.create(
            policy=policy,
            geography=city,
            display_allowed=True,
            requires_boundary_review=True,
        )
        self.assertEqual(covered(city, as_of), (False, None))
        rule.requires_boundary_review = False
        rule.save()
        self.assertEqual(covered(city, as_of), (True, policy))
        for code, expected in (("49057", True), ("49049", False), ("49005", False)):
            county = Geography(
                namespace="us_county_fips", external_code=code, level="county"
            )
            self.assertEqual(covered(county, as_of), (expected, None))
