"""Shared monthly ledger for validated simulation-v1 configurations."""

from collections import defaultdict
from datetime import date
from decimal import Decimal, localcontext

from .finance import Loan, ONE, ZERO, money, monthly_effective, monthly_pay
from .rental import RentalIncome, RentalProperty

ENGINE_VERSION = "northstar-monthly/2"
CONVENTIONS_VERSION = "usd-monthly/2"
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


def opening_mortgage(home):
    loan = Loan.mortgage(
        home["mortgage_balance"], home.get("apr", ZERO), home.get("remaining_months", 1)
    )
    if "monthly_payment" in home:
        loan.payment = home["monthly_payment"]
    return loan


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
        self.rentals = {}
        self.primary_rental_income = None
        if home := baseline.get("owned_primary"):
            self.home_value = home["value"]
            self.home_costs = {key: home[key] for key in HOME_COSTS}
            self.mortgage = opening_mortgage(home)
            self.primary_rental_income = RentalIncome.from_home(home)
        for rental in baseline.get("owned_rentals", ()):
            self.rentals[rental["key"]] = RentalProperty(
                rental["original_purchase_price"],
                rental["value"],
                opening_mortgage(rental),
                rental["invested_cash"],
                {key: rental[key] for key in HOME_COSTS},
                RentalIncome.from_home(rental),
                rental.get("selling_cost_rate"),
                rental.get("pmi_cancellation_ltv"),
            )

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
        rental_value = sum((rental.value for rental in self.rentals.values()), ZERO)
        rental_mortgages = sum(
            (rental.loan.balance for rental in self.rentals.values()), ZERO
        )
        debt_balances = {key: loan.balance for key, loan in self.loans.items()}
        liabilities = (
            mortgage_balance
            + rental_mortgages
            + sum(debt_balances.values(), ZERO)
            + self.arrears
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
            "rental_property_value": rental_value,
            "rental_mortgage_balance": rental_mortgages,
            "rental_equity": rental_value - rental_mortgages,
            "rentals": {key: rental.snapshot() for key, rental in self.rentals.items()},
            "home_equity": self.home_value - mortgage_balance,
            "financial_assets": financial_assets,
            "total_assets": financial_assets + self.home_value + rental_value,
            "total_liabilities": liabilities,
            "liquid_assets": liquid_assets,
            "liquid_net_worth": liquid_assets - liabilities,
            "net_worth": financial_assets
            + self.home_value
            + rental_value
            - liabilities,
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


def purchase(
    ledger,
    home,
    constraints,
    quoted_price,
    month,
    *,
    rental_key=None,
    unexpected_expense=ZERO,
):
    home = home or {}
    required = {"price", "down_payment", "closing_costs", *HOME_COSTS} - {"monthly_pmi"}
    if quoted_price is None or home.get("down_payment", ZERO) < quoted_price:
        required.update(("apr", "term_months", "monthly_pmi"))
    missing = sorted(required.difference(home))
    use_down_payment_bucket = rental_key is None
    funds = ledger.cash + (ledger.down_payment if use_down_payment_bucket else ZERO)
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
    remaining_cash = ledger.cash - max(
        ZERO, required_cash - (ledger.down_payment if use_down_payment_bucket else ZERO)
    )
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
    rental_debt = sum(
        (max(*rental.loan.due()) for rental in ledger.rentals.values()), ZERO
    )
    rental_cash_flow = sum(
        (
            rental.income.operating_statement(sum(rental.fees().values(), ZERO))[
                "net_operating_income"
            ]
            - rental.income.capex
            - max(*rental.loan.due())
            for rental in ledger.rentals.values()
        ),
        ZERO,
    )
    income = RentalIncome.from_home(home)
    rental_net_income = (
        income.operating_statement()["net_operating_income"] - income.capex
        if income
        else ZERO
    )
    existing_primary_cost = ZERO
    if rental_key is not None:
        existing_primary_cost = (
            sum(ledger.ownership_costs().values(), ZERO) + max(*ledger.mortgage.due())
            if ledger.mortgage
            else ledger.rent
        )
    surplus = (
        ledger.income
        - ledger.essential
        - ledger.discretionary
        - ownership
        - debts
        - ledger.arrears
        - unexpected_expense
        - existing_primary_cost
        + rental_net_income
        + rental_cash_flow
    )
    dti = (
        (
            ownership - costs["monthly_maintenance"] + debts + rental_debt
            if rental_key is None
            else payment + debts + rental_debt + existing_primary_cost
        )
        / ledger.gross
        if ledger.gross
        else None
    )
    result.update(
        mortgage_payment=payment,
        mortgage_apr=loan.apr if loan.balance else None,
        mortgage_term_months=loan.remaining_months if loan.balance else None,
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
    if status == "feasible":
        ledger.cash = remaining_cash
        if rental_key is None:
            ledger.down_payment = max(ZERO, ledger.down_payment - required_cash)
            ledger.home_value = quoted_price
            ledger.home_costs = {key: home.get(key, ZERO) for key in HOME_COSTS}
            ledger.mortgage = loan
            ledger.primary_rental_income = income
        else:
            ledger.rentals[rental_key] = RentalProperty(
                quoted_price,
                quoted_price,
                loan,
                required_cash,
                {key: home.get(key, ZERO) for key in HOME_COSTS},
                income,
                home.get("selling_cost_rate"),
                home.get("pmi_cancellation_ltv"),
            )
        result["down_payment_paid"] = down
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
    ledger.primary_rental_income = None
    return {"status": "sold", "selling_costs": costs, "net_proceeds": proceeds}


def sell_rental(ledger, key):
    rental = ledger.rentals.get(key)
    if rental is None or rental.selling_rate is None:
        return {"status": "unavailable", "reason": "rental_or_selling_rate_missing"}
    costs = money(rental.value * rental.selling_rate)
    proceeds = rental.value - rental.loan.balance - costs
    if ledger.cash + proceeds < ZERO:
        return {
            "status": "not_feasible",
            "reason": "sale_cash_shortfall",
            "net_proceeds": proceeds,
        }
    ledger.cash += proceeds
    del ledger.rentals[key]
    return {
        "status": "sold",
        "selling_costs": costs,
        "net_proceeds": proceeds,
        "pre_tax_disposal_gain": rental.value - rental.price - costs,
    }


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


def portfolio_returns(portfolio):
    return {
        bucket: [
            (
                asset["weight"],
                monthly_effective(asset["annual_return"]),
                -monthly_effective(-asset["annual_fee_drag"]),
                -monthly_effective(-asset["annual_tax_drag"]),
            )
            for asset in portfolio[account]
        ]
        for account, bucket in (
            ("taxable", "investment"),
            ("retirement", "restricted_investment"),
        )
        if account in portfolio
    }


def grow(ledger, rates, portfolios):
    earnings = {}
    portfolio_costs = {}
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
        if bucket in portfolios:
            gross = fee = tax = ZERO
            for weight, asset_rate, fee_rate, tax_rate in portfolios[bucket]:
                asset_balance = balance * weight
                asset_gross = asset_balance * asset_rate
                asset_fee = (asset_balance + asset_gross) * fee_rate
                asset_tax = (asset_balance + asset_gross - asset_fee) * tax_rate
                gross += asset_gross
                fee += asset_fee
                tax += asset_tax
            earnings[bucket] = money(gross - fee - tax)
            portfolio_costs[bucket] = {
                "gross_return": money(gross),
                "estimated_fee_drag": money(fee),
                "estimated_tax_drag": money(tax),
                "net_return": earnings[bucket],
            }
        else:
            earnings[bucket] = money(balance * rate)
        setattr(ledger, bucket, balance + earnings[bucket])
    goal_interest = {
        key: money(balance * rates["savings"]) for key, balance in ledger.goals.items()
    }
    for key, earned in goal_interest.items():
        ledger.goals[key] += earned
    earnings["goals"] = goal_interest
    return earnings, portfolio_costs


def simulate(configuration, references=()):
    """Run an independently validated configuration without database or network access."""
    with localcontext() as context:
        context.prec = 50
        return run_months(configuration, references)


def run_months(configuration, references):
    scenario = configuration["scenario"]
    ledger = Ledger(configuration["baseline"])
    opening = ledger.balances()
    planning_rates = {
        key: monthly_effective(value) for key, value in configuration["growth"].items()
    }
    forecast_rates = {
        key: (monthly_effective(value["rate"]), value["months"])
        for key, value in configuration.get("forecast_growth", {}).items()
    }
    events_by_month = defaultdict(list)
    for event in scenario["events"]:
        events_by_month[event["month"]].append(event)
    rules = scenario["allocations"]
    portfolios = portfolio_returns(scenario.get("portfolio", {}))
    strategy = scenario["strategy"]
    home = scenario.get("home", {})
    owned_home = configuration["baseline"].get("owned_primary", {})
    owned_key = "primary-opening" if owned_home else None
    quoted_price = home.get("price")
    scheduled_month = 1 if strategy == "buy" else scenario.get("purchase_month")
    purchases = []
    successful_purchase = None
    interruption_end = 0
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
        rates = {
            **planning_rates,
            **{
                key: rate
                for key, (rate, months) in forecast_rates.items()
                if month <= months
            },
        }
        applied = []
        transaction_costs = ZERO
        extra_debt = []
        requested_purchase = None
        rental_purchases = []
        rental_changes = []
        withdrawal_costs = ZERO
        unexpected_expense = ZERO
        for event in events_by_month[month]:
            kind = event["kind"]
            if kind in fields:
                setattr(ledger, fields[kind], event["amount"])
                applied.append({"kind": kind, "amount": event["amount"]})
            elif kind == "allocate":
                rules = event["allocations"]
                applied.append({"kind": kind})
            elif kind == "portfolio":
                portfolios = portfolio_returns(event["portfolio"])
                applied.append({"kind": kind})
            elif kind == "transfer":
                applied.append(transfer(ledger, event))
            elif kind == "investment_withdrawal":
                bucket = (
                    "investment"
                    if event["account"] == "taxable"
                    else "restricted_investment"
                )
                gross = min(getattr(ledger, bucket), event["amount"])
                cost = money(gross * event.get("transaction_cost_rate", ZERO))
                withholding = money(
                    (gross - cost) * event.get("withholding_rate", ZERO)
                )
                setattr(ledger, bucket, getattr(ledger, bucket) - gross)
                net = gross - cost - withholding
                ledger.cash += net
                withdrawal_costs += cost + withholding
                applied.append(
                    {
                        "kind": kind,
                        "account": event["account"],
                        "gross_withdrawal": gross,
                        "transaction_cost": cost,
                        "withholding": withholding,
                        "net_to_cash": net,
                        "shortfall": event["amount"] - gross,
                    }
                )
            elif kind in ("extra_debt", "mortgage_payoff"):
                extra_debt.append(event)
            elif kind == "sell":
                sale = sell(ledger, owned_home.get("selling_cost_rate"))
                transaction_costs += sale.get("selling_costs", ZERO)
                applied.append({"kind": "sell", "property_key": owned_key, **sale})
                if sale["status"] == "sold":
                    owned_key, owned_home = None, {}
            elif kind == "purchase":
                requested_purchase = event
            elif kind == "rental_purchase":
                rental_purchases.append(event)
            elif kind == "rental_terms":
                rental_changes.append(event)
            elif kind == "rental_sell":
                sale = sell_rental(ledger, event["property_key"])
                transaction_costs += sale.get("selling_costs", ZERO)
                applied.append(
                    {"kind": kind, "property_key": event["property_key"], **sale}
                )
            elif kind == "unexpected_expense":
                unexpected_expense += event["amount"]
                applied.append({"kind": kind, "amount": event["amount"]})
            elif kind == "income_interruption":
                interruption_end = max(
                    interruption_end, month + event["duration_months"] - 1
                )
                applied.append({"kind": kind, "through_month": interruption_end})
            elif kind == "new_goal":
                goal = event["goal"]
                ledger.goals[goal["key"]] = ZERO
                ledger.targets[goal["key"]] = goal["target"]
                applied.append(
                    {"kind": kind, "goal_key": goal["key"], "target": goal["target"]}
                )
            elif kind == "financing":
                home = {**home, "apr": event["apr"]}
                applied.append({"kind": kind, "apr": event["apr"]})

        normal_income, normal_gross = ledger.income, ledger.gross
        if month <= interruption_end:
            ledger.income = ZERO
            ledger.gross = ZERO if normal_gross is not None else None
        if (
            requested_purchase is not None
            or scheduled_month == month
            or (successful_purchase is None and strategy == "when_ready")
        ):
            new_home = (
                requested_purchase.get("home")
                if requested_purchase is not None
                else None
            )
            candidate_home = new_home if new_home is not None else home
            candidate_price = (
                new_home.get("price") if new_home is not None else quoted_price
            )
            if ledger.mortgage is not None:
                attempt = {
                    "month": month,
                    "status": "not_feasible",
                    "warnings": ["existing_primary_home"],
                }
            else:
                attempt = purchase(
                    ledger,
                    candidate_home,
                    constraints,
                    candidate_price,
                    month,
                    unexpected_expense=unexpected_expense,
                )
            attempt["period"] = period(configuration["start_period"], month - 1)
            attempt["property_key"] = f"primary-{month}"
            purchases.append(attempt)
            if attempt["status"] == "feasible":
                if successful_purchase is None:
                    successful_purchase = attempt
                owned_key, owned_home = attempt["property_key"], candidate_home
                transaction_costs += attempt["closing_costs"]
            else:
                warnings.add("purchase_constraints_unmet")
        for event in rental_purchases:
            rental_home, key = event["home"], event["property_key"]
            if key in ledger.rentals:
                continue
            attempt = purchase(
                ledger,
                rental_home,
                constraints,
                rental_home.get("price"),
                month,
                rental_key=key,
                unexpected_expense=unexpected_expense,
            )
            applied.append({"kind": "rental_purchase", "property_key": key, **attempt})
            if attempt["status"] == "feasible":
                transaction_costs += attempt["closing_costs"]
            else:
                warnings.add("rental_purchase_constraints_unmet")
        for event in rental_changes:
            key = event["property_key"]
            income = RentalIncome.from_home(event)
            if key == "primary" and ledger.mortgage is not None:
                ledger.primary_rental_income = income
            elif key in ledger.rentals:
                ledger.rentals[key].income = income
            else:
                applied.append(
                    {
                        "kind": event["kind"],
                        "property_key": key,
                        "status": "unavailable",
                    }
                )
                continue
            applied.append(
                {"kind": event["kind"], "property_key": key, "status": "applied"}
            )

        occupied = ledger.mortgage is not None
        interest_earned, portfolio_costs = grow(ledger, rates, portfolios)
        opening_arrears = ledger.arrears
        ledger.cash += ledger.income
        primary_rental = ledger.primary_rental_income
        primary_rental_statement = (
            primary_rental.operating_statement() if primary_rental else None
        )
        if primary_rental_statement:
            primary_rental_statement["scope"] = "incremental_primary_home_rental"
        rental_statements = {
            key: rental.income.operating_statement(
                sum(
                    (
                        value
                        for name, value in rental.fees().items()
                        if name != "monthly_pmi"
                    ),
                    ZERO,
                )
            )
            for key, rental in ledger.rentals.items()
        }
        if primary_rental_statement:
            rental_statements[owned_key] = primary_rental_statement
        rental_income = sum(
            (row["rent_received"] for row in rental_statements.values()), ZERO
        )
        ledger.cash += rental_income
        essential_paid = ledger.pay_bill(ledger.essential, essential=True)
        costs = ledger.ownership_costs()
        if occupied:
            cutoff = owned_home.get("pmi_cancellation_ltv")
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
        rental_due = rental_paid = rental_debt_due = rental_economic_cost = ZERO
        for key, statement in rental_statements.items():
            rental = ledger.rentals.get(key) if key != owned_key else None
            monthly_financing_fee = (
                rental.fees().get("monthly_pmi", ZERO) if rental else ZERO
            )
            bill = (
                statement["operating_costs"]
                + statement["capital_expenditure"]
                + monthly_financing_fee
            )
            paid = ledger.pay_bill(bill, essential=True)
            financing = ledger.pay_loan(rental.loan) if rental else None
            scheduled = financing["scheduled"] if financing else ZERO
            required = (
                max(scheduled, financing["interest_charged"]) if financing else ZERO
            )
            paid += financing["paid"] if financing else ZERO
            rental_due += bill + required
            rental_paid += paid
            rental_debt_due += scheduled
            rental_economic_cost += bill + (
                financing["interest_charged"] if financing else ZERO
            )
            statement.update(
                financing_fee=monthly_financing_fee,
                mortgage_payment=financing,
                required_outflow=bill + required,
                paid_outflow=paid,
                after_financing_cash_flow=statement["rent_received"] - bill - required,
                debt_service_coverage=(
                    statement["net_operating_income"]
                    / (scheduled + monthly_financing_fee)
                    if scheduled + monthly_financing_fee
                    else None
                ),
            )
            if rental:
                rental.cash_flow_to_date += statement["after_financing_cash_flow"]
        prior_arrears_paid = ledger.withdraw(opening_arrears, essential=True)
        ledger.arrears -= prior_arrears_paid
        unexpected_paid = ledger.pay_bill(unexpected_expense, essential=True)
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
            (
                housing_due
                - costs["monthly_maintenance"]
                + scheduled_debt
                + rental_debt_due
            )
            / ledger.gross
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
            + unexpected_expense
            + rental_due
        )
        cash_flow = ledger.income + rental_income - required_outflows
        shortfall = (
            required_outflows
            - essential_paid
            - discretionary_paid
            - housing_paid
            - debt_paid
            - prior_arrears_paid
            - unexpected_paid
            - rental_paid
        )
        if shortfall:
            warnings.add("payment_shortfall")

        extra_paid = ZERO
        for event in extra_debt:
            key = event.get("debt_key")
            debt = ledger.loans[key] if key is not None else ledger.mortgage
            balance = debt.balance if debt is not None else ZERO
            requested = min(balance, event.get("amount", balance))
            paid = debt.prepay(ledger.withdraw(requested)) if debt is not None else ZERO
            extra_paid += paid
            applied.append(
                {
                    "kind": event["kind"],
                    "debt_key": key,
                    "amount_paid": paid,
                    "shortfall": requested - paid,
                }
            )
        allocations = allocate(ledger, rules, cash_flow - extra_paid)

        appreciation = ZERO
        if occupied:
            appreciation = money(ledger.home_value * rates["home_value"])
            ledger.home_value += appreciation
        for rental in ledger.rentals.values():
            gain = money(rental.value * rates["home_value"])
            appreciation += gain
            rental.value += gain
            rental.income.escalate(rates)
            for key in rental.costs:
                if key != "monthly_pmi":
                    rental.costs[key] += money(rental.costs[key] * rates["inflation"])
        if primary_rental:
            primary_rental.escalate(rates)
        snapshot = ledger.balances()
        earnings = sum(
            (value for key, value in interest_earned.items() if key != "goals"), ZERO
        ) + sum(interest_earned["goals"].values(), ZERO)
        mortgage_interest = mortgage["interest_charged"] if mortgage else ZERO
        other_interest = sum(
            (payment["interest_charged"] for payment in debt_payments.values()), ZERO
        )
        wealth_change = (
            ledger.income
            + rental_income
            + earnings
            + appreciation
            - ledger.essential
            - ledger.discretionary
            - unexpected_expense
            - housing_bills
            - mortgage_interest
            - other_interest
            - rental_economic_cost
            - transaction_costs
            - withdrawal_costs
        )
        previous_net_worth = (timeline[-1] if timeline else opening)["net_worth"]
        reconciliation_error = (
            snapshot["net_worth"] - previous_net_worth - wealth_change
        )
        if reconciliation_error:
            raise ArithmeticError("Monthly net worth failed to reconcile.")
        for key, target in ledger.targets.items():
            if ledger.goals[key] >= target:
                goal_months.setdefault(key, month)
        inflation_index *= ONE + rates["inflation"]
        essential_commitment = (
            ledger.essential + housing_due + scheduled_debt + rental_due
        )
        timeline.append(
            {
                "month": month,
                "period": period(configuration["start_period"], month - 1),
                **snapshot,
                "real_net_worth": money(snapshot["net_worth"] / inflation_index),
                "real_liquid_net_worth": money(
                    snapshot["liquid_net_worth"] / inflation_index
                ),
                "net_worth_change": wealth_change,
                "net_worth_reconciliation_error": reconciliation_error,
                "inflation_index": inflation_index.quantize(Decimal("0.00000001")),
                "net_income": ledger.income,
                "gross_income": ledger.gross,
                "essential_expenses": ledger.essential,
                "discretionary_expenses": ledger.discretionary,
                "essential_paid": essential_paid,
                "discretionary_paid": discretionary_paid,
                "housing_tenure": "own" if occupied else "rent",
                "primary_property_key": owned_key,
                "rent": rent,
                "rental_income": rental_income,
                "rental_operations": rental_statements,
                "ownership_costs": costs,
                "housing_cost": housing_due,
                "housing_paid": housing_paid,
                "housing_transaction_costs": transaction_costs,
                "debt_to_income": dti,
                "housing_economic_cost": housing_bills + mortgage_interest,
                "rental_economic_cost": rental_economic_cost,
                "mortgage_payment": mortgage,
                "debt_payments": debt_payments,
                "prior_arrears_paid": prior_arrears_paid,
                "unexpected_expense": unexpected_expense,
                "unexpected_expense_paid": unexpected_paid,
                "shortfall": shortfall,
                "cash_flow": cash_flow,
                "emergency_months": (
                    (ledger.emergency / essential_commitment).quantize(Decimal("0.01"))
                    if essential_commitment
                    else None
                ),
                "interest_and_returns": interest_earned,
                "portfolio_returns": portfolio_costs,
                "investment_withdrawal_costs": withdrawal_costs,
                "allocations": allocations,
                "events": applied,
                "extra_debt_paid": extra_paid,
            }
        )
        ledger.income, ledger.gross = normal_income, normal_gross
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
        maximum_dti = constraints.get("maximum_dti")

        def meets_constraints(row):
            return (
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
            )

        sustainable = all(
            meets_constraints(row)
            for row in timeline
            if row["month"] >= successful_purchase["month"]
        )
        for attempt in purchases:
            if attempt["status"] == "feasible":
                attempt["sustainable_during_ownership"] = all(
                    meets_constraints(row)
                    for row in timeline
                    if row["primary_property_key"] == attempt["property_key"]
                )
        successful_purchase["sustainable_over_horizon"] = sustainable
        if not sustainable:
            warnings.add("post_purchase_constraints_unmet")
    else:
        sustainable = None
    contributions = defaultdict(lambda: ZERO)
    for row in timeline:
        for allocation in row["allocations"]:
            if allocation["bucket"] not in {"cash", "debt", "mortgage"}:
                contributions[allocation["bucket"]] += allocation["amount"]
    primary_down_payments = sum(
        (item.get("down_payment_paid", ZERO) for item in purchases), ZERO
    )
    housing_transactions = sum(
        (row["housing_transaction_costs"] for row in timeline), ZERO
    )
    rental_transactions = sum(
        (
            (
                event.get("closing_costs", ZERO)
                if event["kind"] == "rental_purchase"
                else event.get("selling_costs", ZERO)
            )
            for row in timeline
            for event in row["events"]
            if (event["kind"] == "rental_purchase" and event["status"] == "feasible")
            or (event["kind"] == "rental_sell" and event["status"] == "sold")
        ),
        ZERO,
    )
    sale_dates = [
        {"period": row["period"], "property_key": event["property_key"]}
        for row in timeline
        for event in row["events"]
        if event["kind"] in {"sell", "rental_sell"} and event["status"] == "sold"
    ]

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
            "rental_equity": ending["rental_equity"],
            "rental_mortgage_balance": ending["rental_mortgage_balance"],
            "total_rental_income": sum(
                (row["rental_income"] for row in timeline), ZERO
            ),
            "ending_cash": ending["cash"],
            "ending_liquid_net_worth": ending["liquid_net_worth"],
            "ending_investments": ending["investments"],
            "ending_restricted_investments": ending["restricted_investments"],
            "ending_other_debt": sum(ending["debt_balances"].values(), ZERO),
            "total_allocated_contributions": dict(contributions),
            "negative_cash_flow_periods": [
                row["period"] for row in timeline if row["cash_flow"] < ZERO
            ],
            "total_primary_down_payments": primary_down_payments,
            "primary_housing_cash_outflow": (
                sum((row["housing_paid"] for row in timeline), ZERO)
                + primary_down_payments
                + housing_transactions
                - rental_transactions
            ),
            "rental_transaction_costs": rental_transactions,
            "purchase_dates": [
                item["period"] for item in purchases if item["status"] == "feasible"
            ],
            "sale_dates": sale_dates,
            "ending_emergency": ending["emergency"],
            "months_with_shortfall": sum(row["shortfall"] > ZERO for row in timeline),
            "total_housing_paid": sum((row["housing_paid"] for row in timeline), ZERO),
            "total_housing_transaction_costs": housing_transactions,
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
