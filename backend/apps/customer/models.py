"""Validated foundation models; generated from the v1 catalog plus v1.1 amendment."""
from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from functools import partial
from django.contrib.postgres.indexes import GistIndex
from django.db.models.functions import Now
from django.utils import timezone as django_timezone
from apps.foundation_fields import (FoundationModel, FixedCharField, NativeGeometryField, AnalysisGeometryField, finite_decimal, bounded_json_object)


class Profile(FoundationModel):
    'One private onboarding/baseline preference record per existing auth user.'
    owner_user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id', db_index=False, primary_key=True)
    preferred_name = models.CharField(max_length=150, null=True, blank=True)
    preferred_location = models.CharField(max_length=150, blank=True, default='', db_default='')
    base_currency = FixedCharField(max_length=3, db_default='USD', default='USD')
    timezone = models.CharField(max_length=100, db_default='America/Denver', default='America/Denver')
    primary_goal_code = models.CharField(max_length=60, null=True, blank=True)
    location_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='location_geography_id', null=True, blank=True)
    onboarding_state = models.CharField(max_length=20, db_default='not_started', default='not_started', choices=(('not_started', 'not_started'), ('in_progress', 'in_progress'), ('complete', 'complete')))
    onboarding_schema_version = models.IntegerField(db_default=1, default=1)
    onboarding_answers = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    updated_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'customer_profile'
        constraints = [
            models.CheckConstraint(condition=Q(onboarding_state__in=('not_started', 'in_progress', 'complete')), name='ns_cfd0f43726354cfef8b'),
            models.CheckConstraint(condition=Q(base_currency__isnull=True) | Q(base_currency__regex=r'^[A-Z]{3}$'), name='ns_bf443cfe2217ee090cd'),
        ]
        indexes = [
        ]


class EvidenceDocument(FoundationModel):
    'Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id', db_index=False)
    private_storage_key = models.CharField(max_length=1024)
    sha256 = FixedCharField(max_length=64)
    content_type = models.CharField(max_length=160)
    size_bytes = models.BigIntegerField()
    document_kind = models.CharField(max_length=50)
    received_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    evidence_date = models.DateField(null=True, blank=True)
    retention_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'customer_evidence_document'
        constraints = [
            models.UniqueConstraint(fields=['owner_user', 'private_storage_key'], name='ns_3384d01b878ab0db149'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_8c5cf5af8a45b250fae'),
            models.CheckConstraint(condition=Q(sha256__regex=r'^[a-f0-9]{64}$'), name='ns_2ec1f22fc23360fb31d'),
            models.CheckConstraint(condition=Q(size_bytes__isnull=True) | Q(size_bytes__gte=0), name='ns_b48dd9a79fb2c9f93b6'),
        ]
        indexes = [
        ]


class FinancialAccount(FoundationModel):
    'Normalized cash/savings/investment/retirement/property/debt account identity.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id', db_index=False)
    name = models.CharField(max_length=150)
    account_kind = models.CharField(max_length=30, choices=(('cash', 'cash'), ('savings', 'savings'), ('cd', 'cd'), ('brokerage', 'brokerage'), ('retirement', 'retirement'), ('loan', 'loan'), ('credit', 'credit'), ('mortgage', 'mortgage'), ('property', 'property'), ('other', 'other')))
    currency = FixedCharField(max_length=3)
    institution_label = models.CharField(max_length=150, null=True, blank=True)
    opened_on = models.DateField(null=True, blank=True)
    closed_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'customer_financial_account'
        constraints = [
            models.UniqueConstraint(fields=['owner_user', 'name'], name='ns_427d12380e87fc1b8f8'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_1c16c56cad9599c0c35'),
            models.CheckConstraint(condition=Q(account_kind__in=('cash', 'savings', 'cd', 'brokerage', 'retirement', 'loan', 'credit', 'mortgage', 'property', 'other')), name='ns_c5fdce61b1e85d85390'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_72e89a7b4a62510601a'),
            models.CheckConstraint(condition=Q(closed_on__isnull=True) | Q(opened_on__isnull=True) | Q(closed_on__gte=F('opened_on')), name='ns_047c4b73083f70bb762'),
        ]
        indexes = [
        ]


class AccountBalance(FoundationModel):
    'Dated owner-entered account balance snapshots; no fabricated price marks.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    account = models.ForeignKey('customer.FinancialAccount', on_delete=models.CASCADE, related_name='+', db_column='account_id', db_index=False)
    balance_on = models.DateField()
    amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    valuation_basis = models.CharField(max_length=30, choices=(('statement', 'statement'), ('user_entered', 'user_entered'), ('documented_estimate', 'documented_estimate')))
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)

    class Meta:
        db_table = 'customer_account_balance'
        constraints = [
            models.UniqueConstraint(fields=['account', 'balance_on', 'valuation_basis'], name='ns_6bcf667f33125d52432'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_c5f3c7767ea0692d347'),
            models.CheckConstraint(condition=Q(valuation_basis__in=('statement', 'user_entered', 'documented_estimate')), name='ns_a2d351b0595e149b774'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | (Q(amount__gte=Decimal('-9999999999999999.99999999')) & Q(amount__lte=Decimal('9999999999999999.99999999'))), name='ns_fd28b4e460bee3193ca'),
        ]
        indexes = [
        ]


class IncomeStream(FoundationModel):
    'Recurring or one-off income schedules independent of scenario assumptions.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    label = models.CharField(max_length=150)
    amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    currency = FixedCharField(max_length=3)
    income_basis = models.CharField(max_length=12, db_default='net', default='net', choices=(('net', 'net'), ('gross', 'gross')))
    cadence = models.CharField(max_length=20, choices=(('weekly', 'weekly'), ('biweekly', 'biweekly'), ('semimonthly', 'semimonthly'), ('monthly', 'monthly'), ('quarterly', 'quarterly'), ('annual', 'annual'), ('one_off', 'one_off')))
    start_on = models.DateField()
    end_on = models.DateField(null=True, blank=True)
    day_of_month = models.SmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(31)])
    is_active = models.BooleanField(db_default=True, default=True)

    class Meta:
        db_table = 'customer_income_stream'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_e8d5e3f77ae9d499c4a'),
            models.CheckConstraint(condition=Q(income_basis__in=('net', 'gross')), name='ns_501a3ffdfa5d66188bf'),
            models.CheckConstraint(condition=Q(cadence__in=('weekly', 'biweekly', 'semimonthly', 'monthly', 'quarterly', 'annual', 'one_off')), name='ns_99ad37285809c997996'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | (Q(amount__gte=Decimal('-9999999999999999.99999999')) & Q(amount__lte=Decimal('9999999999999999.99999999'))), name='ns_a2824749934a26fa720'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | Q(amount__gte=0), name='ns_929dbd906828396f8e1'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_81a75265eaeeeb1ab88'),
            models.CheckConstraint(condition=Q(end_on__isnull=True) | Q(start_on__isnull=True) | Q(end_on__gte=F('start_on')), name='ns_3784ed4a2a2bb6209d1'),
            models.CheckConstraint(condition=Q(day_of_month__isnull=True) | Q(cadence='monthly', day_of_month__range=(1, 31)), name='customer_income_monthly_day'),
        ]
        indexes = [
        ]


class Expense(FoundationModel):
    'Recurring living expenses, existing residence rent and dated upcoming expenses.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    label = models.CharField(max_length=150)
    category_code = models.CharField(max_length=60)
    amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    currency = FixedCharField(max_length=3)
    cadence = models.CharField(max_length=20, choices=(('weekly', 'weekly'), ('biweekly', 'biweekly'), ('semimonthly', 'semimonthly'), ('monthly', 'monthly'), ('quarterly', 'quarterly'), ('annual', 'annual'), ('one_off', 'one_off')))
    start_on = models.DateField()
    end_on = models.DateField(null=True, blank=True)
    day_of_month = models.SmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(31)])
    essential = models.BooleanField(db_default=True, default=True)

    class Meta:
        db_table = 'customer_expense'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_a9b4ff97310e89ae5ed'),
            models.CheckConstraint(condition=Q(cadence__in=('weekly', 'biweekly', 'semimonthly', 'monthly', 'quarterly', 'annual', 'one_off')), name='ns_d057c6533cffe17abbb'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | (Q(amount__gte=Decimal('-9999999999999999.99999999')) & Q(amount__lte=Decimal('9999999999999999.99999999'))), name='ns_29e5f59710b45f1e200'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | Q(amount__gte=0), name='ns_b1d5d470c6dc69d2647'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_9c9f2f168b77c2897c0'),
            models.CheckConstraint(condition=Q(end_on__isnull=True) | Q(start_on__isnull=True) | Q(end_on__gte=F('start_on')), name='ns_39cb382acdeac98c896'),
            models.CheckConstraint(condition=Q(day_of_month__isnull=True) | Q(cadence='monthly', day_of_month__range=(1, 31)), name='customer_expense_monthly_day'),
        ]
        indexes = [
        ]


class LiabilityTerms(FoundationModel):
    'One currently recorded loan/debt term set per liability account; historical runs freeze copies.'
    account = models.OneToOneField('customer.FinancialAccount', on_delete=models.CASCADE, related_name='+', db_column='account_id', db_index=False, primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    apr_percent = models.DecimalField(max_digits=16, decimal_places=8, validators=[finite_decimal])
    interest_convention = models.CharField(max_length=40)
    required_payment = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    remaining_term_months = models.IntegerField(null=True, blank=True)
    is_variable_rate = models.BooleanField(db_default=False, default=False)
    terms_as_of = models.DateField()
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)

    class Meta:
        db_table = 'customer_liability_terms'
        constraints = [
            models.CheckConstraint(condition=Q(apr_percent__isnull=True) | (Q(apr_percent__gte=Decimal('-99999999.99999999')) & Q(apr_percent__lte=Decimal('99999999.99999999'))), name='ns_a8ce49741888e2978c8'),
            models.CheckConstraint(condition=Q(apr_percent__isnull=True) | Q(apr_percent__gte=0), name='ns_636ceeb1ab105d94679'),
            models.CheckConstraint(condition=Q(required_payment__isnull=True) | (Q(required_payment__gte=Decimal('-9999999999999999.99999999')) & Q(required_payment__lte=Decimal('9999999999999999.99999999'))), name='ns_3e7bb4f337c36f24fb1'),
            models.CheckConstraint(condition=Q(required_payment__isnull=True) | Q(required_payment__gte=0), name='ns_e7e655a83f2c52f1e66'),
            models.CheckConstraint(condition=Q(remaining_term_months__isnull=True) | Q(remaining_term_months__gt=0), name='ns_45c26a593f9c8f213a6'),
        ]
        indexes = [
        ]


class Goal(FoundationModel):
    'Goal targets and reserve/down-payment/retirement/savings priorities.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    name = models.CharField(max_length=150)
    goal_kind = models.CharField(max_length=30, choices=(('emergency', 'emergency'), ('home_downpayment', 'home_downpayment'), ('retirement', 'retirement'), ('saving', 'saving'), ('debt', 'debt'), ('comparison', 'comparison'), ('other_documented', 'other_documented')))
    target_amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    current_amount = models.DecimalField(
        max_digits=24, decimal_places=8, null=True, blank=True, validators=[finite_decimal],
    )
    currency = FixedCharField(max_length=3)
    target_on = models.DateField(null=True, blank=True)
    target_reserve_months = models.DecimalField(max_digits=10, decimal_places=4, validators=[finite_decimal], null=True, blank=True)
    priority = models.SmallIntegerField(db_default=0, default=0)
    state = models.CharField(max_length=20, db_default='active', default='active', choices=(('active', 'active'), ('paused', 'paused'), ('completed', 'completed'), ('archived', 'archived')))
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'customer_goal'
        constraints = [
            models.CheckConstraint(condition=Q(current_amount__gte=0), name='customer_goal_current_amount_nonnegative'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_cf875fe0a828f2f7811'),
            models.CheckConstraint(condition=Q(state__in=('active', 'paused', 'completed', 'archived')), name='ns_e1bc59a27f15cc12edf'),
            models.CheckConstraint(condition=Q(goal_kind__in=('emergency', 'home_downpayment', 'retirement', 'saving', 'debt', 'comparison', 'other_documented')), name='ns_db3b2b846aab4d94a6f'),
            models.CheckConstraint(condition=Q(target_amount__isnull=True) | (Q(target_amount__gte=Decimal('-9999999999999999.99999999')) & Q(target_amount__lte=Decimal('9999999999999999.99999999'))), name='ns_5899df5df9fb011428a'),
            models.CheckConstraint(condition=Q(target_amount__isnull=True) | Q(target_amount__gte=0), name='ns_ae8f587cb04d4a0953b'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_a8b9c49d9432ba071e8'),
            models.CheckConstraint(condition=Q(target_reserve_months__isnull=True) | (Q(target_reserve_months__gte=Decimal('-999999.9999')) & Q(target_reserve_months__lte=Decimal('999999.9999'))), name='ns_180c743315ab68d097a'),
            models.CheckConstraint(condition=Q(target_reserve_months__isnull=True) | Q(target_reserve_months__gt=0), name='ns_011cfbf94253f285142'),
            models.CheckConstraint(condition=Q(priority__isnull=True) | Q(priority__gte=0), name='ns_576caed6224ce4e50e0'),
        ]
        indexes = [
        ]


class Budget(FoundationModel):
    'Saved dated budget plan; not a bank ledger.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id', db_index=False)
    name = models.CharField(max_length=150)
    period_start = models.DateField()
    period_end = models.DateField()
    currency = FixedCharField(max_length=3)
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'customer_budget'
        constraints = [
            models.UniqueConstraint(fields=['owner_user', 'name', 'period_start'], name='ns_9a0feb2d46c59c1cb5e'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_a85c4bc905e754c4242'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_1ec16a4a925c4416f3b'),
            models.CheckConstraint(condition=Q(period_end__isnull=True) | Q(period_start__isnull=True) | Q(period_end__gte=F('period_start')), name='ns_3be8b46ebf52432b911'),
        ]
        indexes = [
        ]


class BudgetLine(FoundationModel):
    'Income/expense/goal allocation lines in one plan without copying market observations.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    budget = models.ForeignKey('customer.Budget', on_delete=models.CASCADE, related_name='+', db_column='budget_id', db_index=False)
    category_code = models.CharField(max_length=60)
    line_kind = models.CharField(max_length=20, choices=(('income', 'income'), ('expense', 'expense'), ('goal_allocation', 'goal_allocation')))
    planned_amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    goal = models.ForeignKey('customer.Goal', on_delete=models.SET_NULL, related_name='+', db_column='goal_id', null=True, blank=True)

    class Meta:
        db_table = 'customer_budget_line'
        constraints = [
            models.UniqueConstraint(fields=['budget', 'line_kind', 'category_code'], name='ns_64e48671da96bc944bc'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_cdcafa7061e3b058857'),
            models.CheckConstraint(condition=Q(line_kind__in=('income', 'expense', 'goal_allocation')), name='ns_ad0a52726ba09790329'),
            models.CheckConstraint(condition=Q(planned_amount__isnull=True) | (Q(planned_amount__gte=Decimal('-9999999999999999.99999999')) & Q(planned_amount__lte=Decimal('9999999999999999.99999999'))), name='ns_6dba3fa12d27816f41b'),
            models.CheckConstraint(condition=Q(planned_amount__isnull=True) | Q(planned_amount__gte=0), name='ns_643e04877120c4f705a'),
        ]
        indexes = [
        ]


class GoalAllocation(FoundationModel):
    'Explicit planned recurring amount from an account to a goal; owner-matched bridge.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    goal = models.ForeignKey('customer.Goal', on_delete=models.CASCADE, related_name='+', db_column='goal_id', db_index=False)
    account = models.ForeignKey('customer.FinancialAccount', on_delete=models.CASCADE, related_name='+', db_column='account_id')
    monthly_amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'customer_goal_allocation'
        constraints = [
            models.UniqueConstraint(fields=['goal', 'account', 'effective_from'], name='ns_7a71855ce1cd7fef677'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_495c102e0c74b100abc'),
            models.CheckConstraint(condition=Q(monthly_amount__isnull=True) | (Q(monthly_amount__gte=Decimal('-9999999999999999.99999999')) & Q(monthly_amount__lte=Decimal('9999999999999999.99999999'))), name='ns_ab864dd243dbf767dab'),
            models.CheckConstraint(condition=Q(monthly_amount__isnull=True) | Q(monthly_amount__gte=0), name='ns_8ef75dc2ee04da53d13'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_064a3e40ffe7fff27dd'),
        ]
        indexes = [
        ]


class TaxProfile(FoundationModel):
    'User-specific year/account/ownership tax facts; no embedded claim of current tax law.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id', db_index=False)
    tax_year = models.SmallIntegerField()
    filing_status = models.CharField(max_length=50, null=True, blank=True)
    jurisdiction_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='jurisdiction_geography_id', null=True, blank=True)
    account_and_ownership_facts = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})
    as_of = models.DateField()

    class Meta:
        db_table = 'customer_tax_profile'
        constraints = [
            models.UniqueConstraint(fields=['owner_user', 'tax_year'], name='ns_d17e1d83d2e5585a9df'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_a8a4d7f8fb34c358167'),
        ]
        indexes = [
        ]


class Position(FoundationModel):
    'Dated holdings within an owner account; no portfolio recommendation engine.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    account = models.ForeignKey('customer.FinancialAccount', on_delete=models.CASCADE, related_name='+', db_column='account_id', db_index=False)
    instrument = models.ForeignKey('market_data.Instrument', on_delete=models.PROTECT, related_name='+', db_column='instrument_id')
    as_of = models.DateField()
    quantity = models.DecimalField(max_digits=34, decimal_places=18, validators=[finite_decimal])
    cost_basis = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)

    class Meta:
        db_table = 'customer_position'
        constraints = [
            models.UniqueConstraint(fields=['account', 'instrument', 'as_of'], name='ns_9c58e9d05fe5eedeaa0'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_3cbecca626a79cf045d'),
            models.CheckConstraint(condition=Q(quantity__isnull=True) | (Q(quantity__gte=Decimal('-9999999999999999.999999999999999999')) & Q(quantity__lte=Decimal('9999999999999999.999999999999999999'))), name='ns_28679159173aa3c394a'),
            models.CheckConstraint(condition=Q(quantity__isnull=True) | Q(quantity__gte=0), name='ns_ee7e2e7cf0d4a76e7aa'),
            models.CheckConstraint(condition=Q(cost_basis__isnull=True) | (Q(cost_basis__gte=Decimal('-9999999999999999.99999999')) & Q(cost_basis__lte=Decimal('9999999999999999.99999999'))), name='ns_c2c5054ce9d8acb53ea'),
            models.CheckConstraint(condition=Q(cost_basis__isnull=True) | Q(cost_basis__gte=0), name='ns_c43e29e0e72503e7c09'),
        ]
        indexes = [
        ]


class ProductQuote(FoundationModel):
    'Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    instrument = models.ForeignKey('market_data.Instrument', on_delete=models.PROTECT, related_name='+', db_column='instrument_id', null=True, blank=True)
    product_label = models.CharField(max_length=255)
    quoted_on = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    currency = FixedCharField(max_length=3)
    rate_percent = models.DecimalField(max_digits=16, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    rate_convention = models.CharField(max_length=40)
    matures_on = models.DateField(null=True, blank=True)
    fees_and_liquidity = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=32768)], blank=True, db_default={})
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)
    quote_kind = models.CharField(max_length=20, choices=(('deposit', 'deposit'), ('loan', 'loan'), ('security', 'security')))
    loan_principal = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    loan_term_months = models.IntegerField(null=True, blank=True)
    points_percent = models.DecimalField(max_digits=16, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    contract_terms = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})

    class Meta:
        db_table = 'customer_product_quote'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_82b69fc5ccb8982b165'),
            models.CheckConstraint(condition=Q(quote_kind__in=('deposit', 'loan', 'security')), name='ns_3eb1531c56b92b1c34e'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_0e6661a89d73046a4f4'),
            models.CheckConstraint(condition=Q(rate_percent__isnull=True) | (Q(rate_percent__gte=Decimal('-99999999.99999999')) & Q(rate_percent__lte=Decimal('99999999.99999999'))), name='ns_92da0b1283eaf42f2cc'),
            models.CheckConstraint(condition=Q(loan_principal__isnull=True) | (Q(loan_principal__gte=Decimal('-9999999999999999.99999999')) & Q(loan_principal__lte=Decimal('9999999999999999.99999999'))), name='ns_502b7ff2e40843c722d'),
            models.CheckConstraint(condition=Q(points_percent__isnull=True) | (Q(points_percent__gte=Decimal('-99999999.99999999')) & Q(points_percent__lte=Decimal('99999999.99999999'))), name='ns_4731755bdeeb82db678'),
            models.CheckConstraint(condition=Q(valid_until__isnull=True) | Q(quoted_on__isnull=True) | Q(valid_until__gte=F('quoted_on')), name='ns_963c7361627f8db4b06'),
        ]
        indexes = [
        ]


class Property(FoundationModel):
    'Private user subject/comparable property, including manually supplied out-of-state location.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    label = models.CharField(max_length=150)
    address_text = models.CharField(max_length=500, null=True, blank=True)
    country_code = FixedCharField(max_length=2, null=True, blank=True)
    property_type_code = models.CharField(max_length=60)
    bedroom_definition = models.CharField(max_length=20, db_default='unreported', default='unreported')
    bedrooms_min = models.SmallIntegerField(null=True, blank=True)
    bedrooms_max = models.SmallIntegerField(null=True, blank=True)
    floor_area_sqft = models.DecimalField(max_digits=18, decimal_places=4, validators=[finite_decimal], null=True, blank=True)
    currency = FixedCharField(max_length=3)
    use_context = models.CharField(max_length=40)
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'customer_property'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_fd5dd698f28ce7467dd'),
            models.CheckConstraint(condition=Q(floor_area_sqft__isnull=True) | (Q(floor_area_sqft__gte=Decimal('-99999999999999.9999')) & Q(floor_area_sqft__lte=Decimal('99999999999999.9999'))), name='ns_16d0d9f3069db01e499'),
            models.CheckConstraint(condition=Q(floor_area_sqft__isnull=True) | Q(floor_area_sqft__gt=0), name='ns_b93a88c5eb19393532c'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_cabe93c9d2671906a0e'),
        ]
        indexes = [
        ]


class PropertyUnit(FoundationModel):
    'Individual room/ADU/rental unit within a user subject property, not a parcel subdivision.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    property = models.ForeignKey('customer.Property', on_delete=models.CASCADE, related_name='+', db_column='property_id', db_index=False)
    unit_label = models.CharField(max_length=100)
    unit_type = models.CharField(max_length=40)
    bedrooms = models.SmallIntegerField(null=True, blank=True)
    floor_area_sqft = models.DecimalField(max_digits=18, decimal_places=4, validators=[finite_decimal], null=True, blank=True)
    utility_allocation_basis = models.CharField(max_length=80, null=True, blank=True)

    class Meta:
        db_table = 'customer_property_unit'
        constraints = [
            models.UniqueConstraint(fields=['property', 'unit_label'], name='ns_c7c5e07f84248533a73'),
            models.UniqueConstraint(fields=['id', 'property', 'owner_user'], name='ns_920632c7259123b0957'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_1e9cab559f033a50107'),
            models.CheckConstraint(condition=Q(bedrooms__isnull=True) | Q(bedrooms__gte=0), name='ns_182453fe8a63374dfc1'),
            models.CheckConstraint(condition=Q(floor_area_sqft__isnull=True) | (Q(floor_area_sqft__gte=Decimal('-99999999999999.9999')) & Q(floor_area_sqft__lte=Decimal('99999999999999.9999'))), name='ns_016334adaecb07ff050'),
            models.CheckConstraint(condition=Q(floor_area_sqft__isnull=True) | Q(floor_area_sqft__gt=0), name='ns_e2ffbf8a1e06ede31ea'),
        ]
        indexes = [
        ]


class PropertyReference(FoundationModel):
    'Reviewed or candidate private-property/public-feature bridge; never inferred by shared labels.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    property = models.ForeignKey('customer.Property', on_delete=models.CASCADE, related_name='+', db_column='property_id', db_index=False)
    feature = models.ForeignKey('market_data.SpatialFeature', on_delete=models.PROTECT, related_name='+', db_column='feature_id')
    match_method = models.CharField(max_length=80)
    review_state = models.CharField(max_length=20, db_default='candidate', default='candidate', choices=(('candidate', 'candidate'), ('reviewed', 'reviewed'), ('rejected', 'rejected')))
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'customer_property_reference'
        constraints = [
            models.UniqueConstraint(fields=['property', 'feature', 'match_method'], name='ns_3c26814fc84ff346381'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_42ebec5bd791e33893d'),
            models.CheckConstraint(condition=Q(review_state__in=('candidate', 'reviewed', 'rejected')), name='ns_dc791669d16e2504dfa'),
        ]
        indexes = [
        ]


class PropertyQuote(FoundationModel):
    'Actual purchase/rent/room/ADU/unit quote or executed contract amount with date and definition.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    property = models.ForeignKey('customer.Property', on_delete=models.CASCADE, related_name='+', db_column='property_id')
    unit = models.ForeignKey('customer.PropertyUnit', on_delete=models.SET_NULL, related_name='+', db_column='unit_id', null=True, blank=True)
    quote_kind = models.CharField(max_length=40, choices=(('purchase_offer', 'purchase_offer'), ('listing_price', 'listing_price'), ('listing_rent', 'listing_rent'), ('executed_rent', 'executed_rent'), ('room_rent', 'room_rent'), ('ADU_rent', 'ADU_rent'), ('unit_rent', 'unit_rent')))
    amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal])
    currency = FixedCharField(max_length=3)
    amount_period = models.CharField(max_length=20, choices=(('one_off', 'one_off'), ('month', 'month'), ('night', 'night')))
    quoted_on = models.DateField()
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    rent_definition = models.CharField(max_length=30, db_default='not_applicable', default='not_applicable')
    utilities_included = models.BooleanField(null=True, blank=True)
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)
    furnished = models.BooleanField(null=True, blank=True)

    class Meta:
        db_table = 'customer_property_quote'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_ca75b36b2c398d7d747'),
            models.CheckConstraint(condition=Q(quote_kind__in=('purchase_offer', 'listing_price', 'listing_rent', 'executed_rent', 'room_rent', 'ADU_rent', 'unit_rent')), name='ns_3cdbb0cb8cf767bdb31'),
            models.CheckConstraint(condition=Q(amount_period__in=('one_off', 'month', 'night')), name='ns_ca25e0ceab50daf1c64'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | (Q(amount__gte=Decimal('-9999999999999999.99999999')) & Q(amount__lte=Decimal('9999999999999999.99999999'))), name='ns_5b45e5da11b896ccc25'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | Q(amount__gte=0), name='ns_b33fd925736647cfe7e'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_c7101a0fda35f6725e5'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_15966aacbd768cfb45b'),
        ]
        indexes = [
        ]


class PropertyCost(FoundationModel):
    'Itemized tax/insurance/HOA/maintenance/capex/utilities/transaction/operating cost evidence or editable assumption.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    property = models.ForeignKey('customer.Property', on_delete=models.CASCADE, related_name='+', db_column='property_id')
    unit = models.ForeignKey('customer.PropertyUnit', on_delete=models.SET_NULL, related_name='+', db_column='unit_id', null=True, blank=True)
    cost_code = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    rate_percent = models.DecimalField(max_digits=16, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    rate_base = models.CharField(max_length=50, null=True, blank=True)
    currency = FixedCharField(max_length=3)
    cadence = models.CharField(max_length=20)
    as_of = models.DateField()
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    input_origin = models.CharField(max_length=30)
    tax_year = models.SmallIntegerField(null=True, blank=True)
    assessment_year = models.SmallIntegerField(null=True, blank=True)
    taxable_value = models.DecimalField(max_digits=24, decimal_places=8, validators=[finite_decimal], null=True, blank=True)
    terms = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=32768)], blank=True, db_default={})
    evidence_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.SET_NULL, related_name='+', db_column='evidence_document_id', null=True, blank=True)

    class Meta:
        db_table = 'customer_property_cost'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_fd7580dcc82f1c8d4f9'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | (Q(amount__gte=Decimal('-9999999999999999.99999999')) & Q(amount__lte=Decimal('9999999999999999.99999999'))), name='ns_1cd990b0ed06cf84860'),
            models.CheckConstraint(condition=Q(rate_percent__isnull=True) | (Q(rate_percent__gte=Decimal('-99999999.99999999')) & Q(rate_percent__lte=Decimal('99999999.99999999'))), name='ns_e23090ec71fba117b39'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_f74e1d819d16bdf5da5'),
            models.CheckConstraint(condition=Q(taxable_value__isnull=True) | (Q(taxable_value__gte=Decimal('-9999999999999999.99999999')) & Q(taxable_value__lte=Decimal('9999999999999999.99999999'))), name='ns_bdb15c1a52ce27e9199'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_8d9288a06596f932459'),
        ]
        indexes = [
        ]
