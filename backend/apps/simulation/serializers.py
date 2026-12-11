"""Strict version-one API inputs; the calculation engine consumes validated data."""

from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

from apps.market_data.services.simulation_references import METRICS
from .engine import HOME_COSTS
from .finance import PAYMENTS_PER_YEAR

SCHEMA_VERSION = "northstar-simulation/v1"
MAX_MONTHS = 600
MONEY_ZERO = Decimal("0.00")
RATE_ZERO = Decimal("0.00000000")


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown = set(data).difference(self.fields)
            if unknown:
                raise serializers.ValidationError(
                    {key: "Unknown field." for key in sorted(unknown)}
                )
            nulls = [
                key
                for key, value in data.items()
                if value is None and not self.fields[key].allow_null
            ]
            if nulls:
                raise serializers.ValidationError(
                    {key: "A value is required." for key in nulls}
                )
        return super().to_internal_value(data)


def money_field(**kwargs):
    return serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal(0), **kwargs
    )


def rate(minimum="-0.99", maximum="1", **kwargs):
    return serializers.DecimalField(
        max_digits=10,
        decimal_places=8,
        min_value=Decimal(minimum),
        max_value=Decimal(maximum),
        **kwargs
    )


def identifier(**kwargs):
    return serializers.RegexField(r"\A[a-zA-Z0-9_-]{1,40}\Z", max_length=40, **kwargs)


class Pay(StrictSerializer):
    amount = money_field()
    frequency = serializers.ChoiceField(
        choices=tuple(PAYMENTS_PER_YEAR), default="monthly"
    )


class Debt(StrictSerializer):
    key = identifier()
    balance = money_field()
    apr = rate("0")
    monthly_payment = money_field()


class Goal(StrictSerializer):
    key = identifier()
    target = money_field()
    balance = money_field(default=MONEY_ZERO)


class Growth(StrictSerializer):
    savings = rate(default=RATE_ZERO)
    investment = rate(default=RATE_ZERO)
    inflation = rate("-0.20", default=RATE_ZERO)
    rent = rate(default=RATE_ZERO)
    home_value = rate(default=RATE_ZERO)


class Allocation(StrictSerializer):
    bucket = serializers.ChoiceField(
        choices=(
            "cash",
            "emergency",
            "down_payment",
            "investment",
            "restricted_investment",
            "goal",
            "debt",
            "mortgage",
        )
    )
    key = identifier(required=False)
    amount = money_field(required=False)
    fraction = rate("0", required=False)
    cap = money_field(required=False)

    def validate(self, data):
        if ("amount" in data) == ("fraction" in data):
            raise serializers.ValidationError(
                "Supply exactly one of amount or fraction."
            )
        if ("key" in data) != (data["bucket"] in ("goal", "debt")):
            raise serializers.ValidationError("Supply a key for a goal or debt only.")
        return data


class RentalTerms(StrictSerializer):
    monthly_rent = money_field()
    vacancy = rate("0")
    management_fee_rate = rate("0")
    monthly_repairs = money_field()
    monthly_capex = money_field()
    management_hours_monthly = serializers.DecimalField(
        max_digits=6, decimal_places=2, min_value=Decimal(0), required=False
    )


class Home(StrictSerializer):
    price = money_field(required=False)
    down_payment = money_field(required=False)
    apr = rate("0", required=False)
    term_months = serializers.IntegerField(min_value=1, max_value=600, required=False)
    closing_costs = money_field(required=False)
    monthly_property_tax = money_field(required=False)
    monthly_insurance = money_field(required=False)
    monthly_pmi = money_field(required=False)
    pmi_cancellation_ltv = rate("0", required=False)
    monthly_hoa = money_field(required=False)
    monthly_maintenance = money_field(required=False)
    selling_cost_rate = rate("0", required=False)
    rental_income = RentalTerms(required=False)

    def validate(self, data):
        if "price" in data and not data["price"]:
            raise serializers.ValidationError(
                {"price": "A positive home price is required."}
            )
        return data


class OwnedProperty(StrictSerializer):
    value = money_field()
    mortgage_balance = money_field()
    apr = rate("0", required=False)
    remaining_months = serializers.IntegerField(
        min_value=1, max_value=600, required=False
    )
    monthly_payment = money_field(required=False)
    monthly_property_tax = money_field()
    monthly_insurance = money_field()
    monthly_pmi = money_field()
    pmi_cancellation_ltv = rate("0", required=False)
    monthly_hoa = money_field()
    monthly_maintenance = money_field()
    selling_cost_rate = rate("0", required=False)
    rental_income = RentalTerms(required=False)

    def validate(self, data):
        if not data["value"]:
            raise serializers.ValidationError(
                {"value": "Supply a positive property value."}
            )
        if data["mortgage_balance"] and not {"apr", "remaining_months"}.issubset(data):
            raise serializers.ValidationError(
                "Supply APR and remaining months for the outstanding mortgage."
            )
        return data


class OwnedRental(OwnedProperty):
    key = identifier()
    original_purchase_price = money_field()
    invested_cash = money_field()
    rental_income = RentalTerms()

    def validate(self, data):
        super().validate(data)
        if data["key"] == "primary" or data["key"].startswith("primary-"):
            raise serializers.ValidationError(
                {"key": "This key is reserved for the primary home."}
            )
        return data


class Household(StrictSerializer):
    income = Pay(many=True, max_length=20)
    gross_income = Pay(many=True, max_length=20, required=False)
    essential_expenses = money_field()
    discretionary_expenses = money_field()
    rent = money_field()
    cash = money_field()
    emergency = money_field(default=MONEY_ZERO)
    down_payment = money_field(default=MONEY_ZERO)
    investments = money_field(default=MONEY_ZERO)
    restricted_investments = money_field(default=MONEY_ZERO)
    owned_primary = OwnedProperty(required=False)
    owned_rentals = OwnedRental(many=True, max_length=5, default=list)
    debts = Debt(many=True, max_length=30, default=list)
    goals = Goal(many=True, max_length=20, default=list)

    def validate(self, data):
        for group in ("debts", "goals", "owned_rentals"):
            keys = [item["key"] for item in data[group]]
            if len(keys) != len(set(keys)):
                raise serializers.ValidationError({group: "Keys must be unique."})
        return data


class Constraints(StrictSerializer):
    emergency_minimum = money_field(default=MONEY_ZERO)
    minimum_cash = money_field(default=MONEY_ZERO)
    minimum_monthly_surplus = money_field(default=MONEY_ZERO)
    maximum_dti = rate("0", required=False)


class PortfolioAsset(StrictSerializer):
    key = identifier()
    asset_class = serializers.ChoiceField(
        choices=("cash", "treasury", "bond", "equity", "reit", "other")
    )
    weight = rate("0")
    annual_return = rate()
    annual_fee_drag = rate("0", "0.99", default=RATE_ZERO)
    annual_tax_drag = rate("0", "0.99", default=RATE_ZERO)


class Portfolio(StrictSerializer):
    taxable = PortfolioAsset(many=True, min_length=1, max_length=10, required=False)
    retirement = PortfolioAsset(many=True, min_length=1, max_length=10, required=False)

    def validate(self, data):
        for account, assets in data.items():
            if sum(asset["weight"] for asset in assets) != 1:
                raise serializers.ValidationError(
                    {account: "Asset weights must sum to one."}
                )
            if len({asset["key"] for asset in assets}) != len(assets):
                raise serializers.ValidationError(
                    {account: "Asset keys must be unique."}
                )
        return data


class Event(StrictSerializer):
    month = serializers.IntegerField(min_value=1, max_value=MAX_MONTHS)
    kind = serializers.ChoiceField(
        choices=(
            "income",
            "gross_income",
            "essential",
            "discretionary",
            "rent",
            "allocate",
            "purchase",
            "sell",
            "transfer",
            "extra_debt",
            "mortgage_payoff",
            "unexpected_expense",
            "income_interruption",
            "new_goal",
            "rental_purchase",
            "rental_sell",
            "portfolio",
            "investment_withdrawal",
            "rental_terms",
            "financing",
        )
    )
    amount = money_field(required=False)
    home = Home(required=False)
    goal = Goal(required=False)
    duration_months = serializers.IntegerField(
        min_value=1, max_value=120, required=False
    )
    property_key = identifier(required=False)
    portfolio = Portfolio(required=False)
    rental_income = RentalTerms(required=False)
    account = serializers.ChoiceField(choices=("taxable", "retirement"), required=False)
    transaction_cost_rate = rate("0", required=False)
    withholding_rate = rate("0", required=False)
    apr = rate("0", required=False)
    allocations = Allocation(many=True, required=False, max_length=30)
    source = serializers.ChoiceField(
        choices=("cash", "investment", "down_payment", "emergency"), required=False
    )
    destination = serializers.ChoiceField(
        choices=("cash", "investment", "down_payment", "emergency"), required=False
    )
    debt_key = identifier(required=False)

    def validate(self, data):
        needed = {
            "income": {"amount"},
            "gross_income": {"amount"},
            "essential": {"amount"},
            "discretionary": {"amount"},
            "rent": {"amount"},
            "allocate": {"allocations"},
            "purchase": set(),
            "sell": set(),
            "transfer": {"amount", "source", "destination"},
            "extra_debt": {"amount", "debt_key"},
            "mortgage_payoff": set(),
            "unexpected_expense": {"amount"},
            "income_interruption": {"duration_months"},
            "new_goal": {"goal"},
            "rental_purchase": {"home", "property_key"},
            "rental_sell": {"property_key"},
            "portfolio": {"portfolio"},
            "rental_terms": {"property_key", "rental_income"},
            "investment_withdrawal": {"account", "amount"},
            "financing": {"apr"},
        }[data["kind"]]
        if data["kind"] == "purchase" and "home" in data:
            needed = {"home"}
        if data["kind"] == "investment_withdrawal":
            needed |= {"transaction_cost_rate", "withholding_rate"} & data.keys()
        if set(data) - {"kind", "month"} != needed:
            raise serializers.ValidationError(
                "The fields must match the selected event kind."
            )
        if data["kind"] == "transfer" and data["source"] == data["destination"]:
            raise serializers.ValidationError("The two transfer buckets must differ.")
        if data["kind"] == "new_goal" and data["goal"]["balance"]:
            raise serializers.ValidationError(
                "A new goal starts at zero. Allocate funds separately."
            )
        if data["kind"] == "rental_purchase" and "rental_income" not in data["home"]:
            raise serializers.ValidationError(
                "Supply rental income and operating assumptions."
            )
        if data.get("property_key", "").startswith("primary-") or (
            data.get("property_key") == "primary" and data["kind"] != "rental_terms"
        ):
            raise serializers.ValidationError(
                "The primary- prefix is reserved for primary homes."
            )
        return data


class Reference(StrictSerializer):
    kind = serializers.ChoiceField(choices=tuple(METRICS))
    series_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


class HistoricalAssumption(StrictSerializer):
    kind = serializers.ChoiceField(choices=("home_value", "rent", "inflation"))
    series_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    tier = serializers.ChoiceField(
        choices=("low", "central", "high"), default="central"
    )
    lookback_years = serializers.IntegerField(min_value=3, max_value=20, default=10)
    method = serializers.ChoiceField(
        choices=("historical_reference", "evaluated_forecast"), required=False
    )
    forecast_horizon = serializers.ChoiceField(choices=(3, 6, 12), required=False)
    override = rate(required=False)

    def validate(self, data):
        if (data.get("method") == "evaluated_forecast") != ("forecast_horizon" in data):
            raise serializers.ValidationError(
                {"forecast_horizon": "Supply this for evaluated forecasts only."}
            )
        if data["kind"] == "inflation" and data.get("override", 0) < Decimal("-0.20"):
            raise serializers.ValidationError(
                {"override": "Inflation must be at least -0.20."}
            )
        return data


class ScenarioInput(StrictSerializer):
    key = identifier(default="scenario")
    strategy = serializers.ChoiceField(
        choices=("allocate", "rent", "buy", "scheduled", "when_ready"),
        default="allocate",
    )
    purchase_month = serializers.IntegerField(
        min_value=1, max_value=MAX_MONTHS, required=False
    )
    home = Home(required=False)
    constraints = Constraints(
        default=lambda: {
            "emergency_minimum": MONEY_ZERO,
            "minimum_cash": MONEY_ZERO,
            "minimum_monthly_surplus": MONEY_ZERO,
        }
    )
    allocations = Allocation(many=True, max_length=30, default=list)
    portfolio = Portfolio(required=False)
    events = Event(many=True, max_length=100, default=list)
    geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    references = Reference(many=True, max_length=len(METRICS), default=list)
    historical_assumptions = HistoricalAssumption(many=True, max_length=3, default=list)

    def validate(self, data):
        strategy = data["strategy"]
        if (strategy == "scheduled") != ("purchase_month" in data):
            raise serializers.ValidationError(
                {"purchase_month": "Supply this field for a scheduled strategy only."}
            )
        events = data["events"]
        purchases = [event for event in events if event["kind"] == "purchase"]
        rentals = [
            event["property_key"]
            for event in events
            if event["kind"] == "rental_purchase"
        ]
        if len(rentals) > 5 or len(rentals) != len(set(rentals)):
            raise serializers.ValidationError(
                {"events": "Use up to five unique rental purchases."}
            )
        if len({event["month"] for event in purchases}) != len(purchases):
            raise serializers.ValidationError(
                {"events": "Schedule up to one explicit primary purchase per month."}
            )
        first_scheduled = 1 if strategy == "buy" else data.get("purchase_month", 0)
        if any(event["month"] == first_scheduled for event in purchases):
            raise serializers.ValidationError(
                {
                    "events": "Use one primary purchase instruction for the scheduled month."
                }
            )
        kinds = [ref["kind"] for ref in data["references"]]
        if len(kinds) != len(set(kinds)):
            raise serializers.ValidationError(
                {"references": "Each reference kind must be unique."}
            )
        assumption_kinds = [item["kind"] for item in data["historical_assumptions"]]
        if len(assumption_kinds) != len(set(assumption_kinds)):
            raise serializers.ValidationError(
                {
                    "historical_assumptions": "Each growth assumption kind must be unique."
                }
            )
        return data


class CommonInput(StrictSerializer):
    schema_version = serializers.ChoiceField(
        choices=(SCHEMA_VERSION,), default=SCHEMA_VERSION
    )
    start_period = serializers.DateField()
    horizon_months = serializers.IntegerField(min_value=1, max_value=MAX_MONTHS)
    baseline = Household()
    growth = Growth(
        default=lambda: dict.fromkeys(
            ("savings", "investment", "inflation", "rent", "home_value"), RATE_ZERO
        )
    )

    def validate_start_period(self, date):
        if date.day != 1 or date.year > 9949:
            raise serializers.ValidationError(
                "Use the first day of a month in year 9949 or earlier."
            )
        return date

    def validate_strategy(self, scenario, data):
        baseline = data["baseline"]
        horizon = data["horizon_months"]
        debt_keys = {debt["key"] for debt in baseline["debts"]}
        rental_keys = {rental["key"] for rental in baseline["owned_rentals"]}
        new_rental_keys = {
            event["property_key"]
            for event in scenario["events"]
            if event["kind"] == "rental_purchase"
        }
        if rental_keys & new_rental_keys or len(rental_keys | new_rental_keys) > 5:
            raise serializers.ValidationError(
                "Use up to five distinct opening and acquired rental properties."
            )
        goal_dates = {goal["key"]: 0 for goal in baseline["goals"]}
        if scenario.get("purchase_month", 1) > horizon:
            raise serializers.ValidationError(
                "Purchase month must fall within the horizon."
            )
        for event in scenario["events"]:
            if event["kind"] == "new_goal":
                key = event["goal"]["key"]
                if key in goal_dates:
                    raise serializers.ValidationError(
                        "Goal keys must remain unique throughout the strategy."
                    )
                goal_dates[key] = event["month"]
        allocations = [(0, rule) for rule in scenario["allocations"]]
        for event in scenario["events"]:
            if event["month"] > horizon:
                raise serializers.ValidationError(
                    "Every event must fall within the horizon."
                )
            if event["kind"] == "extra_debt" and event["debt_key"] not in debt_keys:
                raise serializers.ValidationError(
                    "An extra debt payment must name an existing debt."
                )
            allocations.extend(
                (event["month"], rule) for rule in event.get("allocations", [])
            )
        for month, rule in allocations:
            if (
                rule["bucket"] == "debt"
                and rule["key"] not in debt_keys
                or rule["bucket"] == "goal"
                and goal_dates.get(rule["key"], MAX_MONTHS + 1) > month
            ):
                raise serializers.ValidationError(
                    "An allocation must name an existing debt or goal."
                )


class SimulationInput(CommonInput):
    scenario = ScenarioInput()

    def validate(self, data):
        self.validate_strategy(data["scenario"], data)
        return data


class AffordabilityInput(StrictSerializer):
    baseline = Household()
    home = Home()
    constraints = Constraints()

    def validate(self, data):
        if data["baseline"].get("owned_primary"):
            raise serializers.ValidationError({"baseline": "Use this estimate for a household without an existing primary home."})
        required = {"down_payment", "closing_costs", "apr", "term_months", *HOME_COSTS}
        missing = required.difference(data["home"])
        if missing:
            raise serializers.ValidationError({"home": {key: "Enter an amount, including zero if it applies." for key in sorted(missing)}})
        if "maximum_dti" in data["constraints"] and not any(pay["amount"] for pay in data["baseline"].get("gross_income", ())):
            raise serializers.ValidationError({"baseline": {"gross_income": "Enter gross income to use a debt-to-income limit."}})
        return data


class ComparisonInput(CommonInput):
    scenarios = ScenarioInput(many=True, min_length=2, max_length=10)

    def validate(self, data):
        if len({scenario["key"] for scenario in data["scenarios"]}) != len(
            data["scenarios"]
        ):
            raise serializers.ValidationError(
                {"scenarios": "Scenario keys must be unique."}
            )
        if len(data["scenarios"]) * data["horizon_months"] > 2400:
            raise serializers.ValidationError(
                {"scenarios": "A comparison may return up to 2400 monthly rows."}
            )
        for scenario in data["scenarios"]:
            self.validate_strategy(scenario, data)
        return data


class SavedComparisonInput(ComparisonInput):
    name = serializers.CharField(max_length=150)
    labels = serializers.ListField(child=serializers.CharField(max_length=150), min_length=2, max_length=10)

    def validate(self, data):
        validated = super().validate(data)
        if len(validated["labels"]) != len(validated["scenarios"]):
            raise serializers.ValidationError({"labels": "Supply one label per scenario."})
        return validated


class TimingInput(CommonInput):
    scenario = ScenarioInput()
    purchase_months = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=MAX_MONTHS),
        min_length=1,
        max_length=24,
    )

    def validate(self, data):
        months = data["purchase_months"]
        if len(set(months)) != len(months) or max(months) > data["horizon_months"]:
            raise serializers.ValidationError(
                {"purchase_months": "Use unique months within the horizon."}
            )
        if len(months) * data["horizon_months"] > 7200:
            raise serializers.ValidationError(
                {"purchase_months": "Up to 7200 monthly calculations are supported."}
            )
        if any(event["kind"] == "purchase" for event in data["scenario"]["events"]):
            raise serializers.ValidationError(
                {"scenario": "Purchase dates come from purchase_months."}
            )
        self.validate_strategy(data["scenario"], data)
        return data


class SavedInput(StrictSerializer):
    name = serializers.CharField(max_length=150)
    configuration = SimulationInput()


class SavedPatch(StrictSerializer):
    name = serializers.CharField(max_length=150, required=False)
    configuration = SimulationInput(required=False)

    def validate(self, data):
        if not data:
            raise serializers.ValidationError(
                "Supply a name or a complete configuration."
            )
        return data


class DuplicateInput(StrictSerializer):
    name = serializers.CharField(max_length=150, required=False)


class StressCase(StrictSerializer):
    key = identifier()
    growth = serializers.DictField(child=rate(), required=False)
    home = Home(required=False)
    purchase_month = serializers.IntegerField(
        min_value=1, max_value=MAX_MONTHS, required=False
    )
    events = Event(many=True, max_length=40, required=False)


class SensitivityInput(StrictSerializer):
    configuration = SimulationInput()
    cases = StressCase(many=True, min_length=1, max_length=10)

    def validate(self, data):
        configuration, cases = data["configuration"], data["cases"]
        if len({case["key"] for case in cases}) != len(cases):
            raise serializers.ValidationError({"cases": "Use unique case keys."})
        if (len(cases) + 1) * configuration["horizon_months"] > 3600:
            raise serializers.ValidationError(
                {"cases": "Up to 3600 monthly calculations are supported."}
            )
        from .services import frozen

        variants = []
        for case in cases:
            growth = case.get("growth", {})
            invalid = set(growth) - set(configuration["growth"])
            if invalid:
                raise serializers.ValidationError(
                    {"cases": {case["key"]: "Unknown growth assumption."}}
                )
            scenario = configuration["scenario"]
            updated = {
                **scenario,
                "key": case["key"],
                "home": {**scenario.get("home", {}), **case.get("home", {})},
                "events": [*scenario["events"], *case.get("events", [])],
                "historical_assumptions": [
                    (
                        {**selection, "override": growth[selection["kind"]]}
                        if selection["kind"] in growth
                        else selection
                    )
                    for selection in scenario["historical_assumptions"]
                ],
            }
            if "purchase_month" in case:
                updated.update(
                    strategy="scheduled", purchase_month=case["purchase_month"]
                )
            validator = SimulationInput(
                data=frozen(
                    {
                        **configuration,
                        "scenario": updated,
                        "growth": {**configuration["growth"], **growth},
                    }
                )
            )
            if not validator.is_valid():
                raise serializers.ValidationError(
                    {"cases": {case["key"]: validator.errors}}
                )
            variants.append((case, validator.validated_data))
        data["variants"] = variants
        return data


class MarketDiscovery(StrictSerializer):
    kind = serializers.ChoiceField(choices=tuple(METRICS))
    geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    as_of = serializers.DateField(required=False)
    after = serializers.IntegerField(min_value=0, max_value=2**63 - 1, default=0)
    area = serializers.CharField(max_length=100, required=False)


class MarketLatest(Reference):
    geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    as_of = serializers.DateField(required=False)


class MarketWindow(Reference):
    geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    as_of = serializers.DateField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()

    def validate(self, data):
        start, end = data["start_date"], data["end_date"]
        if end < start or end > data["as_of"] or (end - start).days > 30 * 366:
            raise serializers.ValidationError(
                "Use dates in order, ending by as_of, within 30 years."
            )
        return data


class MarketIndicatorWindow(MarketWindow):
    benchmark_kind = serializers.ChoiceField(choices=tuple(METRICS), required=False)
    benchmark_series_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    benchmark_geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )

    def validate(self, data):
        super().validate(data)
        if ("benchmark_kind" in data) != ("benchmark_series_id" in data):
            raise serializers.ValidationError(
                "Supply both benchmark kind and series ID."
            )
        if "benchmark_geography_id" in data and "benchmark_kind" not in data:
            raise serializers.ValidationError(
                "Supply a benchmark series with its geography."
            )
        return data
