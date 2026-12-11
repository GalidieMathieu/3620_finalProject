"""Customer profile, onboarding and point-in-time household summaries."""

from datetime import timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Case, Q, Subquery, Sum, Value, When
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import models
from .resources import AllowedModelSerializer, GoalSerializer, LIABILITY_KINDS, PrivateAPI, latest_balance_rows

GOAL_CODES = tuple(value for value, _label in models.Goal._meta.get_field("goal_kind").choices)
RECURRING = {"weekly": 52, "biweekly": 26, "semimonthly": 24, "monthly": 12, "quarterly": 4, "annual": 1}
LIQUID = ("cash", "savings")
INVESTED = ("brokerage", "retirement", "cd")


class ProfileSerializer(AllowedModelSerializer):
    primary_goal_code = serializers.ChoiceField(choices=GOAL_CODES, allow_null=True, required=False)
    email = serializers.EmailField(source="owner_user.email", read_only=True)
    username = serializers.CharField(source="owner_user.username", read_only=True)
    onboarding_step = serializers.SerializerMethodField()
    default_horizon_months = serializers.IntegerField(
        source="onboarding_answers.workspace_default_horizon_months", min_value=1, max_value=600, default=60,
    )

    class Meta:
        model = models.Profile
        fields = ("preferred_name", "base_currency", "timezone", "primary_goal_code", "preferred_location",
                  "onboarding_state", "onboarding_step", "default_horizon_months", "email", "username")
        read_only_fields = ("onboarding_state", "base_currency")

    def get_onboarding_step(self, profile):
        step = profile.onboarding_answers.get("workspace_step", 0)
        return step if type(step) is int and 0 <= step <= 6 else 0

    def update(self, instance, validated_data):
        if "onboarding_answers" in validated_data:
            validated_data["onboarding_answers"] = {
                **instance.onboarding_answers, **validated_data["onboarding_answers"],
            }
        return super().update(instance, validated_data)


class ProfileView(PrivateAPI, APIView):
    def get(self, request):
        profile = models.Profile.objects.filter(pk=request.user.pk).first()
        return Response(ProfileSerializer(profile or models.Profile(owner_user=request.user)).data)

    def patch(self, request):
        with transaction.atomic():
            profile, _ = models.Profile.objects.select_for_update().get_or_create(owner_user=request.user)
            serializer = ProfileSerializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save(updated_at=timezone.now())
        return Response(serializer.data)


class OnboardingStep(serializers.Serializer):
    step = serializers.IntegerField(min_value=0, max_value=6)
    complete = serializers.BooleanField(default=False)

    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - {"step", "complete"}:
            raise serializers.ValidationError("Request contains unsupported fields.")
        return super().to_internal_value(data)


class OnboardingView(PrivateAPI, APIView):
    def put(self, request):
        serializer = OnboardingStep(data=request.data)
        serializer.is_valid(raise_exception=True)
        step = serializer.validated_data["step"]
        complete = serializer.validated_data["complete"]
        if complete and step != 6:
            raise serializers.ValidationError("Review the last step before completing onboarding.")
        with transaction.atomic():
            profile, _ = models.Profile.objects.select_for_update().get_or_create(owner_user=request.user)
            if profile.onboarding_state != "complete":
                profile.onboarding_answers = {**profile.onboarding_answers, "workspace_step": step}
                profile.onboarding_state = "complete" if complete else "in_progress"
                profile.updated_at = timezone.now()
                profile.save(update_fields=["onboarding_answers", "onboarding_state", "updated_at"])
        return Response(ProfileSerializer(profile).data)


def active_at(queryset, day):
    return queryset.filter(start_on__lte=day).filter(Q(end_on__isnull=True) | Q(end_on__gte=day))


def month_equivalent(rows):
    annual = sum((amount * RECURRING[cadence] for amount, cadence in rows), Decimal(0))
    return annual / 12


def money(value):
    return format(value.quantize(Decimal("0.00000001")), "f") if value is not None else None


def household(user):
    profile = models.Profile.objects.filter(pk=user.pk).first()
    day = timezone.localdate(timezone=ZoneInfo(profile.timezone if profile else "America/Denver"))
    income = active_at(models.IncomeStream.objects.filter(
        owner_user=user, currency="USD", is_active=True, cadence__in=RECURRING, income_basis="net",
    ), day)
    expenses = active_at(models.Expense.objects.filter(
        owner_user=user, currency="USD", cadence__in=RECURRING,
    ), day)
    latest_balance = latest_balance_rows(user).filter(balance_on__lte=day).values("amount")[:1]
    accounts = models.FinancialAccount.objects.filter(owner_user=user, currency="USD").filter(
        Q(opened_on__isnull=True) | Q(opened_on__lte=day),
        Q(closed_on__isnull=True) | Q(closed_on__gt=day),
    ).annotate(current_balance=Subquery(latest_balance))
    balances = {kind: Decimal(0) for kind, _label in models.FinancialAccount._meta.get_field("account_kind").choices}
    missing_balances = 0
    for kind, amount in accounts.values_list("account_kind", "current_balance").iterator(chunk_size=250):
        if amount is None or (kind in LIABILITY_KINDS and amount < 0):
            missing_balances += 1
        else:
            balances[kind] += amount
    return day, income, expenses, accounts, balances, missing_balances


class DashboardView(PrivateAPI, APIView):
    def get(self, request):
        day, income, expenses, accounts, balances, missing = household(request.user)
        earnings = list(income.values("cadence").order_by().annotate(total=Sum("amount")).values_list("total", "cadence"))
        spending = list(expenses.values("cadence", "essential").order_by().annotate(total=Sum("amount"))
                        .values_list("total", "cadence", "essential"))
        take_home = month_equivalent(earnings) if earnings else None
        costs = month_equivalent((amount, cadence) for amount, cadence, _ in spending) if spending else None
        essentials = month_equivalent((amount, cadence) for amount, cadence, essential in spending if essential)
        liquid = sum(balances[kind] for kind in LIQUID)
        investments = sum(balances[kind] for kind in INVESTED)
        assets = sum(value for kind, value in balances.items() if kind not in LIABILITY_KINDS)
        liabilities = sum(balances[kind] for kind in LIABILITY_KINDS)
        has_balances = accounts.filter(current_balance__isnull=False).exclude(
            account_kind__in=LIABILITY_KINDS, current_balance__lt=0,
        ).exists()
        goals = models.Goal.objects.filter(owner_user=request.user, state="active").order_by("-priority", "pk")[:5]
        return Response({
            "as_of": day, "currency": "USD", "unvalued_accounts": missing,
            "monthly_income": money(take_home), "monthly_expenses": money(costs),
            "monthly_cash_flow": money(take_home - costs if take_home is not None and costs is not None else None),
            "assets": money(assets if has_balances else None), "liabilities": money(liabilities if has_balances else None),
            "net_worth": money(assets - liabilities if has_balances else None),
            "liquid_savings": money(liquid if has_balances else None),
            "investments": money(investments if has_balances else None),
            "emergency_months": money(liquid / essentials if has_balances and essentials > 0 else None),
            "goals": GoalSerializer(goals, many=True).data,
        })


def cents(value):
    return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN), "f")


class SimulationBaselineView(PrivateAPI, APIView):
    def get(self, request):
        owner = request.user
        day, income, expenses, accounts, balances, missing = household(owner)
        notes = [
            "Recurring amounts reflect today's active schedules. Enter future changes and one-time costs separately.",
            "Recorded goal progress is shown in Goals. Allocate starting dollars to goal buckets only once.",
        ]
        earnings = list(income.order_by("pk").values_list("amount", "cadence")[:21])
        gross_earnings = list(active_at(models.IncomeStream.objects.filter(
            owner_user=owner, currency="USD", is_active=True, income_basis="gross", cadence__in=RECURRING,
        ), day).order_by("pk").values_list("amount", "cadence")[:21])

        def stream_rows(rows):
            if len(rows) > 20:
                notes.append("More than 20 income streams are recorded. Enter a consolidated income manually.")
                return [{"amount": "", "frequency": "monthly"}]
            return [{"amount": cents(amount), "frequency": cadence} for amount, cadence in rows]

        if missing:
            notes.append("Some accounts have no balance. Confirm the opening amounts.")
        if accounts.filter(account_kind__in=("property", "mortgage", "other")).exists():
            notes.append("Existing property, mortgages and unclassified assets need separate modeling. They were not imported.")
        if accounts.filter(current_balance__lt=0).exists():
            notes.append("Negative balances need manual classification before projecting.")
        debt_accounts = list(accounts.filter(account_kind__in=("credit", "loan"), current_balance__gt=0)
                             .order_by("pk").values_list("pk", "current_balance")[:31])
        terms = models.LiabilityTerms.objects.filter(
            owner_user=owner, account_id__in=[pk for pk, _ in debt_accounts], terms_as_of__lte=day,
            interest_convention="nominal_monthly", is_variable_rate=False, apr_percent__lte=100,
        ).in_bulk()
        debts = [
            {"key": f"debt-{pk}", "balance": cents(amount), "apr": format(term.apr_percent / 100, ".8f"),
             "monthly_payment": cents(term.required_payment)}
            for pk, amount in debt_accounts[:30] if (term := terms.get(pk)) is not None
        ]
        if len(debts) != len(debt_accounts):
            notes.append("Some debts need supported terms or manual entries. Review your debts and recurring payments.")
        spending = list(expenses.annotate(group=Case(
            When(category_code__in=("housing_rent", "housing_mortgage", "debt_payment"), then="category_code"),
            default=Value("other"), output_field=models.Expense._meta.get_field("category_code"),
        )).values("cadence", "essential", "group").order_by().annotate(total=Sum("amount"))
                        .values_list("total", "cadence", "essential", "group"))
        rent_rows = [(a, cadence) for a, cadence, _, category in spending if category == "housing_rent"]
        if debts and any(category == "debt_payment" for _, _, _, category in spending):
            debts = []
            notes.append("Debt-payment expenses were kept. To model loan balances and interest, move each payment to its corresponding debt and remove it from expenses.")

        def expense_total(essential):
            rows = [(a, cadence) for a, cadence, required, category in spending
                    if required == essential and category != "housing_rent"]
            return cents(month_equivalent(rows)) if spending else ""

        if debts:
            notes.append("Imported debts use fixed monthly payment and interest terms. Review any maturity or balloon payment separately.")
        if any(category == "housing_mortgage" for _, _, _, category in spending):
            notes.append("Current mortgage payments are included as expenses. Review your housing expenses before modeling a new purchase.")
        if not rent_rows:
            notes.append("No current rent was recorded. Enter monthly rent or zero if it does not apply.")
        goals = models.Goal.objects.filter(owner_user=owner, state="active", currency="USD").order_by("-priority", "pk")[:20]
        liquid = accounts.filter(account_kind__in=LIQUID)
        cash_known = liquid.exists() and not liquid.filter(
            Q(current_balance__isnull=True) | Q(current_balance__lt=0),
        ).exists()
        next_month = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
        return Response({"as_of": day, "start_period": next_month, "notes": notes, "baseline": {
            "income": stream_rows(earnings) or [{"amount": "", "frequency": "monthly"}],
            "gross_income": stream_rows(gross_earnings) if gross_earnings else [],
            "cash": cents(sum(balances[kind] for kind in LIQUID)) if cash_known else "",
            "rent": cents(month_equivalent(rent_rows)) if rent_rows else "",
            "essential_expenses": expense_total(True), "discretionary_expenses": expense_total(False),
            "emergency": "0", "down_payment": "0", "investments": cents(balances["brokerage"]),
            "restricted_investments": cents(balances["retirement"] + balances["cd"]),
            "debts": debts,
            "goals": [{"key": f"goal-{goal.pk}", "target": cents(goal.target_amount), "balance": "0"} for goal in goals],
        }})
