from datetime import date
from decimal import Decimal as D
from unittest import TestCase

from apps.simulation.affordability import estimate
from apps.simulation.engine import Ledger, purchase, simulate
from apps.simulation.finance import Loan, loan_payment, monthly_pay

ZERO = D("0.00")
GROWTH = dict.fromkeys(
    ("savings", "investment", "inflation", "rent", "home_value"), ZERO
)
CONSTRAINTS = dict.fromkeys(
    ("emergency_minimum", "minimum_cash", "minimum_monthly_surplus"), ZERO
)


class AffordabilityTests(TestCase):
    def test_budget_matches_purchase_boundary_and_respects_rate_and_cash(self):
        baseline = configuration()["baseline"]
        terms = home(apr=D("0.065"), monthly_pmi=D("120"))
        limits = {**CONSTRAINTS, "minimum_monthly_surplus": D("400"), "minimum_cash": D("8000")}
        result = estimate(baseline, terms, limits)
        price = result["maximum_price"]
        self.assertGreater(price, terms["down_payment"])
        self.assertEqual(result["purchase"]["status"], "feasible")
        self.assertEqual(result["purchase"]["required_cash"], D("26000.00"))
        self.assertEqual(purchase(Ledger(baseline), terms, limits, price + D(".01"), 1)["status"], "not_feasible")
        self.assertLess(estimate(baseline, {**terms, "apr": D("0.075")}, limits)["maximum_price"], price)
        blocked = estimate({**baseline, "cash": D("1000")}, terms, limits)
        self.assertIsNone(blocked["maximum_price"])
        self.assertIn("upfront_cash_shortfall", blocked["purchase"]["warnings"])


def configuration(months=12, strategy="rent", **overrides):
    return {
        "schema_version": "northstar-simulation/v1",
        "start_period": date(2025, 12, 1),
        "horizon_months": months,
        "growth": GROWTH.copy(),
        "scenario": {
            "key": "example",
            "strategy": strategy,
            "events": [],
            "allocations": [],
            "references": [],
            "constraints": CONSTRAINTS.copy(),
            **overrides,
        },
        "baseline": {
            "cash": D("40000"),
            "income": [{"amount": D("4000"), "frequency": "monthly"}],
            "essential_expenses": D("1000"),
            "discretionary_expenses": D("200"),
            "emergency": D("6000"),
            "down_payment": D("10000"),
            "rent": D("1000"),
            "investments": ZERO,
            "debts": [],
            "goals": [],
        },
    }


def home(**overrides):
    return {
        "price": D("120000"),
        "down_payment": D("24000"),
        "apr": D("0"),
        "term_months": 120,
        "closing_costs": D("2000"),
        "monthly_property_tax": D("150"),
        "monthly_insurance": D("50"),
        "monthly_pmi": ZERO,
        "monthly_hoa": ZERO,
        "monthly_maintenance": D("100"),
        "selling_cost_rate": D("0.06"),
        **overrides,
    }


class MathematicsTests(TestCase):
    def test_payment_independent_reference(self):
        self.assertEqual(loan_payment(D("300000"), D("0.06"), 360), D("1798.65"))
        self.assertEqual(loan_payment(D("1000"), ZERO, 3), D("333.33"))
        self.assertEqual(monthly_pay(D("1200"), "biweekly"), D("2600.00"))
        self.assertEqual(monthly_pay(D("1200"), "semimonthly"), D("2400.00"))

    def test_amortization_reconciles_and_maturity_stays_due(self):
        for apr in (ZERO, D("0.06")):
            with self.subTest(apr=apr):
                loan = Loan.mortgage(D("300000"), apr, 360)
                principal_total = ZERO
                for month in range(360):
                    interest, due = loan.due()
                    interest_paid, principal = loan.post_payment(due, interest)
                    self.assertEqual(interest_paid + principal, due)
                    principal_total += principal
                    if month == 0 and apr:
                        self.assertEqual(
                            (interest_paid, principal), (D("1500"), D("298.65"))
                        )
                self.assertEqual(principal_total, D("300000"))
                self.assertEqual(loan.balance, ZERO)
        loan = Loan.mortgage(D("100"), ZERO, 2)
        loan.post_payment(ZERO, ZERO)
        loan.post_payment(ZERO, ZERO)
        self.assertEqual(loan.due()[1], D("100"))

    def test_monthly_growth_contributions_and_real_values(self):
        data = configuration(
            12, allocations=[{"bucket": "investment", "amount": D("100")}]
        )
        data["baseline"].update(
            cash=D("10000"), investments=D("1000"), emergency=ZERO, down_payment=ZERO
        )
        data["growth"].update(
            investment=D("0.12682503"),
            savings=D("0.12682503"),
            inflation=D("0.12682503"),
        )
        result = simulate(data)
        months = result["timeline"]
        self.assertEqual(months[0]["interest_and_returns"]["cash"], D("100"))
        self.assertEqual(months[0]["investments"], D("1110"))
        self.assertEqual(months[1]["investments"], D("1221.10"))
        self.assertEqual(months[0]["real_net_worth"], D("12782.18"))
        self.assertEqual(months[0]["emergency_months"], ZERO)

    def test_allocations_conserve_cash_and_goal_months(self):
        data = configuration(
            3,
            allocations=[
                {"bucket": "goal", "key": "travel", "fraction": D("0.50")},
                {"bucket": "emergency", "amount": D("200")},
                {"bucket": "investment", "fraction": D("1")},
            ],
        )
        data["baseline"]["goals"] = [
            {"key": "travel", "balance": ZERO, "target": D("1000")}
        ]
        result = simulate(data)
        row = result["timeline"][0]
        self.assertEqual(row["cash"], D("40000"))
        self.assertEqual(row["emergency"], D("6200"))
        self.assertEqual(row["investments"], D("700"))
        self.assertEqual(row["emergency_months"], D("3.10"))
        self.assertEqual(result["goals"]["travel"]["completion_month"], 2)
        self.assertEqual(
            result["goals"]["travel"]["completion_period"], date(2026, 1, 1)
        )
        self.assertEqual(row["net_worth"], result["opening"]["net_worth"] + D("1800"))

    def test_debt_and_extra_principal(self):
        data = configuration(
            2,
            events=[
                {"month": 1, "kind": "extra_debt", "debt_key": "car", "amount": D("50")}
            ],
        )
        data["baseline"]["debts"] = [
            {
                "key": "car",
                "balance": D("175"),
                "apr": D("0.12"),
                "monthly_payment": D("100"),
            }
        ]
        result = simulate(data)
        first, second = result["timeline"]
        self.assertEqual(first["debt_payments"]["car"]["interest_charged"], D("1.75"))
        self.assertEqual(first["debt_balances"]["car"], D("26.75"))
        self.assertEqual(second["debt_payments"]["car"]["interest_charged"], D("0.27"))
        self.assertEqual(second["debt_payments"]["car"]["paid"], D("27.02"))
        self.assertEqual(result["ending"]["total_liabilities"], ZERO)

    def test_shortfall_books_only_new_unpaid_expenses_and_interest(self):
        data = configuration(2)
        data["baseline"].update(cash=ZERO, income=[], emergency=ZERO, down_payment=ZERO)
        data["baseline"]["debts"] = [
            {
                "key": "car",
                "balance": D("1000"),
                "apr": D("0.12"),
                "monthly_payment": D("100"),
            }
        ]
        result = simulate(data)
        one, two = result["timeline"]
        self.assertEqual(one["shortfall"], D("2300"))
        self.assertEqual(two["arrears"], D("4420"))
        self.assertEqual(two["debt_balances"]["car"], D("1000"))
        self.assertEqual(two["cash"], ZERO)
        self.assertEqual(two["net_worth"], D("-5420"))


class TimelineTests(TestCase):
    def test_same_opening_renter_keeps_purchase_capital_and_principal_is_equity(self):
        renter = simulate(configuration())
        buyer = simulate(configuration(strategy="buy", home=home()))
        self.assertEqual(renter["opening"], buyer["opening"])
        self.assertEqual(renter, simulate(configuration()))
        row = buyer["timeline"][0]
        self.assertEqual(row["cash"], D("25700"))
        self.assertEqual(row["mortgage_balance"], D("95200"))
        self.assertEqual(row["home_equity"], D("24800"))
        self.assertEqual(row["rent"], ZERO)
        self.assertEqual(row["housing_cost"], D("1100"))
        self.assertEqual(row["housing_economic_cost"], D("300"))
        self.assertEqual(row["net_worth"], D("56500"))
        self.assertEqual(renter["timeline"][0]["down_payment"], D("10000"))
        self.assertEqual(renter["timeline"][0]["cash"], D("41800"))
        self.assertEqual(
            row["net_worth"], row["total_assets"] - row["total_liabilities"]
        )

    def test_purchase_dates_and_never_buy(self):
        for month in (1, 2, 19, 37, 60):
            with self.subTest(month=month):
                result = simulate(
                    configuration(60, "scheduled", home=home(), purchase_month=month)
                )
                rows = result["timeline"]
                self.assertTrue(
                    all(row["rent"] == D("1000") for row in rows[: month - 1])
                )
                self.assertTrue(all(row["rent"] == ZERO for row in rows[month - 1 :]))
                self.assertEqual(result["summary"]["purchase_month"], month)
        self.assertIsNone(simulate(configuration())["summary"]["purchase_month"])

    def test_purchase_waits_for_funded_contributions(self):
        data = configuration(
            4,
            "when_ready",
            home=home(price=D("10000"), down_payment=D("2500"), closing_costs=ZERO),
            allocations=[{"bucket": "down_payment", "fraction": D("1")}],
        )
        data["baseline"].update(cash=ZERO, down_payment=ZERO)
        result = simulate(data)
        self.assertEqual(
            [x["status"] for x in result["purchase_attempts"]],
            ["not_feasible", "not_feasible", "feasible"],
        )
        self.assertEqual(result["summary"]["purchase_month"], 3)

    def test_effective_events_and_selling_cost(self):
        data = configuration(
            3,
            "buy",
            home=home(),
            events=[
                {"month": 2, "kind": "income", "amount": D("5000")},
                {
                    "month": 2,
                    "kind": "allocate",
                    "allocations": [{"bucket": "investment", "amount": D("800")}],
                },
                {"month": 3, "kind": "rent", "amount": D("1400")},
                {"month": 3, "kind": "sell"},
            ],
        )
        first, second, third = simulate(data)["timeline"]
        self.assertEqual(first["net_income"], D("4000"))
        self.assertEqual(second["allocations"][0]["amount"], D("800"))
        self.assertEqual(second["net_income"], D("5000"))
        self.assertEqual(third["rent"], D("1400"))
        self.assertEqual(third["events"][1]["selling_costs"], D("7200"))
        self.assertEqual(third["events"][1]["net_proceeds"], D("18400"))
        self.assertEqual(third["home_equity"], ZERO)

    def test_missing_cost_and_gross_income_do_not_become_zero(self):
        data = configuration(strategy="buy", home={"price": D("120000")})
        first = simulate(data)["purchase_attempts"][0]
        self.assertEqual(first["status"], "insufficient_information")
        self.assertIn("monthly_property_tax", first["missing_inputs"])
        data["scenario"]["home"] = home()
        data["scenario"]["constraints"]["maximum_dti"] = D("0.43")
        self.assertEqual(
            simulate(data)["purchase_attempts"][0]["status"], "insufficient_information"
        )

    def test_explicit_opening_capital_transfer_does_not_double_count(self):
        data = configuration(
            1,
            events=[
                {
                    "month": 1,
                    "kind": "transfer",
                    "source": "cash",
                    "destination": "investment",
                    "amount": D("30000"),
                },
            ],
            allocations=[{"bucket": "investment", "fraction": D("1")}],
        )
        row = simulate(data)["timeline"][0]
        self.assertEqual(row["investments"], D("31800"))
        self.assertEqual(row["cash"], D("10000"))
        self.assertEqual(row["net_worth"], D("57800"))

    def test_restricted_investments_are_assets_outside_liquidity(self):
        data = configuration(strategy="buy", home=home())
        data["baseline"].update(
            cash=ZERO, down_payment=ZERO, restricted_investments=D("100000")
        )
        result = simulate(data)
        self.assertEqual(result["opening"]["financial_assets"], D("106000"))
        self.assertEqual(result["opening"]["liquid_assets"], D("6000"))
        self.assertEqual(result["purchase_attempts"][0]["status"], "not_feasible")
