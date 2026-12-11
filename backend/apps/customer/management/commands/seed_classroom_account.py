"""Create the fictional Lehi classroom workspace in a local database."""

from datetime import timedelta
from secrets import token_urlsafe
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.customer.accounts import RegistrationForm
from apps.customer.classroom import USERNAME
from apps.customer.models import AccountBalance, Expense, FinancialAccount, Goal, IncomeStream, Profile
from apps.simulation.serializers import SavedComparisonInput
from apps.simulation.services import save_comparison

LEGACY_USERNAME = "lehi-classroom"
SAVINGS = "24000"
TAKE_HOME_PAY = "6250"
RENT = "1750"
ESSENTIALS = "1350"
DISCRETIONARY = "750"
HORIZON = 60
LATER_DOWN_PAYMENT = "43500"
COMPARISON = "Lehi townhome: keep renting or buy"


def create_workspace(user, today):
    Profile.objects.create(
        owner_user=user, preferred_name=USERNAME, preferred_location="Lehi, UT",
        primary_goal_code="home_downpayment", onboarding_state="complete",
        onboarding_answers={
            "workspace_step": 6, "workspace_default_horizon_months": HORIZON,
            "classroom_age": 28, "classroom_demo": True,
        },
    )
    monthly = {"owner_user": user, "currency": "USD", "cadence": "monthly", "start_on": today}
    IncomeStream.objects.create(**monthly, label="Take-home pay", amount=TAKE_HOME_PAY, day_of_month=1)
    Expense.objects.create(
        **monthly, label="Lehi apartment rent", category_code="housing_rent", amount=RENT, day_of_month=1,
    )
    Expense.objects.create(**monthly, label="Essential living costs", category_code="other", amount=ESSENTIALS)
    Expense.objects.create(
        **monthly, label="Discretionary spending", category_code="other", amount=DISCRETIONARY, essential=False,
    )
    account = FinancialAccount.objects.create(
        owner_user=user, name="Home savings", account_kind="savings", currency="USD",
    )
    AccountBalance.objects.create(
        owner_user=user, account=account, amount=SAVINGS, balance_on=today, valuation_basis="user_entered",
    )
    Goal.objects.create(
        owner_user=user, name="Lehi townhome down payment", goal_kind="home_downpayment",
        target_amount=LATER_DOWN_PAYMENT, current_amount=SAVINGS, currency="USD", priority=32767,
    )


def comparison_input(start_period):
    home = {
        "price": "435000", "apr": "0.063", "term_months": 360, "closing_costs": "8000",
        "monthly_property_tax": "220", "monthly_insurance": "120", "monthly_pmi": "180",
        "monthly_hoa": "160", "monthly_maintenance": "250", "selling_cost_rate": "0.06",
    }
    save_surplus = [{"bucket": "down_payment", "fraction": "1"}]
    return {
        "name": COMPARISON,
        "start_period": start_period.isoformat(),
        "horizon_months": HORIZON,
        "baseline": {
            "cash": SAVINGS, "income": [{"amount": TAKE_HOME_PAY, "frequency": "monthly"}],
            "rent": RENT, "essential_expenses": ESSENTIALS, "discretionary_expenses": DISCRETIONARY,
        },
        "growth": {"savings": "0.03", "inflation": "0.025", "rent": "0.03", "home_value": "0.025"},
        "labels": ["Keep renting and save", "Buy now", "Rent 18 months, then buy"],
        "scenarios": [
            {"key": "rent-and-save", "strategy": "rent", "allocations": save_surplus},
            {"key": "buy-now", "strategy": "buy", "home": {**home, "down_payment": "15225"}},
            {
                "key": "buy-after-renting", "strategy": "scheduled", "purchase_month": 19,
                "home": {**home, "down_payment": LATER_DOWN_PAYMENT}, "allocations": save_surplus,
            },
        ],
    }


class Command(BaseCommand):
    help = "Create a local classroom account with a precomputed Lehi housing comparison."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The classroom account is available in local debug mode only.")
        if get_user_model().objects.filter(username=USERNAME).exists():
            raise CommandError(f"{USERNAME} already exists. Use the classroom button on the sign-in page.")
        if self.rename_previous_account():
            self.stdout.write(f"Renamed the existing classroom account to {USERNAME}.")
            return

        today = timezone.localdate(timezone=ZoneInfo("America/Denver"))
        start_period = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        comparison = SavedComparisonInput(data=comparison_input(start_period))
        comparison.is_valid(raise_exception=True)
        generated_password = token_urlsafe(24)
        registration = RegistrationForm({
            "username": USERNAME, "email": f"{USERNAME}@example.test", "preferred_name": USERNAME,
            "password1": generated_password, "password2": generated_password,
        })
        if not registration.is_valid():
            raise CommandError("Could not register the classroom account. Check its username and password policy.")

        with transaction.atomic():
            user = registration.save()
            create_workspace(user, today)
            save_comparison(user, comparison.validated_data)

        self.stdout.write(f"Username: {USERNAME}")
        self.stdout.write(f"Open Saved scenarios and select {COMPARISON}.")

    @transaction.atomic
    def rename_previous_account(self):
        profile = Profile.objects.select_related("owner_user").select_for_update().filter(
            owner_user__username=LEGACY_USERNAME, owner_user__email=f"{LEGACY_USERNAME}@example.test",
            owner_user__is_active=True, owner_user__is_staff=False, owner_user__is_superuser=False,
            onboarding_answers__classroom_age=28,
        ).first()
        if profile is None:
            return False
        user = profile.owner_user
        user.username = USERNAME
        user.email = f"{USERNAME}@example.test"
        user.save(update_fields=["username", "email"])
        profile.preferred_name = USERNAME
        profile.onboarding_answers = {**profile.onboarding_answers, "classroom_demo": True}
        profile.updated_at = timezone.now()
        profile.save(update_fields=["preferred_name", "onboarding_answers", "updated_at"])
        return True
