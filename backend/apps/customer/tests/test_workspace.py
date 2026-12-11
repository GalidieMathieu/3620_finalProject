import json
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone

from apps.customer import models


class WorkspaceTests(TestCase):
    password = "Northstar-tests-6-examples."

    def setUp(self):
        cache.clear()
        self.owner = get_user_model().objects.create_user("owner", password=self.password)
        self.other = get_user_model().objects.create_user("other", password=self.password)
        self.browser = Client(enforce_csrf_checks=True)
        self.browser.force_login(self.owner)
        self.token = self.browser.get("/api/customer/session/").json()["csrf_token"]
        self.day = timezone.localdate(timezone=ZoneInfo("America/Denver")).isoformat()

    def call(self, method, path, data=None, csrf=True, owner=None):
        return self.browser.generic(
            method, "/api/customer/" + path.strip("/") + "/", json.dumps(data) if data is not None else "",
            content_type="application/json",
            **({"HTTP_X_CSRFTOKEN": self.token} if csrf else {}),
            **({"HTTP_X_NORTHSTAR_SESSION_USER": str(owner)} if owner is not None else {}),
        )

    def create(self, path, **data):
        response = self.call("POST", path, data)
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_private_resources_enforce_session_csrf_and_write_allowlists(self):
        day = self.day
        base = {"label": "Work", "amount": "1250.12500000", "currency": "USD", "cadence": "biweekly", "start_on": day}
        foreign = models.FinancialAccount.objects.create(owner_user=self.other, name="Other cash", account_kind="cash", currency="USD")
        for path in ("profile", "dashboard", "simulation-baseline", "accounts", "balances", "goals",
                     "income", "expenses", "liabilities", "properties"):
            with self.subTest(path=path):
                self.assertEqual(Client().get("/api/customer/" + path + "/").status_code, 403)
                self.assertEqual(self.call("GET", path, owner=self.other.pk).status_code, 403)
                self.assertIn("no-store", self.call("GET", path)["Cache-Control"])
        self.assertEqual(self.call("POST", "income", base, csrf=False).status_code, 403)
        self.assertEqual(self.call("POST", "income", {**base, "owner_user": self.other.pk}).status_code, 400)
        self.assertEqual(self.call("POST", "income", {**base, "amount": "-1"}).status_code, 400)
        self.assertEqual(self.call("POST", "balances", {
            "account": foreign.pk, "amount": "1", "balance_on": day, "valuation_basis": "user_entered",
        }).status_code, 400)
        row = self.create("income", **base)
        self.assertEqual(row["amount"], "1250.12500000")
        path = f"income/{row['id']}"
        self.browser.force_login(self.other)
        self.token = self.browser.get("/api/customer/session/").json()["csrf_token"]
        for method in ("GET", "PATCH", "DELETE"):
            self.assertEqual(self.call(method, path, {"label": "changed"} if method == "PATCH" else None).status_code, 404)
        self.assertEqual(self.call("GET", "income").json()["count"], 0)

    def test_profile_onboarding_and_primary_goal_persist(self):
        self.assertEqual(self.call("PATCH", "profile", {"onboarding_state": "complete"}).status_code, 400)
        self.assertEqual(self.call("PATCH", "profile", {"timezone": "Invalid/Zone"}).status_code, 400)
        self.assertEqual(self.call("PATCH", "profile", {"preferred_name": "Planner", "preferred_location": "Ogden",
                                                        "default_horizon_months": 120}).status_code, 200)
        self.assertEqual(self.call("PUT", "onboarding", {"step": 3}).json()["onboarding_step"], 3)
        self.assertEqual(self.call("PUT", "onboarding", {"step": 3, "complete": True}).status_code, 400)
        self.assertEqual(self.call("PUT", "onboarding", {"step": 6, "complete": True}).json()["onboarding_state"], "complete")
        self.assertEqual(self.call("GET", "profile").json()["preferred_location"], "Ogden")
        self.assertEqual(self.call("GET", "profile").json()["default_horizon_months"], 120)
        goal_data = {"goal_kind": "saving", "currency": "USD", "target_amount": "1000", "current_amount": "100.12"}
        first = self.create("goals", name="First", **goal_data)
        second = self.create("goals", name="Second", **goal_data)
        for row in (first, second):
            self.assertEqual(self.call("POST", f"goals/{row['id']}/primary").status_code, 200)
        results = self.call("GET", "goals").json()["results"]
        self.assertEqual([row["id"] for row in results], [second["id"], first["id"]])
        self.assertEqual(sum(row["priority"] == 32767 for row in results), 1)

    def test_monthly_day_is_separate_from_existing_effective_dates(self):
        for resource, extra in (("income", {}), ("expenses", {"category_code": "other"})):
            with self.subTest(resource=resource):
                row = self.create(resource, label="Monthly item", amount="12.345", currency="USD",
                                  cadence="monthly", start_on="2025-01-08", end_on="2027-01-08", **extra)
                self.assertIsNone(row["day_of_month"])
                path = f"{resource}/{row['id']}"
                self.assertEqual(self.call("PATCH", path, {"day_of_month": 32}).status_code, 400)
                result = self.call("PATCH", path, {"day_of_month": 31}).json()
                self.assertEqual(result["day_of_month"], 31)
                self.assertEqual(result["start_on"], "2025-01-08")
                self.assertEqual(result["end_on"], "2027-01-08")

    def test_account_quick_entry_is_atomic_and_owner_scoped(self):
        data = {
            "name": "Credit card", "account_kind": "credit", "currency": "USD",
            "balance_entry": {"amount": "1234.12345678", "balance_on": self.day, "valuation_basis": "user_entered"},
            "debt_terms": {"apr_percent": "5.55", "required_payment": "-1",
                           "interest_convention": "nominal_monthly", "terms_as_of": self.day},
        }
        self.assertEqual(self.call("POST", "accounts", data).status_code, 400)
        self.assertEqual(models.FinancialAccount.objects.filter(owner_user=self.owner).count(), 0)
        data["debt_terms"]["required_payment"] = "40"
        account = self.create("accounts", **data)
        pk = account["id"]
        path = f"accounts/{pk}"
        result = self.call("GET", path).json()
        self.assertEqual(result["latest_balance"]["amount"], "1234.12345678")
        self.assertEqual(Decimal(result["recorded_terms"]["required_payment"]), Decimal("40"))
        balance = {**data["balance_entry"], "amount": "1500"}
        self.assertEqual(self.call("PATCH", path, {"balance_entry": balance}).status_code, 200)
        self.assertEqual(self.browser.get(f"/api/customer/balances/?account={pk}").json()["count"], 1)
        self.assertEqual(models.AccountBalance.objects.filter(account_id=pk).count(), 1)
        self.browser.force_login(self.other)
        self.token = self.browser.get("/api/customer/session/").json()["csrf_token"]
        self.assertEqual(self.call("PATCH", path, {"balance_entry": balance}).status_code, 404)
        self.assertEqual(self.call("GET", "accounts").json()["count"], 0)
        self.assertEqual(self.browser.get(f"/api/customer/balances/?account={pk}").json()["count"], 0)

    def test_dashboard_and_projection_baseline_use_point_in_time_balances(self):
        day = self.day
        self.create("income", label="Pay", amount="1200", currency="USD", cadence="semimonthly", start_on=day)
        self.create("expenses", label="Rent", amount="900", currency="USD", cadence="monthly", start_on=day, category_code="housing_rent")
        self.create("expenses", label="Groceries", amount="120", currency="USD", cadence="monthly", start_on=day, category_code="food")
        self.create("expenses", label="Payment", amount="100", currency="USD", cadence="monthly", start_on=day, category_code="debt_payment")
        for name, kind, balance in (("Savings", "savings", "5000.125"), ("Loan", "loan", "2000")):
            account = self.create("accounts", name=name, account_kind=kind, currency="USD")
            self.create("balances", account=account["id"], balance_on=day, valuation_basis="statement", amount=balance)
            if kind == "loan":
                self.create("liabilities", account=account["id"], apr_percent="5.5", interest_convention="nominal_monthly",
                            required_payment="100", terms_as_of=day)
        dashboard = self.call("GET", "dashboard").json()
        self.assertEqual(Decimal(dashboard["net_worth"]), Decimal("3000.125"))
        self.assertEqual(Decimal(dashboard["monthly_cash_flow"]), 1280)
        baseline = self.call("GET", "simulation-baseline").json()["baseline"]
        self.assertEqual(baseline["income"], [{"amount": "1200.00", "frequency": "semimonthly"}])
        self.assertEqual(baseline["rent"], "900.00")
        self.assertEqual(baseline["essential_expenses"], "220.00")
        self.assertEqual(baseline["cash"], "5000.12")
        self.assertEqual(baseline["debts"], [])
        models.Expense.objects.filter(owner_user=self.owner, category_code="debt_payment").delete()
        baseline = self.call("GET", "simulation-baseline").json()["baseline"]
        self.assertEqual(baseline["debts"][0]["apr"], "0.05500000")

    def test_export_and_erasure_are_password_confirmed_and_owner_scoped(self):
        day = self.day
        self.create("income", label="Mine", amount="500", currency="USD", cadence="monthly", start_on=day)
        models.IncomeStream.objects.create(owner_user=self.other, label="Other private salary", amount=25,
                                           currency="USD", cadence="monthly", start_on=day)
        self.assertEqual(self.call("POST", "export", {"password": self.password}, csrf=False).status_code, 403)
        self.assertEqual(self.call("POST", "delete", {"password": "incorrect"}).status_code, 400)
        response = self.call("POST", "export", {"password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Other private salary")
        response = self.call("POST", "delete", {"password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["authenticated"])
        self.assertFalse(get_user_model().objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(models.IncomeStream.objects.filter(owner_user=self.other).exists())
