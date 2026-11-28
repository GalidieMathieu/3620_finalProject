"""Shared monthly ledger for validated simulation-v1 configurations."""

from collections import defaultdict
from datetime import date
from decimal import Decimal, localcontext

from .finance import Loan, ONE, ZERO, money, monthly_effective, monthly_pay

ENGINE_VERSION = "northstar-monthly/1"
CONVENTIONS_VERSION = "usd-monthly/1"
HOME_COSTS = (
    "monthly_property_tax",
    "monthly_insurance",
    "monthly_pmi",
    "monthly_hoa",
    "monthly_maintenance",
)


def period(start, index):
    year, month = divmod(start.month - 1 + index, 12)
    return date(start.year + year, month + 1, 1)


def normalized_income(payments):
    return sum(
        (monthly_pay(item["amount"], item["frequency"]) for item in payments), ZERO
    )


class Ledger:
    def __init__(self, baseline):
        self.cash = baseline["cash"]
        self.emergency = baseline["emergency"]
        self.down_payment = baseline["down_payment"]
        self.investment = baseline["investments"]
        self.restricted_investment = baseline.get("restricted_investments", ZERO)
        self.loans = {
            debt["key"]: Loan(debt["balance"], debt["apr"], debt["monthly_payment"])
            for debt in baseline["debts"]
        }
        self.goals = {goal["key"]: goal["balance"] for goal in baseline["goals"]}
        self.targets = {goal["key"]: goal["target"] for goal in baseline["goals"]}
        self.income = normalized_income(baseline["income"])
        self.gross = (
            normalized_income(baseline["gross_income"])
            if "gross_income" in baseline
            else None
        )
        self.essential = baseline["essential_expenses"]
        self.discretionary = baseline["discretionary_expenses"]
        self.rent = baseline["rent"]
        self.home_value = ZERO
        self.home_costs = {}
        self.mortgage = None
        self.arrears = ZERO

    def balances(self):
        cash_assets = (
            self.cash
            + self.emergency
            + self.down_payment
            + sum(self.goals.values(), ZERO)
        )
        liquid_assets = cash_assets + self.investment
        financial_assets = liquid_assets + self.restricted_investment
        mortgage_balance = self.mortgage.balance if self.mortgage else ZERO
        debt_balances = {key: loan.balance for key, loan in self.loans.items()}
        liabilities = (
            mortgage_balance + sum(debt_balances.values(), ZERO) + self.arrears
        )
        return {
            "cash": self.cash,
            "emergency": self.emergency,
            "down_payment": self.down_payment,
            "investments": self.investment,
            "restricted_investments": self.restricted_investment,
            "goal_balances": dict(self.goals),
            "debt_balances": debt_balances,
            "mortgage_balance": mortgage_balance,
            "arrears": self.arrears,
            "property_value": self.home_value,
            "home_equity": self.home_value - mortgage_balance,
            "financial_assets": financial_assets,
            "total_assets": financial_assets + self.home_value,
            "total_liabilities": liabilities,
            "liquid_assets": liquid_assets,
            "liquid_net_worth": liquid_assets - liabilities,
            "net_worth": financial_assets + self.home_value - liabilities,
        }

    def withdraw(self, amount, *, essential=False):
        from_cash = min(self.cash, amount)
        self.cash -= from_cash
        if not essential:
            return from_cash
        from_emergency = min(self.emergency, amount - from_cash)
        self.emergency -= from_emergency
        return from_cash + from_emergency

    def pay_bill(self, amount, *, essential=False):
        paid = self.withdraw(amount, essential=essential)
        self.arrears += amount - paid
        return paid

    def pay_loan(self, loan):
        interest, due = loan.due()
        paid = self.withdraw(due, essential=True)
        interest_paid, principal = loan.post_payment(paid, interest)
        self.arrears += interest - interest_paid
        return {
            "scheduled": due,
            "paid": paid,
            "interest_charged": interest,
            "interest_paid": interest_paid,
            "principal": principal,
            "shortfall": max(due, interest) - paid,
        }

    def ownership_costs(self):
        costs = self.home_costs.copy()
        if self.mortgage:
            if not self.mortgage.balance:
                costs["monthly_pmi"] = ZERO
        return costs


def purchase(ledger, home, constraints, quoted_price, month, *, execute=True):
    home = home or {}
    required = {"price", "down_payment", "closing_costs", *HOME_COSTS} - {"monthly_pmi"}
    if quoted_price is None or home.get("down_payment", ZERO) < quoted_price:
        required.update(("apr", "term_months", "monthly_pmi"))
    missing = sorted(required.difference(home))
    funds = ledger.cash + ledger.down_payment
    result = {
        "month": month,
        "down_payment_funds": funds,
        "property_price": quoted_price,
        "required_cash": None,
        "closing_costs": home.get("closing_costs"),
        "emergency_remaining": ledger.emergency,
        "cash_remaining": None,
        "mortgage_payment": None,
        "monthly_ownership_cost": None,
        "monthly_surplus": None,
        "debt_to_income": None,
        "status": "insufficient_information",
        "warnings": [],
    }
    if missing:
        result["warnings"].append("missing_purchase_inputs")
        result["missing_inputs"] = missing
        return result

    down = home["down_payment"]
    required_cash = down + home["closing_costs"]
    remaining_cash = ledger.cash - max(ZERO, required_cash - ledger.down_payment)
    result.update(required_cash=required_cash, cash_remaining=remaining_cash)
    if down > quoted_price:
        result.update(status="not_feasible", warnings=["down_payment_exceeds_price"])
        return result

    loan = Loan.mortgage(
        quoted_price - down, home.get("apr", ZERO), home.get("term_months", 1)
    )
    costs = {key: home.get(key, ZERO) for key in HOME_COSTS}
    cutoff = home.get("pmi_cancellation_ltv")
    if not loan.balance or cutoff is not None and loan.balance <= quoted_price * cutoff:
        costs["monthly_pmi"] = ZERO
    payment = loan.due()[1]
    ownership = payment + sum(costs.values(), ZERO)
    debts = sum((max(*debt.due()) for debt in ledger.loans.values()), ZERO)
    surplus = (
        ledger.income
        - ledger.essential
        - ledger.discretionary
        - ownership
        - debts
        - ledger.arrears
    )
    dti = (
        (ownership - costs["monthly_maintenance"] + debts) / ledger.gross
        if ledger.gross
        else None
    )
    result.update(
        mortgage_payment=payment,
        monthly_ownership_cost=ownership,
        monthly_surplus=surplus,
        debt_to_income=dti,
    )

    failures = []
    if funds < required_cash:
        failures.append("upfront_cash_shortfall")
    if remaining_cash < constraints["minimum_cash"]:
        failures.append("cash_below_minimum")
    if ledger.emergency < constraints["emergency_minimum"]:
        failures.append("emergency_below_minimum")
    if surplus < constraints["minimum_monthly_surplus"]:
        failures.append("monthly_surplus_below_minimum")
    maximum_dti = constraints.get("maximum_dti")
    if dti is not None and maximum_dti is not None and dti > maximum_dti:
        failures.append("dti_above_maximum")

    status = "not_feasible" if failures else "feasible"
    if maximum_dti is not None and dti is None:
        failures.append("gross_income_required_for_dti")
        if status == "feasible":
            status = "insufficient_information"
    result.update(status=status, warnings=failures)
    if status == "feasible" and execute:
        ledger.cash = remaining_cash
        ledger.down_payment = max(ZERO, ledger.down_payment - required_cash)
        ledger.home_value = quoted_price
        ledger.home_costs = {key: home.get(key, ZERO) for key in HOME_COSTS}
        ledger.mortgage = loan
    return result


def sell(ledger, rate):
    if not ledger.mortgage:
        return {"status": "unavailable", "reason": "no_owned_home"}
    if rate is None:
        return {"status": "unavailable", "reason": "missing_selling_cost_rate"}
    costs = money(ledger.home_value * rate)
    proceeds = ledger.home_value - costs - ledger.mortgage.balance
    if ledger.cash + proceeds < ZERO:
        return {
            "status": "not_feasible",
            "reason": "sale_cash_shortfall",
            "net_proceeds": proceeds,
        }
    ledger.cash += proceeds
    ledger.home_value = ZERO
    ledger.mortgage = None
    ledger.home_costs = {}
    return {"status": "sold", "selling_costs": costs, "net_proceeds": proceeds}


def transfer(ledger, event):
    source, destination = event["source"], event["destination"]
    moved = min(getattr(ledger, source), event["amount"])
    setattr(ledger, source, getattr(ledger, source) - moved)
    setattr(ledger, destination, getattr(ledger, destination) + moved)
    return {
        "kind": "transfer",
        "amount_moved": moved,
        "shortfall": event["amount"] - moved,
    }


def allocate(ledger, rules, budget):
    available = min(ledger.cash, max(ZERO, budget))
    remaining = available
    movements = []
    for rule in rules:
        bucket, key = rule["bucket"], rule.get("key")
        requested = (
            rule["amount"] if "amount" in rule else money(available * rule["fraction"])
        )
        requested = min(remaining, requested)
        cap = rule.get("cap")
        if bucket in ("debt", "mortgage"):
            loan = ledger.loans[key] if bucket == "debt" else ledger.mortgage
            paid = (
                loan.prepay(min(requested, cap) if cap is not None else requested)
                if loan
                else ZERO
            )
        elif bucket == "goal":
            ceiling = (
                min(ledger.targets[key], cap)
                if cap is not None
                else ledger.targets[key]
            )
            paid = min(requested, max(ZERO, ceiling - ledger.goals[key]))
            ledger.goals[key] += paid
        else:
            balance = getattr(ledger, bucket)
            paid = (
                min(requested, max(ZERO, cap - balance))
                if cap is not None
                else requested
            )
            if bucket != "cash":
                setattr(ledger, bucket, balance + paid)
        if bucket != "cash":
            ledger.cash -= paid
        remaining -= paid
        movements.append({"bucket": bucket, "key": key, "amount": paid})
    return movements


def grow(ledger, rates):
    earnings = {}
    for bucket in (
        "cash",
        "emergency",
        "down_payment",
        "investment",
        "restricted_investment",
    ):
        balance = getattr(ledger, bucket)
        rate = (
            rates["investment"]
            if bucket in ("investment", "restricted_investment")
            else rates["savings"]
        )
        earnings[bucket] = money(balance * rate)
        setattr(ledger, bucket, balance + earnings[bucket])
    goal_interest = {
        key: money(balance * rates["savings"]) for key, balance in ledger.goals.items()
    }
    for key, earned in goal_interest.items():
        ledger.goals[key] += earned
    earnings["goals"] = goal_interest
    return earnings


def simulate(configuration, references=()):
    """Run an independently validated configuration without database or network access."""
    with localcontext() as context:
        context.prec = 50
        return run_months(configuration, references)


def run_months(configuration, references):
    scenario = configuration["scenario"]
    ledger = Ledger(configuration["baseline"])
    opening = ledger.balances()
    rates = {
        key: monthly_effective(value) for key, value in configuration["growth"].items()
    }
    events_by_month = defaultdict(list)
    for event in scenario["events"]:
        events_by_month[event["month"]].append(event)
    rules = scenario["allocations"]
    strategy = scenario["strategy"]
    home = scenario.get("home", {})
    quoted_price = home.get("price")
    scheduled_month = 1 if strategy == "buy" else scenario.get("purchase_month")
    purchases = []
    successful_purchase = None
    goal_months = {
        key: 0 for key, target in ledger.targets.items() if ledger.goals[key] >= target
    }
    timeline = []
    warnings = {"deterministic_projection"}
    if any(reference["status"] == "unavailable" for reference in references):
        warnings.add("market_reference_unavailable")
    inflation_index = ONE
    constraints = scenario["constraints"]
    fields = {
        "income": "income",
        "gross_income": "gross",
        "essential": "essential",
        "discretionary": "discretionary",
        "rent": "rent",
    }

    for month in range(1, configuration["horizon_months"] + 1):
        applied = []
        transaction_costs = ZERO
        extra_debt = []
        explicitly_requested = False
        for event in events_by_month[month]:
            kind = event["kind"]
            if kind in fields:
                setattr(ledger, fields[kind], event["amount"])
                applied.append({"kind": kind, "amount": event["amount"]})
            elif kind == "allocate":
                rules = event["allocations"]
                applied.append({"kind": kind})
            elif kind == "transfer":
                applied.append(transfer(ledger, event))
            elif kind == "extra_debt":
                extra_debt.append(event)
            elif kind == "sell":
                sale = sell(ledger, home.get("selling_cost_rate"))
                transaction_costs += sale.get("selling_costs", ZERO)
                applied.append({"kind": "sell", **sale})
            elif kind == "purchase":
                explicitly_requested = True

        if successful_purchase is None and (
            explicitly_requested or scheduled_month == month or strategy == "when_ready"
        ):
            attempt = purchase(ledger, home, constraints, quoted_price, month)
            attempt["period"] = period(configuration["start_period"], month - 1)
            purchases.append(attempt)
            if attempt["status"] == "feasible":
                successful_purchase = attempt
                transaction_costs += attempt["closing_costs"]
            else:
                warnings.add("purchase_constraints_unmet")

        occupied = ledger.mortgage is not None
        interest_earned = grow(ledger, rates)
        opening_arrears = ledger.arrears
        ledger.cash += ledger.income
        essential_paid = ledger.pay_bill(ledger.essential, essential=True)
        costs = ledger.ownership_costs()
        if occupied:
            cutoff = home.get("pmi_cancellation_ltv")
            if (
                cutoff is not None
                and ledger.mortgage.balance <= ledger.home_value * cutoff
            ):
                costs["monthly_pmi"] = ZERO
        rent = ZERO if occupied else ledger.rent
        housing_bills = rent + sum(costs.values(), ZERO)
        housing_bills_paid = ledger.pay_bill(housing_bills, essential=True)
        mortgage = ledger.pay_loan(ledger.mortgage) if occupied else None
        debt_payments = {
            key: ledger.pay_loan(debt) for key, debt in ledger.loans.items()
        }
        prior_arrears_paid = ledger.withdraw(opening_arrears, essential=True)
        ledger.arrears -= prior_arrears_paid
        discretionary_paid = ledger.pay_bill(ledger.discretionary)

        scheduled_debt = sum(
            (item["scheduled"] for item in debt_payments.values()), ZERO
        )
        debt_paid = sum((item["paid"] for item in debt_payments.values()), ZERO)
        debt_required = sum(
            (
                max(item["scheduled"], item["interest_charged"])
                for item in debt_payments.values()
            ),
            ZERO,
        )
        mortgage_required = (
            max(mortgage["scheduled"], mortgage["interest_charged"])
            if mortgage
            else ZERO
        )
        housing_paid = housing_bills_paid + (mortgage["paid"] if mortgage else ZERO)
        housing_due = housing_bills + (mortgage["scheduled"] if mortgage else ZERO)
        dti = (
            (housing_due - costs["monthly_maintenance"] + scheduled_debt) / ledger.gross
            if occupied and ledger.gross
            else None
        )
        required_outflows = (
            ledger.essential
            + ledger.discretionary
            + housing_bills
            + mortgage_required
            + debt_required
            + opening_arrears
        )
        cash_flow = ledger.income - required_outflows
        shortfall = (
            required_outflows
            - essential_paid
            - discretionary_paid
            - housing_paid
            - debt_paid
            - prior_arrears_paid
        )
        if shortfall:
            warnings.add("payment_shortfall")

        extra_paid = ZERO
        for event in extra_debt:
            debt = ledger.loans[event["debt_key"]]
            requested = min(debt.balance, event["amount"])
            paid = debt.prepay(ledger.withdraw(requested))
            extra_paid += paid
            applied.append(
                {
                    "kind": "extra_debt",
                    "debt_key": event["debt_key"],
                    "amount_paid": paid,
                    "shortfall": requested - paid,
                }
            )
        allocations = allocate(ledger, rules, cash_flow - extra_paid)

        if occupied:
            ledger.home_value += money(ledger.home_value * rates["home_value"])
        snapshot = ledger.balances()
        for key, target in ledger.targets.items():
            if ledger.goals[key] >= target:
                goal_months.setdefault(key, month)
        inflation_index *= ONE + rates["inflation"]
        essential_commitment = ledger.essential + housing_due + scheduled_debt
        timeline.append(
            {
                "month": month,
                "period": period(configuration["start_period"], month - 1),
                **snapshot,
                "real_net_worth": money(snapshot["net_worth"] / inflation_index),
                "inflation_index": inflation_index.quantize(Decimal("0.00000001")),
                "net_income": ledger.income,
                "gross_income": ledger.gross,
                "essential_expenses": ledger.essential,
                "discretionary_expenses": ledger.discretionary,
                "essential_paid": essential_paid,
                "discretionary_paid": discretionary_paid,
                "housing_tenure": "own" if occupied else "rent",
                "rent": rent,
                "ownership_costs": costs,
                "housing_cost": housing_due,
                "housing_paid": housing_paid,
                "housing_transaction_costs": transaction_costs,
                "debt_to_income": dti,
                "housing_economic_cost": housing_bills
                + (mortgage["interest_charged"] if mortgage else ZERO),
                "mortgage_payment": mortgage,
                "debt_payments": debt_payments,
                "prior_arrears_paid": prior_arrears_paid,
                "shortfall": shortfall,
                "cash_flow": cash_flow,
                "emergency_months": (
                    (ledger.emergency / essential_commitment).quantize(Decimal("0.01"))
                    if essential_commitment
                    else None
                ),
                "interest_and_returns": interest_earned,
                "allocations": allocations,
                "events": applied,
                "extra_debt_paid": extra_paid,
            }
        )
        ledger.rent += money(ledger.rent * rates["rent"])
        ledger.essential += money(ledger.essential * rates["inflation"])
        ledger.discretionary += money(ledger.discretionary * rates["inflation"])
        if quoted_price is not None:
            quoted_price += money(quoted_price * rates["home_value"])
        for key in ledger.home_costs:
            if key != "monthly_pmi":
                ledger.home_costs[key] += money(
                    ledger.home_costs[key] * rates["inflation"]
                )

    ending = ledger.balances()
    goals = {
        key: {
            "target": target,
            "balance": ledger.goals[key],
            "completion_month": goal_months.get(key),
            "completion_period": (
                period(configuration["start_period"], max(0, goal_months[key] - 1))
                if key in goal_months
                else None
            ),
        }
        for key, target in ledger.targets.items()
    }
    if successful_purchase:
        purchase_rows = [
            row for row in timeline if row["month"] >= successful_purchase["month"]
        ]
        maximum_dti = constraints.get("maximum_dti")
        sustainable = all(
            row["cash_flow"] >= constraints["minimum_monthly_surplus"]
            and not row["shortfall"]
            and row["cash"] >= constraints["minimum_cash"]
            and row["emergency"] >= constraints["emergency_minimum"]
            and (
                maximum_dti is None
                or row["housing_tenure"] != "own"
                or row["debt_to_income"] is not None
                and row["debt_to_income"] <= maximum_dti
            )
            for row in purchase_rows
        )
        successful_purchase["sustainable_over_horizon"] = sustainable
        if not sustainable:
            warnings.add("post_purchase_constraints_unmet")
    else:
        sustainable = None

    return {
        "schema_version": configuration["schema_version"],
        "scenario_key": scenario["key"],
        "engine_version": ENGINE_VERSION,
        "conventions_version": CONVENTIONS_VERSION,
        "assumption_snapshot": configuration,
        "market_references": list(references),
        "data_origins": {
            "baseline": "user_input",
            "growth": "assumption",
            "home": "user_input_or_assumption",
            "timeline": "calculated_projection",
            "market_references": "historical_reference",
        },
        "opening": opening,
        "ending": ending,
        "timeline": timeline,
        "goals": goals,
        "purchase_attempts": purchases,
        "summary": {
            "net_worth": ending["net_worth"],
            "liquid_assets": ending["liquid_assets"],
            "ending_debt": ending["total_liabilities"],
            "home_equity": ending["home_equity"],
            "mortgage_balance": ending["mortgage_balance"],
            "ending_emergency": ending["emergency"],
            "months_with_shortfall": sum(row["shortfall"] > ZERO for row in timeline),
            "total_housing_paid": sum((row["housing_paid"] for row in timeline), ZERO),
            "total_housing_transaction_costs": sum(
                (row["housing_transaction_costs"] for row in timeline), ZERO
            ),
            "total_housing_economic_cost": sum(
                (
                    row["housing_economic_cost"] + row["housing_transaction_costs"]
                    for row in timeline
                ),
                ZERO,
            ),
            "minimum_cash": min([opening["cash"], *(row["cash"] for row in timeline)]),
            "purchase_month": (
                successful_purchase["month"] if successful_purchase else None
            ),
            "purchase_sustainable": sustainable,
        },
        "warnings": sorted(warnings),
    }
