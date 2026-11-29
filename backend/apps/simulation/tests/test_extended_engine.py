from datetime import date
from decimal import Decimal as D
from unittest import TestCase

from apps.simulation.engine import simulate
from apps.simulation.tests.test_engine import configuration, home


class ExtendedTimelineTests(TestCase):
    def test_owner_occupied_and_standalone_rentals_have_separate_operations(self):
        data = configuration(months=1, strategy="buy")
        terms = {
            "monthly_rent": D("500"),
            "vacancy": D(".1"),
            "management_fee_rate": D(0),
            "monthly_repairs": D("50"),
            "monthly_capex": D("50"),
        }
        other = home(
            price=D("12000"),
            down_payment=D("12000"),
            closing_costs=D(0),
            monthly_property_tax=D(0),
            monthly_insurance=D(0),
            monthly_maintenance=D(0),
            rental_income={**terms, "monthly_rent": D("600"), "vacancy": D(0)},
        )
        data["scenario"].update(
            home=home(rental_income=terms),
            events=[
                {
                    "kind": "rental_purchase",
                    "month": 1,
                    "home": other,
                    "property_key": "other",
                }
            ],
        )
        row = simulate(data)["timeline"][0]
        self.assertEqual(row["rent"], 0)
        self.assertEqual(row["rental_income"], D("1050"))
        self.assertEqual(row["mortgage_balance"], D("95200"))
        self.assertEqual(row["rental_equity"], D("12000"))
        self.assertEqual(
            row["rental_operations"]["primary-1"]["after_financing_cash_flow"], D("350")
        )
        self.assertEqual(
            row["rental_operations"]["other"]["net_operating_income"], D("550")
        )

    def test_explicit_portfolio_fee_drag_is_deducted_once(self):
        data = configuration(months=12)
        data["baseline"]["investments"] = D("1000")
        data["scenario"]["portfolio"] = {
            "taxable": [
                {
                    "weight": D("1"),
                    "annual_return": D(0),
                    "annual_fee_drag": D(".12"),
                    "annual_tax_drag": D(0),
                },
            ]
        }
        result = simulate(data)
        self.assertAlmostEqual(
            result["ending"]["investments"], D("880"), delta=D(".03")
        )
        self.assertEqual(
            result["timeline"][0]["portfolio_returns"]["investment"]["gross_return"], 0
        )

    def test_opening_owner_sells_and_liquidates_retirement_with_explicit_costs(self):
        data = configuration(months=1)
        data["baseline"].update(
            restricted_investments=D("2000"),
            owned_primary={
                "value": D("100000"),
                "mortgage_balance": D("50000"),
                "apr": D("0"),
                "remaining_months": 120,
                "monthly_property_tax": D("50"),
                "monthly_insurance": D("50"),
                "monthly_pmi": D("0"),
                "monthly_hoa": D("0"),
                "monthly_maintenance": D("0"),
                "selling_cost_rate": D(".04"),
            },
        )
        data["scenario"]["events"] = [
            {"kind": "sell", "month": 1},
            {
                "kind": "investment_withdrawal",
                "month": 1,
                "account": "retirement",
                "amount": D("1000"),
                "transaction_cost_rate": D(".1"),
                "withholding_rate": D(".2"),
            },
        ]
        result = simulate(data)
        self.assertEqual(result["opening"]["home_equity"], D("50000"))
        self.assertEqual(result["ending"]["restricted_investments"], D("1000"))
        self.assertEqual(result["timeline"][0]["investment_withdrawal_costs"], D("280"))
        self.assertEqual(result["timeline"][0]["events"][0]["net_proceeds"], D("46000"))
        self.assertEqual(result["timeline"][0]["net_worth_reconciliation_error"], 0)

    def test_buy_sell_buy_reconciles_two_primary_properties(self):
        data = configuration(months=3, strategy="buy")
        data["baseline"].update(cash=D("100000"), rent=D("0"))
        starter = home(
            price=D("60000"),
            down_payment=D("60000"),
            closing_costs=D("1000"),
            selling_cost_rate=D(".05"),
        )
        upgrade = home(
            price=D("80000"), down_payment=D("80000"), closing_costs=D("2000")
        )
        data["scenario"].update(
            home=starter,
            events=[
                {"month": 2, "kind": "sell"},
                {"month": 2, "kind": "purchase", "home": upgrade},
            ],
        )
        result = simulate(data)
        self.assertEqual(result, simulate(data))
        self.assertEqual(result["timeline"][0]["property_value"], D("60000"))
        self.assertEqual(result["timeline"][1]["property_value"], D("80000"))
        self.assertEqual(result["timeline"][1]["primary_property_key"], "primary-2")
        self.assertEqual(
            result["summary"]["total_housing_transaction_costs"], D("6000")
        )
        self.assertEqual(
            result["summary"]["sale_dates"][0]["property_key"], "primary-1"
        )
        self.assertTrue(
            all(
                row["net_worth_reconciliation_error"] == 0 for row in result["timeline"]
            )
        )

    def test_rental_purchase_has_its_own_mortgage_and_preserves_household_rent(self):
        data = configuration(months=3, strategy="rent")
        data["baseline"].update(cash=D("100000"))
        rental = home(
            price=D("65000"),
            down_payment=D("5000"),
            term_months=120,
            apr=D("0"),
            closing_costs=D("0"),
            selling_cost_rate=D("0"),
            monthly_property_tax=D("100"),
            monthly_insurance=D("50"),
            monthly_pmi=D("0"),
            monthly_hoa=D("0"),
            monthly_maintenance=D("0"),
            rental_income={
                "monthly_rent": D("1200"),
                "vacancy": D(".1"),
                "management_fee_rate": D(".1"),
                "monthly_repairs": D("100"),
                "monthly_capex": D("50"),
            },
        )
        data["scenario"]["events"] = [
            {
                "month": 1,
                "kind": "rental_purchase",
                "property_key": "duplex",
                "home": rental,
            },
            {"month": 3, "kind": "rental_sell", "property_key": "duplex"},
        ]
        result = simulate(data)
        row = result["timeline"][0]
        statement = row["rental_operations"]["duplex"]
        self.assertEqual(row["rent"], data["baseline"]["rent"])
        self.assertEqual(row["rental_mortgage_balance"], D("59500"))
        self.assertEqual(row["mortgage_balance"], 0)
        self.assertEqual(statement["rent_received"], D("1080"))
        self.assertEqual(statement["net_operating_income"], D("722"))
        self.assertEqual(statement["after_financing_cash_flow"], D("172"))
        self.assertEqual(result["timeline"][2]["rental_property_value"], 0)
        self.assertEqual(result["ending"]["rental_mortgage_balance"], 0)

    def test_interruption_retirement_and_new_goal(self):
        data = configuration(months=4)
        data["baseline"]["cash"] = D("10000")
        normal_income = data["baseline"]["income"][0]["amount"]
        data["scenario"]["events"] = [
            {"month": 2, "kind": "income_interruption", "duration_months": 2},
            {"month": 2, "kind": "unexpected_expense", "amount": D("200")},
            {
                "month": 4,
                "kind": "new_goal",
                "goal": {"key": "repair", "target": D("50")},
            },
            {
                "month": 4,
                "kind": "allocate",
                "allocations": [
                    {"bucket": "goal", "key": "repair", "amount": D("50")},
                    {"bucket": "restricted_investment", "amount": D("100")},
                ],
            },
        ]
        result = simulate(data)
        self.assertEqual(
            [row["net_income"] for row in result["timeline"]],
            [normal_income, 0, 0, normal_income],
        )
        self.assertEqual(
            result["goals"]["repair"]["completion_period"], date(2026, 3, 1)
        )
        self.assertEqual(result["ending"]["restricted_investments"], D("100"))
