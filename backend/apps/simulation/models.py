"""Validated foundation models; generated from the v1 catalog plus v1.1 amendment."""
from decimal import Decimal
from django.db import models
from django.db.models import F, Q
from functools import partial
from django.contrib.postgres.indexes import GistIndex
from django.db.models.functions import Now
from django.utils import timezone as django_timezone
from apps.foundation_fields import (FoundationModel, FixedCharField, NativeGeometryField, AnalysisGeometryField, finite_decimal, bounded_json_object)


class Scenario(FoundationModel):
    'Owner saved/copyable decision container; real profile never mutated by simulation.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    name = models.CharField(max_length=150)
    scenario_type = models.CharField(max_length=12)
    state = models.CharField(max_length=20, db_default='draft', default='draft', choices=(('draft', 'draft'), ('saved', 'saved'), ('archived', 'archived')))
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    updated_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)

    class Meta:
        db_table = 'simulation_scenario'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_2a90ce3d5b97edec54b'),
            models.CheckConstraint(condition=Q(state__in=('draft', 'saved', 'archived')), name='ns_fdc1064214a13babb8a'),
        ]
        indexes = [
        ]


class Revision(FoundationModel):
    'Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    scenario = models.ForeignKey('simulation.Scenario', on_delete=models.CASCADE, related_name='+', db_column='scenario_id', db_index=False)
    revision_number = models.IntegerField()
    as_of = models.DateField()
    horizon_months = models.IntegerField()
    base_currency = FixedCharField(max_length=3)
    input_schema_version = models.CharField(max_length=100)
    input_sha256 = FixedCharField(max_length=64)
    household_snapshot = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=1048576)], blank=True, db_default={})
    property_snapshot = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=1048576)], blank=True, db_default={})
    investment_snapshot = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=1048576)], blank=True, db_default={})
    assumptions = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=1048576)], blank=True, db_default={})
    input_provenance = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=1048576)], blank=True, db_default={})
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    sealed_at = models.DateTimeField(null=True, blank=True)
    coverage_policy = models.ForeignKey('market_data.CoveragePolicy', on_delete=models.PROTECT, related_name='+', db_column='coverage_policy_id', null=True, blank=True)

    class Meta:
        db_table = 'simulation_revision'
        constraints = [
            models.UniqueConstraint(fields=['scenario', 'revision_number'], name='ns_2980d0add6b8d8965dd'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_2dfd79154437605c8d1'),
            models.CheckConstraint(condition=Q(horizon_months__isnull=True) | Q(horizon_months__gt=0), name='ns_eb7fb223ed2f9c923f3'),
            models.CheckConstraint(condition=Q(base_currency__isnull=True) | Q(base_currency__regex=r'^[A-Z]{3}$'), name='ns_68f10c2e17efa155566'),
            models.CheckConstraint(condition=Q(input_sha256__regex=r'^[a-f0-9]{64}$'), name='ns_2d7c2124c7059e9288c'),
        ]
        indexes = [
        ]


class MarketInput(FoundationModel):
    'Pin exact immutable release+series/date selector used by one snapshot input.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    revision = models.ForeignKey('simulation.Revision', on_delete=models.CASCADE, related_name='+', db_column='revision_id', db_index=False)
    input_key = models.CharField(max_length=160)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id')
    series = models.ForeignKey('market_data.MarketSeries', on_delete=models.PROTECT, related_name='+', db_column='series_id')
    start_on = models.DateField()
    end_on = models.DateField()
    selection_version = models.CharField(max_length=100)
    resolution_role = models.CharField(max_length=30)
    missing_period_policy = models.CharField(max_length=40)

    class Meta:
        db_table = 'simulation_market_input'
        constraints = [
            models.UniqueConstraint(fields=['revision', 'input_key'], name='ns_4078c7606841ffbe44e'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_5b1297b3c941f018ab3'),
            models.CheckConstraint(condition=Q(end_on__isnull=True) | Q(start_on__isnull=True) | Q(end_on__gte=F('start_on')), name='ns_8b86fccd27b75e98117'),
        ]
        indexes = [
        ]


class Run(FoundationModel):
    'Calculation attempt with engine/conventions/version/seed, not market import.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    revision = models.ForeignKey('simulation.Revision', on_delete=models.CASCADE, related_name='+', db_column='revision_id')
    engine_version = models.CharField(max_length=160)
    engine_artifact_sha256 = FixedCharField(max_length=64)
    conventions_version = models.CharField(max_length=100)
    configuration_sha256 = FixedCharField(max_length=64)
    random_seed = models.BigIntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, db_default='pending', default='pending', choices=(('pending', 'pending'), ('running', 'running'), ('succeeded', 'succeeded'), ('partial', 'partial'), ('failed', 'failed')))
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error_code = models.CharField(max_length=100, null=True, blank=True)
    run_summary = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})
    result_snapshot = models.JSONField(null=True, blank=True, editable=False)

    class Meta:
        db_table = 'simulation_run'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_069a63439a748baa483'),
            models.CheckConstraint(condition=Q(status__in=('pending', 'running', 'succeeded', 'partial', 'failed')), name='ns_8ca60d075e0088d9bbb'),
            models.CheckConstraint(condition=Q(engine_artifact_sha256__regex=r'^[a-f0-9]{64}$'), name='ns_09a12dc0ced5cdc1232'),
            models.CheckConstraint(condition=Q(configuration_sha256__regex=r'^[a-f0-9]{64}$'), name='ns_1c086e479339747a259'),
            models.CheckConstraint(condition=Q(finished_at__isnull=True) | Q(started_at__isnull=True) | Q(finished_at__gte=F('started_at')), name='ns_2ca2e80f65fa56ea645'),
        ]
        indexes = [
        ]


class Result(FoundationModel):
    'Typed monthly/summary derived outcome cells, never original MarketObservation.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    run = models.ForeignKey('simulation.Run', on_delete=models.CASCADE, related_name='+', db_column='run_id', db_index=False)
    metric_code = models.CharField(max_length=100)
    subject_key = models.CharField(max_length=160, db_default='household', default='household')
    period_index = models.IntegerField()
    reference_date = models.DateField(null=True, blank=True)
    value = models.DecimalField(max_digits=34, decimal_places=18, validators=[finite_decimal], null=True, blank=True)
    unit = models.CharField(max_length=80)
    currency = FixedCharField(max_length=3, null=True, blank=True)
    value_state = models.CharField(max_length=20, choices=(('available', 'available'), ('unavailable', 'unavailable'), ('not_applicable', 'not_applicable')))
    result_kind = models.CharField(max_length=20, choices=(('derived', 'derived'), ('scenario', 'scenario'), ('forecast', 'forecast')))
    details = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=16384)], blank=True, db_default={})

    class Meta:
        db_table = 'simulation_result'
        constraints = [
            models.UniqueConstraint(fields=['run', 'metric_code', 'subject_key', 'period_index'], name='ns_67829390941bff94cde'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_74d886d221edcaa188c'),
            models.CheckConstraint(condition=Q(value_state__in=('available', 'unavailable', 'not_applicable')), name='ns_7c1dc4a929033ad0b91'),
            models.CheckConstraint(condition=Q(result_kind__in=('derived', 'scenario', 'forecast')), name='ns_1d1965a2904d9dac555'),
            models.CheckConstraint(condition=Q(period_index__isnull=True) | Q(period_index__gte=0), name='ns_51d807433d7877d63a2'),
            models.CheckConstraint(condition=Q(value__isnull=True) | (Q(value__gte=Decimal('-9999999999999999.999999999999999999')) & Q(value__lte=Decimal('9999999999999999.999999999999999999'))), name='ns_6ce6ad116934553ef74'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_cbbf48a1d421cb79a04'),
        ]
        indexes = [
            models.Index(fields=['run', 'metric_code', 'period_index'], name='ns_c3fdb6176b4b8c97daf'),
        ]


class Comparison(FoundationModel):
    'Owner saved comparison of compatible run snapshots on common starting resources/time.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    name = models.CharField(max_length=150)
    created_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    comparison_policy_version = models.CharField(max_length=100)
    compatibility_summary = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})

    class Meta:
        db_table = 'simulation_comparison'
        constraints = [
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_75f5fc01c67df3f6a14'),
        ]
        indexes = [
        ]


class ComparisonItem(FoundationModel):
    'Many runs reused across comparisons without copying output cells.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    comparison = models.ForeignKey('simulation.Comparison', on_delete=models.CASCADE, related_name='+', db_column='comparison_id', db_index=False)
    run = models.ForeignKey('simulation.Run', on_delete=models.PROTECT, related_name='+', db_column='run_id')
    display_order = models.IntegerField()
    role = models.CharField(max_length=20, choices=(('baseline', 'baseline'), ('alternative', 'alternative')))

    class Meta:
        db_table = 'simulation_comparison_item'
        constraints = [
            models.UniqueConstraint(fields=['comparison', 'run'], name='ns_6b9aafe11089536b23d'),
            models.UniqueConstraint(fields=['comparison', 'display_order'], name='ns_ac81484d40aae34b41f'),
            models.UniqueConstraint(fields=['comparison'], name='ns_1d9eded22cd1d232eea', condition=Q(role='baseline')),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_9ba982b81a2bb3079f6'),
            models.CheckConstraint(condition=Q(role__in=('baseline', 'alternative')), name='ns_ec6130dcd902b32b456'),
            models.CheckConstraint(condition=Q(display_order__isnull=True) | Q(display_order__gte=0), name='ns_a8618cf890c710edf6e'),
        ]
        indexes = [
        ]


class RuleEvidence(FoundationModel):
    'Snapshot-specific authoritative/documented rules/permissions evidence and unresolved status.'
    id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='+', db_column='owner_user_id')
    revision = models.ForeignKey('simulation.Revision', on_delete=models.CASCADE, related_name='+', db_column='revision_id', db_index=False)
    rule_code = models.CharField(max_length=100)
    jurisdiction_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='jurisdiction_geography_id', null=True, blank=True)
    jurisdiction_label = models.CharField(max_length=255, null=True, blank=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    private_document = models.ForeignKey('customer.EvidenceDocument', on_delete=models.PROTECT, related_name='+', db_column='private_document_id', null=True, blank=True)
    public_artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='public_artifact_id', null=True, blank=True)
    review_state = models.CharField(max_length=25, db_default='unknown', default='unknown', choices=(('unknown', 'unknown'), ('source_documented', 'source_documented'), ('reviewed', 'reviewed'), ('blocked', 'blocked')))
    reviewed_at = models.DateTimeField(null=True, blank=True)
    evidence_summary = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=65536)], blank=True, db_default={})
    input_scope_key = models.CharField(max_length=160, db_default='household', default='household')

    class Meta:
        db_table = 'simulation_rule_evidence'
        constraints = [
            models.UniqueConstraint(fields=['revision', 'input_scope_key', 'rule_code'], name='ns_b900775b80d3f9a105e'),
            models.UniqueConstraint(fields=['id', 'owner_user'], name='ns_a9ebb06f05d93b927d5'),
            models.CheckConstraint(condition=Q(review_state__in=('unknown', 'source_documented', 'reviewed', 'blocked')), name='ns_def8ecb5d0c0bcba81d'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_14650586acbd2896da1'),
        ]
        indexes = [
        ]
