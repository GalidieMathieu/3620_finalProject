"""Strict version-one API inputs; the calculation engine consumes validated data."""

from collections.abc import Mapping
from decimal import Decimal

from rest_framework import serializers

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
    debts = Debt(many=True, max_length=30, default=list)
    goals = Goal(many=True, max_length=20, default=list)

    def validate(self, data):
        for group in ("debts", "goals"):
            keys = [item["key"] for item in data[group]]
            if len(keys) != len(set(keys)):
                raise serializers.ValidationError({group: "Keys must be unique."})
        return data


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

    def validate(self, data):
        if "price" in data and not data["price"]:
            raise serializers.ValidationError(
                {"price": "A positive home price is required."}
            )
        return data


class Constraints(StrictSerializer):
    emergency_minimum = money_field(default=MONEY_ZERO)
    minimum_cash = money_field(default=MONEY_ZERO)
    minimum_monthly_surplus = money_field(default=MONEY_ZERO)
    maximum_dti = rate("0", required=False)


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
        )
    )
    amount = money_field(required=False)
    allocations = Allocation(many=True, required=False, max_length=30)
    source = serializers.ChoiceField(
        choices=("cash", "investment", "down_payment"), required=False
    )
    destination = serializers.ChoiceField(
        choices=("cash", "investment", "down_payment"), required=False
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
        }[data["kind"]]
        if set(data) - {"kind", "month"} != needed:
            raise serializers.ValidationError(
                "The fields must match the selected event kind."
            )
        if data["kind"] == "transfer" and data["source"] == data["destination"]:
            raise serializers.ValidationError("The two transfer buckets must differ.")
        return data


class Reference(StrictSerializer):
    kind = serializers.ChoiceField(
        choices=("home_value", "rent", "mortgage", "inflation", "regional_income")
    )
    series_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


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
    events = Event(many=True, max_length=100, default=list)
    geography_id = serializers.IntegerField(
        min_value=1, max_value=2**63 - 1, required=False
    )
    references = Reference(many=True, max_length=5, default=list)

    def validate(self, data):
        strategy = data["strategy"]
        if (strategy == "scheduled") != ("purchase_month" in data):
            raise serializers.ValidationError(
                {"purchase_month": "Supply this field for a scheduled strategy only."}
            )
        events = data["events"]
        if sum(event["kind"] == "purchase" for event in events) > 1:
            raise serializers.ValidationError(
                {"events": "One explicit purchase event is supported."}
            )
        if strategy in {"buy", "scheduled", "when_ready"} and any(
            event["kind"] == "purchase" for event in events
        ):
            raise serializers.ValidationError(
                {
                    "events": "Use the strategy's purchase schedule or an explicit purchase event."
                }
            )
        kinds = [ref["kind"] for ref in data["references"]]
        if len(kinds) != len(set(kinds)):
            raise serializers.ValidationError(
                {"references": "Each reference kind must be unique."}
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
        goal_keys = {goal["key"] for goal in baseline["goals"]}
        if scenario.get("purchase_month", 1) > horizon:
            raise serializers.ValidationError(
                "Purchase month must fall within the horizon."
            )
        allocations = list(scenario["allocations"])
        for event in scenario["events"]:
            if event["month"] > horizon:
                raise serializers.ValidationError(
                    "Every event must fall within the horizon."
                )
            if event["kind"] == "extra_debt" and event["debt_key"] not in debt_keys:
                raise serializers.ValidationError(
                    "An extra debt payment must name an existing debt."
                )
            allocations.extend(event.get("allocations", []))
        for rule in allocations:
            if (
                rule["bucket"] == "debt"
                and rule["key"] not in debt_keys
                or rule["bucket"] == "goal"
                and rule["key"] not in goal_keys
            ):
                raise serializers.ValidationError(
                    "An allocation must name an existing debt or goal."
                )


class SimulationInput(CommonInput):
    scenario = ScenarioInput()

    def validate(self, data):
        self.validate_strategy(data["scenario"], data)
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
