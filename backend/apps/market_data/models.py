"""Approved 13-entity Market-data schema. No acquisition or import operations."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q, Value
from django.db.models.functions import Cast
from django.db.models.lookups import Exact, LessThanOrEqual
from django.utils import timezone

from .validators import (
    sha256_validator, validate_finite, validate_identifier,
    validate_metadata, validate_storage_path,
)


def choices_check(field, choices, name):
    return models.CheckConstraint(condition=Q(**{f'{field}__in': getattr(choices, 'values', choices)}), name=name)


def nonempty_check(name, *fields):
    condition = Q()
    for field in fields:
        condition &= ~Q(**{field: ''})
    return models.CheckConstraint(condition=condition, name=name)


def metadata_field():
    return models.JSONField(default=dict, blank=True, validators=[validate_metadata])


def json_checks(field, prefix):
    return [
        models.CheckConstraint(
            condition=Exact(models.Func(F(field), function='jsonb_typeof', output_field=models.CharField()), Value('object')),
            name=f'{prefix}_object',
        ),
        models.CheckConstraint(
            condition=LessThanOrEqual(models.Func(Cast(F(field), models.TextField()),
                                                 function='octet_length', output_field=models.IntegerField()), Value(16384)),
            name=f'{prefix}_bounded',
        ),
    ]


def same_dataset(instance, dataset_id, **relationships):
    errors = {}
    for field, model in relationships.items():
        key = getattr(instance, f'{field}_id')
        if key is not None:
            other = model.objects.filter(pk=key).values_list('dataset_id', flat=True).first()
            if other is not None and other != dataset_id:
                errors[field] = 'Must belong to the same dataset.'
    if errors:
        raise ValidationError(errors)


class ValidatedModel(models.Model):
    """Ordinary writes validate; PostgreSQL also guards bulk/direct SQL writes."""
    immutable_fields = ()

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        if not self._state.adding and self.immutable_fields:
            old = type(self).objects.filter(pk=self.pk).values(*self.immutable_fields).first()
            if old:
                errors = {field: 'This identity/provenance field is immutable.'
                          for field in self.immutable_fields if old[field] != getattr(self, field)}
                if errors:
                    raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)


class DataSource(ValidatedModel):
    class AccessMethod(models.TextChoices):
        CSV = 'csv', 'CSV'
        API = 'api', 'API'
        PUBLISHED_FILE = 'published_file', 'Published file'
        PERMITTED_HTML = 'permitted_html', 'Permitted HTML'
        LOCAL = 'local', 'Local'

    code = models.CharField(max_length=160, unique=True, validators=[validate_identifier])
    name = models.CharField(max_length=255)
    homepage_url = models.URLField(max_length=2048, blank=True)
    documentation_url = models.URLField(max_length=2048, null=True, blank=True)
    terms_url = models.URLField(max_length=2048, null=True, blank=True)
    access_method = models.CharField(max_length=20, choices=AccessMethod)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    immutable_fields = ('code',)

    class Meta:
        constraints = [choices_check('access_method', ('csv', 'api', 'published_file', 'permitted_html', 'local'), 'source_access_valid'),
                       nonempty_check('source_code_nonempty', 'code')]


class MarketDataset(ValidatedModel):
    payload_kind = models.CharField(max_length=20, default='numerical', choices=[
        ('numerical', 'Numerical'), ('spatial', 'Spatial'), ('reference', 'Reference'), ('relations', 'Relations')])
    source = models.ForeignKey(DataSource, on_delete=models.PROTECT, related_name='datasets', db_index=False)
    code = models.CharField(max_length=160, validators=[validate_identifier])
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    source_url = models.URLField(max_length=2048, null=True, blank=True)
    methodology_url = models.URLField(max_length=2048, null=True, blank=True)
    configuration = metadata_field()
    active = models.BooleanField(default=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    immutable_fields = ('source_id', 'code')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['source', 'code'], name='dataset_source_code_uniq'),
                       choices_check('payload_kind', ('numerical', 'spatial', 'reference', 'relations'), 'dataset_payload_valid'),
                       nonempty_check('dataset_code_nonempty', 'code'),
                       *json_checks('configuration', 'dataset_config')]


class Geography(ValidatedModel):
    class Level(models.TextChoices):
        METRO = 'metro', 'Metro'
        COUNTY = 'county', 'County'
        CITY = 'city', 'City'
        ZIP = 'zip', 'ZIP'
        ZCTA = 'zcta', 'Census ZCTA'
        TAX_AREA = 'tax_area', 'Tax area'
        STATE = 'state', 'State'
        NATION = 'nation', 'National'

    namespace = models.CharField(max_length=100, validators=[validate_identifier])
    external_code = models.CharField(max_length=160, validators=[validate_identifier])
    name = models.CharField(max_length=255)
    level = models.CharField(max_length=16, choices=Level)
    state_code = models.CharField(max_length=16, null=True, blank=True)
    boundary_version = models.CharField(max_length=160, validators=[validate_identifier])
    metadata = metadata_field()
    immutable_fields = ('namespace', 'external_code', 'boundary_version', 'level')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['namespace', 'external_code', 'boundary_version'], name='geography_identity_uniq'),
                       choices_check('level', ('metro', 'county', 'city', 'zip', 'zcta', 'tax_area', 'state', 'nation'), 'geography_level_valid'),
                       nonempty_check('geography_identity_nonempty', 'namespace', 'external_code', 'boundary_version'),
                       *json_checks('metadata', 'geography_meta')]


class MarketMetric(ValidatedModel):
    code = models.CharField(max_length=160, unique=True, validators=[validate_identifier])
    name = models.CharField(max_length=255)
    definition = models.TextField()
    unit = models.CharField(max_length=80, validators=[validate_identifier])
    measurement_type = models.CharField(max_length=80, validators=[validate_identifier])
    metadata = metadata_field()
    immutable_fields = ('code', 'unit', 'measurement_type')

    class Meta:
        constraints = [nonempty_check('metric_identity_nonempty', 'code', 'unit', 'measurement_type'),
                       *json_checks('metadata', 'metric_meta')]


class MarketSeries(ValidatedModel):
    class Frequency(models.TextChoices):
        WEEKLY = 'weekly', 'Weekly'
        MONTHLY = 'monthly', 'Monthly'
        QUARTERLY = 'quarterly', 'Quarterly'
        ANNUAL = 'annual', 'Annual'
        MULTI_YEAR = 'multi_year', 'Multi-year'

    dataset = models.ForeignKey(MarketDataset, on_delete=models.PROTECT, related_name='series', db_index=False)
    metric = models.ForeignKey(MarketMetric, on_delete=models.PROTECT, related_name='series', db_index=False)
    geography = models.ForeignKey(Geography, on_delete=models.PROTECT, related_name='series')
    source_series_key = models.CharField(max_length=255, validators=[validate_identifier])
    frequency = models.CharField(max_length=16, choices=Frequency)
    segment_code = models.CharField(max_length=160, validators=[validate_identifier])
    seasonal_adjustment = models.CharField(max_length=160, validators=[validate_identifier])
    methodology_code = models.CharField(max_length=160, validators=[validate_identifier])
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    immutable_fields = ('dataset_id', 'metric_id', 'geography_id', 'source_series_key',
                        'frequency', 'segment_code', 'seasonal_adjustment', 'methodology_code')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['dataset', 'source_series_key'], name='series_source_key_uniq'),
            models.UniqueConstraint(fields=['dataset', 'metric', 'geography', 'frequency', 'segment_code',
                                            'seasonal_adjustment', 'methodology_code'], name='series_identity_uniq'),
            choices_check('frequency', ('weekly', 'monthly', 'quarterly', 'annual', 'multi_year'), 'series_frequency_valid'),
            nonempty_check('series_identity_nonempty', 'source_series_key', 'segment_code',
                           'seasonal_adjustment', 'methodology_code'),
        ]
        indexes = [models.Index(fields=['metric', 'geography'], name='series_metric_geo_idx')]


class DataArtifact(ValidatedModel):
    class Kind(models.TextChoices):
        RAW_SOURCE = 'raw_source', 'Raw source'
        PREPARED = 'prepared', 'Prepared'
        MANIFEST = 'manifest', 'Manifest'
        QUALITY_REPORT = 'quality_report', 'Quality report'
        GEOGRAPHY_REFERENCE = 'geography_reference', 'Geography reference'

    sha256 = models.CharField(max_length=64, unique=True, validators=[sha256_validator])
    storage_path = models.CharField(max_length=1024, validators=[validate_storage_path])
    kind = models.CharField(max_length=24, choices=Kind)
    content_type = models.CharField(max_length=160)
    size_bytes = models.PositiveBigIntegerField()
    original_filename = models.CharField(max_length=255)
    source_url = models.URLField(max_length=2048, null=True, blank=True)
    first_seen_at = models.DateTimeField(default=timezone.now, editable=False)
    retrieved_at = models.DateTimeField(null=True, blank=True)
    metadata = metadata_field()

    class Meta:
        constraints = [choices_check('kind', ('raw_source', 'prepared', 'manifest', 'quality_report', 'geography_reference'), 'artifact_kind_valid'),
                       models.CheckConstraint(condition=Q(sha256__regex=r'^[a-f0-9]{64}$'), name='artifact_sha256_valid'),
                       nonempty_check('artifact_path_nonempty', 'storage_path'),
                       models.CheckConstraint(condition=~(Q(storage_path__contains=chr(92)) | Q(storage_path__regex='(^/|:|(^|/)[.][.]?(/|$)|//|/$)')), name='artifact_path_relative'),
                       *json_checks('metadata', 'artifact_meta')]


class DatasetRelease(ValidatedModel):
    class State(models.TextChoices):
        PENDING = 'pending', 'Pending'
        VALIDATED = 'validated', 'Validated'
        REJECTED = 'rejected', 'Rejected'

    dataset = models.ForeignKey(MarketDataset, on_delete=models.PROTECT, related_name='releases', db_index=False)
    release_fingerprint = models.CharField(max_length=64, validators=[sha256_validator])
    contract_version = models.CharField(max_length=100, validators=[validate_identifier])
    preparation_version = models.CharField(max_length=160, validators=[validate_identifier])
    source_version_label = models.CharField(max_length=255, null=True, blank=True)
    source_published_at = models.DateTimeField(null=True, blank=True)
    first_seen_at = models.DateTimeField(default=timezone.now, editable=False)
    validation_state = models.CharField(max_length=16, choices=State, default=State.PENDING)
    validation_summary = metadata_field()
    validated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    immutable_fields = ('dataset_id', 'release_fingerprint', 'contract_version', 'preparation_version',
                        'source_version_label', 'source_published_at', 'first_seen_at', 'created_at')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['dataset', 'release_fingerprint'], name='release_fingerprint_uniq'),
            choices_check('validation_state', ('pending', 'validated', 'rejected'), 'release_state_valid'),
            models.CheckConstraint(condition=Q(release_fingerprint__regex=r'^[a-f0-9]{64}$'), name='release_fingerprint_valid'),
            models.CheckConstraint(condition=~Q(validation_state='validated') | Q(validated_at__isnull=False), name='release_validated_timestamp'),
            nonempty_check('release_versions_nonempty', 'contract_version', 'preparation_version'),
            *json_checks('validation_summary', 'release_summary'),
        ]
        indexes = [models.Index(fields=['dataset', 'first_seen_at'], name='release_dataset_seen_idx')]

    def clean(self):
        super().clean()
        if self.validation_state == self.State.VALIDATED:
            roles = set(self.artifact_links.values_list('role', flat=True)) if self.pk else set()
            payload_role = {'numerical': 'prepared_observations', 'spatial': 'prepared_spatial',
                            'reference': 'prepared_reference', 'relations': 'prepared_relations'}[self.dataset.payload_kind]
            if not {payload_role, 'manifest'} <= roles:
                raise ValidationError({'validation_state': 'Payload-specific prepared and manifest artifacts are required.'})


class ReleaseArtifact(ValidatedModel):
    class Role(models.TextChoices):
        SOURCE_INPUT = 'source_input', 'Source input'
        PREPARED_OBSERVATIONS = 'prepared_observations', 'Prepared observations'
        PREPARED_SPATIAL = 'prepared_spatial', 'Prepared spatial'
        PREPARED_REFERENCE = 'prepared_reference', 'Prepared reference'
        PREPARED_RELATIONS = 'prepared_relations', 'Prepared relations'
        MANIFEST = 'manifest', 'Manifest'
        QUALITY_REPORT = 'quality_report', 'Quality report'
        GEOGRAPHIC_REFERENCE = 'geographic_reference', 'Geographic reference'

    release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='artifact_links', db_index=False)
    artifact = models.ForeignKey(DataArtifact, on_delete=models.PROTECT, related_name='release_links')
    role = models.CharField(max_length=24, choices=Role)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'artifact', 'role'], name='release_artifact_role_uniq'),
                       models.UniqueConstraint(fields=['release', 'role', 'position'], name='release_artifact_position_uniq'),
                       choices_check('role', ('source_input', 'prepared_observations', 'prepared_spatial', 'prepared_reference', 'prepared_relations', 'manifest', 'quality_report', 'geographic_reference'), 'release_artifact_role_valid')]

    def clean(self):
        super().clean()
        if self.release_id and DatasetRelease.objects.filter(pk=self.release_id).exclude(validation_state='pending').exists():
            raise ValidationError({'release': 'Only pending releases accept artifact changes.'})
        kind = {'manifest': 'manifest', 'prepared_observations': 'prepared', 'prepared_spatial': 'prepared',
                'prepared_reference': 'prepared', 'prepared_relations': 'prepared'}.get(self.role)
        if kind and self.artifact_id and DataArtifact.objects.filter(pk=self.artifact_id).exclude(kind=kind).exists():
            raise ValidationError({'artifact': 'Artifact kind must match the required role.'})


class MarketObservation(ValidatedModel):
    class ValidationStatus(models.TextChoices):
        VALID = 'valid', 'Valid'
        WARNING_ACCEPTED = 'warning_accepted', 'Warning accepted'

    release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='observations', db_index=False)
    series = models.ForeignKey(MarketSeries, on_delete=models.PROTECT, related_name='observations', db_index=False)
    reference_date = models.DateField()
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    value = models.DecimalField(max_digits=34, decimal_places=18, validators=[validate_finite])
    validation_status = models.CharField(max_length=24, choices=ValidationStatus, default=ValidationStatus.VALID)
    source_row_number = models.PositiveBigIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    observation_metadata = metadata_field()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['release', 'series', 'reference_date'], name='observation_identity_uniq'),
            models.CheckConstraint(condition=Q(period_start__isnull=True) | Q(period_end__isnull=True) | Q(period_start__lte=F('period_end')), name='observation_period_order'),
            models.CheckConstraint(condition=Q(value__gte=Decimal('-9999999999999999.999999999999999999')) & Q(value__lte=Decimal('9999999999999999.999999999999999999')), name='observation_value_finite'),
            models.CheckConstraint(condition=Q(source_row_number__isnull=True) | Q(source_row_number__gte=1), name='observation_source_row_valid'),
            choices_check('validation_status', ('valid', 'warning_accepted'), 'observation_status_valid'),
            *json_checks('observation_metadata', 'observation_meta'),
        ]
        indexes = [models.Index(fields=['series', 'reference_date'], name='observation_series_date_idx')]

    def clean(self):
        super().clean()
        if self.release_id:
            release = DatasetRelease.objects.filter(pk=self.release_id).values('dataset_id', 'validation_state').first()
            if release:
                same_dataset(self, release['dataset_id'], series=MarketSeries)
                if release['validation_state'] != 'pending':
                    raise ValidationError({'release': 'Only pending releases accept observation changes.'})


class ImportRun(ValidatedModel):
    class Status(models.TextChoices):
        RUNNING = 'running', 'Running'
        VALIDATED = 'validated', 'Validated'
        PUBLISHED = 'published', 'Published'
        NOOP = 'noop', 'No-op'
        REJECTED = 'rejected', 'Rejected'
        FAILED = 'failed', 'Failed'

    class Trigger(models.TextChoices):
        STARTUP = 'startup', 'Startup'
        MANUAL = 'manual', 'Manual'
        SCHEDULED = 'scheduled', 'Scheduled'
        TEST = 'test', 'Test'

    dataset = models.ForeignKey(MarketDataset, on_delete=models.PROTECT, related_name='import_runs', db_index=False)
    release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='import_runs', null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status, default=Status.RUNNING)
    trigger = models.CharField(max_length=16, choices=Trigger)
    contract_version = models.CharField(max_length=100, validators=[validate_identifier])
    preparation_version = models.CharField(max_length=160, validators=[validate_identifier])
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    rows_examined = models.PositiveBigIntegerField(default=0)
    observations_valid = models.PositiveBigIntegerField(default=0)
    observations_missing = models.PositiveBigIntegerField(default=0)
    observations_rejected = models.PositiveBigIntegerField(default=0)
    summary = metadata_field()
    error_message = models.TextField(blank=True)
    immutable_fields = ('dataset_id',)

    class Meta:
        constraints = [choices_check('status', ('running', 'validated', 'published', 'noop', 'rejected', 'failed'), 'import_status_valid'),
                       choices_check('trigger', ('startup', 'manual', 'scheduled', 'test'), 'import_trigger_valid'),
                       models.CheckConstraint(condition=Q(finished_at__isnull=True) | Q(finished_at__gte=F('started_at')), name='import_time_order'),
                       nonempty_check('import_versions_nonempty', 'contract_version', 'preparation_version'),
                       *json_checks('summary', 'import_summary')]
        indexes = [models.Index(fields=['dataset', 'started_at'], name='import_dataset_started_idx')]

    def clean(self):
        super().clean()
        same_dataset(self, self.dataset_id, release=DatasetRelease)


class ValidationIssue(ValidatedModel):
    class Severity(models.TextChoices):
        INFO = 'info', 'Info'
        WARNING = 'warning', 'Warning'
        ERROR = 'error', 'Error'

    run = models.ForeignKey(ImportRun, on_delete=models.PROTECT, related_name='issues', db_index=False)
    severity = models.CharField(max_length=16, choices=Severity)
    code = models.CharField(max_length=100, validators=[validate_identifier])
    series = models.ForeignKey(MarketSeries, on_delete=models.PROTECT, related_name='validation_issues', null=True, blank=True)
    reference_date = models.DateField(null=True, blank=True)
    source_location = models.CharField(max_length=1024, null=True, blank=True)
    message = models.TextField()
    details = metadata_field()

    class Meta:
        constraints = [choices_check('severity', ('info', 'warning', 'error'), 'issue_severity_valid'),
                       nonempty_check('issue_code_nonempty', 'code'),
                       *json_checks('details', 'issue_details')]
        indexes = [models.Index(fields=['run', 'severity'], name='issue_run_severity_idx')]

    def clean(self):
        super().clean()
        dataset_id = ImportRun.objects.filter(pk=self.run_id).values_list('dataset_id', flat=True).first()
        if dataset_id is not None:
            same_dataset(self, dataset_id, series=MarketSeries)


class DatasetPublication(ValidatedModel):
    dataset = models.OneToOneField(MarketDataset, on_delete=models.PROTECT, primary_key=True, related_name='publication')
    active_release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='active_publications')
    activated_at = models.DateTimeField(default=timezone.now)
    immutable_fields = ('dataset_id',)

    def clean(self):
        super().clean()
        same_dataset(self, self.dataset_id, active_release=DatasetRelease)
        if self.active_release_id and DatasetRelease.objects.filter(pk=self.active_release_id).exclude(validation_state='validated').exists():
            raise ValidationError({'active_release': 'Only a validated release may be published.'})


class PublicationEvent(ValidatedModel):
    class Reason(models.TextChoices):
        INITIAL = 'initial', 'Initial'
        UPDATE = 'update', 'Update'
        ROLLBACK = 'rollback', 'Rollback'

    dataset = models.ForeignKey(MarketDataset, on_delete=models.PROTECT, related_name='publication_events', db_index=False)
    previous_release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='superseding_events', null=True, blank=True)
    new_release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT, related_name='publication_events')
    run = models.ForeignKey(ImportRun, on_delete=models.PROTECT, related_name='publication_events', null=True, blank=True)
    activated_at = models.DateTimeField(default=timezone.now)
    reason = models.CharField(max_length=16, choices=Reason)

    class Meta:
        constraints = [
            choices_check('reason', ('initial', 'update', 'rollback'), 'event_reason_valid'),
            models.CheckConstraint(condition=Q(previous_release__isnull=True) | ~Q(previous_release=F('new_release')), name='event_release_changes'),
            models.CheckConstraint(condition=Q(reason='initial', previous_release__isnull=True) | (~Q(reason='initial') & Q(previous_release__isnull=False)), name='event_initial_consistent'),
        ]
        indexes = [models.Index(fields=['dataset', 'activated_at', 'id'], name='event_dataset_time_idx')]

    def clean(self):
        super().clean()
        if not self._state.adding:
            raise ValidationError('Publication events are append-only.')
        same_dataset(self, self.dataset_id, previous_release=DatasetRelease,
                     new_release=DatasetRelease, run=ImportRun)
        if self.new_release_id and DatasetRelease.objects.filter(pk=self.new_release_id).exclude(validation_state='validated').exists():
            raise ValidationError({'new_release': 'Only a validated release may be published.'})


class ReleaseUseDecision(models.Model):
    """Append-only product use review for one immutable prepared release."""

    release = models.ForeignKey(DatasetRelease, on_delete=models.PROTECT)
    approved = models.BooleanField()
    recorded_at = models.DateTimeField(auto_now_add=True)
    reviewer = models.CharField(max_length=120)
    evidence_reference = models.CharField(max_length=500)
    attribution = models.CharField(max_length=250, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["release", "-id"], name="md_use_release_latest"),
        ]
        constraints = [
            nonempty_check("md_use_review_required", "reviewer", "evidence_reference"),
            models.CheckConstraint(
                condition=Q(approved=False) | ~Q(attribution=""),
                name="md_use_attribution_required",
            ),
        ]


# Explicit extension models are registered in the existing Market Data app.
from .foundation_models import (
    AcquisitionEvent, SpatialLayer, SpatialFeature, GeographyFeature, GeographyRelation, CoveragePolicy, CoverageRule, AddressParcelMatch, AddressParcelCandidate, ParcelTaxGroup, ParcelTaxCandidateKey, ZipCountyCrosswalk, TaxNomenclature, HousingSegment, Instrument, InstrumentSeries
)
