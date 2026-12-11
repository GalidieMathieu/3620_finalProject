"""Print the synthetic classroom fixtures using the configured Simulation engine.

From a configured development environment:
  cd backend
  python manage.py shell --no-imports -c "exec(open('../scripts/generate_classroom_examples.py').read())"
"""

import json

from apps.simulation.serializers import SimulationInput
from apps.simulation.services import calculate, frozen

GROWTH = {"savings": "0.03", "investment": "0.06", "inflation": "0.025", "rent": "0.03", "home_value": "0.035"}
HOME = {
    "price": "420000", "down_payment": "84000", "apr": "0.063", "term_months": 360,
    "closing_costs": "10000", "monthly_property_tax": "245", "monthly_insurance": "130",
    "monthly_pmi": "0", "monthly_hoa": "80", "monthly_maintenance": "350", "selling_cost_rate": "0.06",
}
MONTH_FIELDS = (
    "month", "period", "cash", "emergency", "down_payment", "investments", "restricted_investments",
    "goal_balances", "debt_balances", "mortgage_balance", "arrears", "property_value", "home_equity",
    "total_liabilities", "liquid_assets", "liquid_net_worth", "net_worth", "real_net_worth", "net_income",
    "essential_expenses", "discretionary_expenses", "housing_tenure", "rent", "housing_cost", "housing_paid",
    "housing_transaction_costs", "debt_to_income", "housing_economic_cost", "mortgage_payment", "debt_payments",
    "shortfall", "cash_flow", "emergency_months",
)


def choice(name, key, strategy="allocate", bucket="investment", debt_key=None, **settings):
    allocation = {"bucket": bucket, "fraction": "1"}
    if debt_key:
        allocation["key"] = debt_key
    return {"name": name, "inputs": {
        "key": key, "strategy": strategy, "allocations": [allocation], **settings,
    }}


def example(income, cash, rent, essentials, discretionary, scenarios, *, months=36, gross=None, debt=None, down_payment="0"):
    baseline = {
        "income": [{"amount": income, "frequency": "monthly"}],
        "essential_expenses": essentials, "discretionary_expenses": discretionary, "rent": rent,
        "cash": cash, "emergency": "12000", "down_payment": down_payment,
        "investments": "0", "restricted_investments": "0", "debts": [debt] if debt else [], "goals": [],
    }
    if gross:
        baseline["gross_income"] = [{"amount": gross, "frequency": "monthly"}]
    plan = {"start_period": "2027-01-01", "horizon_months": months, "baseline": baseline, "growth": GROWTH}
    results, inputs = [], []
    for scenario in scenarios:
        serializer = SimulationInput(data={**plan, "scenario": scenario["inputs"]})
        serializer.is_valid(raise_exception=True)
        configuration = serializer.validated_data
        inputs.append({"name": scenario["name"], "inputs": configuration["scenario"]})
        result = calculate(configuration, [])
        result["timeline"] = [{key: row[key] for key in MONTH_FIELDS} for row in result["timeline"]]
        results.append(result)
    return {"plan": plan, "scenarios": inputs, "results": results}


examples = {
    "housing": example("7600", "88000", "1750", "2100", "1000", [
        choice("Rent and invest", "rent-and-invest", "rent"),
        choice("Buy a home", "buy-a-home", "buy", home=HOME),
    ], months=60, gross="10000", down_payment="22000"),
    "savings": example("4800", "12000", "1300", "1400", "600", [
        choice("Save in cash", "save-in-cash", bucket="cash"),
        choice("Invest the surplus", "invest-surplus"),
    ]),
    "goals": example("5300", "9000", "1450", "1550", "700", [
        choice("Pay debt faster", "pay-debt", bucket="debt", debt_key="car-loan"),
        choice("Build cash savings", "build-savings", bucket="cash"),
    ], debt={"key": "car-loan", "balance": "18000", "apr": "0.095", "monthly_payment": "420"}),
}
print(json.dumps(frozen(examples), separators=(",", ":")))
