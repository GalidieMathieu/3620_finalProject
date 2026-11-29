from datetime import timedelta
from decimal import Decimal

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import PROTECT
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from apps.market_data.models import (
    DataArtifact, DataSource, DatasetPublication, DatasetRelease, Geography, ImportRun,
    MarketDataset, MarketMetric, MarketObservation, MarketSeries, PublicationEvent,
    ReleaseArtifact, ValidationIssue,
)
from apps.market_data.validators import validate_metadata
from .helpers import (
    add_artifact, assert_deferred_constraints, digest, make_fixture,
    make_observation, make_release, publish_for_test, validate_release,
)


class MarketDataTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.source, cls.dataset, cls.geography, cls.metric, cls.series, cls.release = make_fixture()

    def reject_sql(self, action, error=IntegrityError):
        with self.assertRaises(error):
            with transaction.atomic():
                action()
                assert_deferred_constraints()

    def raw_observation(self, **overrides):
        values = dict(release_id=self.release.pk, series_id=self.series.pk,
                      reference_date='2025-01-01', value='10', validation_status='valid', observation_metadata='{}')
        values.update(overrides)
        fields = ', '.join(values)
        placeholders = ', '.join(['%s'] * len(values))
        with connection.cursor() as cursor:
            cursor.execute(f'INSERT INTO market_data_marketobservation ({fields}) VALUES ({placeholders})', list(values.values()))

    def make_run(self, **overrides):
        values = dict(dataset=self.dataset, release=self.release, trigger='test',
                      contract_version='northstar-prepared-data/v1', preparation_version='test-v1')
        values.update(overrides)
        return ImportRun.objects.create(**values)



class SchemaTests(MarketDataTestCase):
    def test_existing_thirteen_entities_preserved_with_foundation_extensions(self):
        expected = {DataSource, MarketDataset, Geography, MarketMetric, MarketSeries, DataArtifact,
                    DatasetRelease, ReleaseArtifact, MarketObservation, ImportRun, ValidationIssue,
                    DatasetPublication, PublicationEvent}
        actual = set(apps.get_app_config('market_data').get_models())
        self.assertTrue(expected <= actual)
        self.assertEqual({model.__name__ for model in actual - expected}, {
            'AcquisitionEvent', 'AddressParcelCandidate', 'AddressParcelMatch', 'CoveragePolicy',
            'CoverageRule', 'GeographyFeature', 'GeographyRelation', 'HousingSegment', 'Instrument',
            'InstrumentSeries', 'ParcelTaxCandidateKey', 'ParcelTaxGroup', 'ReleaseUseDecision', 'SpatialFeature',
            'SpatialLayer', 'TaxNomenclature', 'ZipCountyCrosswalk',
        })
        for model in expected:
            for field in model._meta.fields:
                if field.is_relation:
                    self.assertIs(field.remote_field.on_delete, PROTECT)

    def test_all_models_can_be_created_with_provenance(self):
        observation = make_observation(self.release, self.series, observation_metadata={
            'survey_vintage': 'test-2025', 'margin_of_error_90': '2.5', 'suppressed_periods': ['2024-12']})
        add_artifact(self.release, 'source_input', 'raw_source')
        run = self.make_run(rows_examined=2, observations_valid=1, observations_missing=1)
        issue = ValidationIssue.objects.create(run=run, severity='warning', code='TEST_MISSING',
                                                series=self.series, message='Synthetic missing period; no zero row')
        validate_release(self.release)
        event = publish_for_test(self.release, run=run)
        self.assertEqual(observation.series.metric.unit, 'USD')
        self.assertEqual(issue.run.release, self.release)
        self.assertEqual(event.new_release, self.dataset.publication.active_release)
        self.assertEqual(self.release.artifact_links.count(), 3)
        self.assertIsNone(self.release.source_published_at)
        self.assertEqual(MarketObservation.objects.count(), 1)

    def test_source_and_metric_codes_are_unique_in_database(self):
        self.reject_sql(lambda: DataSource.objects.bulk_create([DataSource(code=self.source.code, name='Duplicate', homepage_url='https://example.com', access_method='local')]))
        self.reject_sql(lambda: MarketMetric.objects.bulk_create([MarketMetric(code=self.metric.code, name='Duplicate', definition='Test', unit='USD', measurement_type='level')]))

    def test_foreign_key_deletion_protection_in_models_and_postgresql(self):
        make_observation(self.release, self.series)
        for obj in (self.source, self.dataset, self.geography, self.metric, self.series):
            with self.subTest(model=type(obj).__name__):
                with self.assertRaises(ProtectedError):
                    obj.delete()
                def raw_delete():
                    with connection.cursor() as cursor:
                        cursor.execute(f'DELETE FROM {obj._meta.db_table} WHERE id = %s', [obj.pk])
                self.reject_sql(raw_delete)

    def test_dataset_code_unique_per_source(self):
        duplicate = MarketDataset(source=self.source, code=self.dataset.code, name='Duplicate')
        with self.assertRaises(ValidationError):
            duplicate.save()
        self.reject_sql(lambda: MarketDataset.objects.bulk_create([duplicate]))
        other = DataSource.objects.create(code='other', name='Other', homepage_url='https://example.com', access_method='local')
        self.assertIsNotNone(MarketDataset.objects.create(source=other, code=self.dataset.code, name='Other').pk)

    def test_geographic_identity_keeps_namespace_boundary_and_level(self):
        values = dict(namespace=self.geography.namespace, external_code=self.geography.external_code,
                      boundary_version=self.geography.boundary_version, name='Duplicate', level='city')
        self.reject_sql(lambda: Geography.objects.bulk_create([Geography(**values)]))
        Geography.objects.create(**(values | {'boundary_version': 'test-v2'}))
        Geography.objects.create(**(values | {'namespace': 'census_zcta', 'level': 'zcta'}))
        Geography.objects.create(**(values | {'namespace': 'postal_zip', 'level': 'zip'}))
        self.assertEqual(Geography.objects.count(), 4)
        self.assertFalse(self.geography.metadata['address_eligible'])
        self.assertEqual(set(Geography.Level.values), {'metro', 'county', 'city', 'zip', 'zcta', 'tax_area', 'state', 'nation'})

    def test_series_unique_by_source_key_and_semantic_identity(self):
        fields = {field: getattr(self.series, field) for field in MarketSeries.immutable_fields}
        self.reject_sql(lambda: MarketSeries.objects.bulk_create([MarketSeries(**fields)]))
        fields['source_series_key'] = 'different-key-same-series'
        self.reject_sql(lambda: MarketSeries.objects.bulk_create([MarketSeries(**fields)]))
        fields['segment_code'] = 'different-source-segment'
        self.assertIsNotNone(MarketSeries.objects.create(**fields).pk)

    def test_required_series_identity_dimensions_and_choices(self):
        for field in ('segment_code', 'seasonal_adjustment', 'methodology_code', 'source_series_key'):
            with self.subTest(field=field):
                self.reject_sql(lambda: MarketSeries.objects.filter(pk=self.series.pk).update(**{field: ''}))
        self.reject_sql(lambda: MarketSeries.objects.filter(pk=self.series.pk).update(frequency='daily'))
        self.reject_sql(lambda: Geography.objects.filter(pk=self.geography.pk).update(level='neighborhood'))

    def test_release_fingerprint_unique_per_dataset(self):
        candidate = DatasetRelease(dataset=self.dataset, release_fingerprint=self.release.release_fingerprint,
                                   contract_version=self.release.contract_version, preparation_version='changed-code')
        with self.assertRaises(ValidationError):
            candidate.save()
        self.reject_sql(lambda: DatasetRelease.objects.bulk_create([candidate]))
        other = MarketDataset.objects.create(source=self.source, code='other', name='Other')
        candidate.dataset = other
        candidate.save()
        self.assertEqual(DatasetRelease.objects.count(), 2)
        self.assertNotEqual(make_release(self.dataset, 'changed-preparation-fingerprint').release_fingerprint, self.release.release_fingerprint)

    def test_hashes_and_versions_validate(self):
        for value in ('a' * 63, 'A' * 64, 'not-a-hash'):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    DatasetRelease(dataset=self.dataset, release_fingerprint=value,
                        contract_version='northstar-prepared-data/v1', preparation_version='test').full_clean()
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=self.release.pk).update(release_fingerprint='A' * 64))
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=self.release.pk).update(preparation_version=''))

    def test_observations_are_unique_per_release_series_date(self):
        make_observation(self.release, self.series)
        with self.assertRaises(ValidationError):
            make_observation(self.release, self.series)
        self.reject_sql(self.raw_observation)
        newer = make_release(self.dataset, 'new-version')
        make_observation(newer, self.series)
        self.assertEqual(MarketObservation.objects.count(), 2)

    def test_numeric_storage_preserves_decimal_precision(self):
        expected = Decimal('1234567890123456.12345678')
        observation = make_observation(self.release, self.series, value=expected)
        observation.refresh_from_db()
        self.assertEqual(observation.value, expected)
        self.assertIsInstance(observation.value, Decimal)

    def test_nonfinite_and_missing_values_rejected_by_models(self):
        for value in ('NaN', 'sNaN', 'Infinity', '-Infinity', None):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                make_observation(self.release, self.series, value=value)

    def test_postgresql_rejects_nonfinite_and_overprecision_values(self):
        for value in ('NaN', 'Infinity', '-Infinity', '10000000000000000', None):
            with self.subTest(value=value):
                self.reject_sql(lambda: self.raw_observation(value=value), DatabaseError)

    def test_period_order_and_calendar_dates(self):
        with self.assertRaises(ValidationError):
            make_observation(self.release, self.series, period_start='2025-02-01', period_end='2025-01-01')
        self.reject_sql(lambda: self.raw_observation(period_start='2025-02-01', period_end='2025-01-01'))
        with self.assertRaises(ValidationError):
            make_observation(self.release, self.series, reference_date='2025-02-30')
        self.reject_sql(lambda: self.raw_observation(reference_date='2025-02-30'), DatabaseError)
        make_observation(self.release, self.series, period_start='2024-12-30', period_end=None)

    def test_zero_is_allowed_only_as_an_explicit_finite_source_value(self):
        observation = make_observation(self.release, self.series, value='0')
        self.assertEqual(observation.value, 0)
        self.assertIsNone(observation.period_start)

    def test_nonnegative_counters_and_source_row_numbers(self):
        run = self.make_run()
        for field in ('rows_examined', 'observations_valid', 'observations_missing', 'observations_rejected'):
            with self.subTest(field=field):
                self.reject_sql(lambda: ImportRun.objects.filter(pk=run.pk).update(**{field: -1}))
        self.reject_sql(lambda: self.raw_observation(source_row_number=0))
        self.reject_sql(lambda: self.raw_observation(source_row_number=-1))

    def test_import_time_order(self):
        run = self.make_run()
        self.reject_sql(lambda: ImportRun.objects.filter(pk=run.pk).update(finished_at=run.started_at - timedelta(seconds=1)))

    def test_observation_cross_dataset_guards(self):
        other = MarketDataset.objects.create(source=self.source, code='other', name='Other')
        release = make_release(other, 'other-release')
        with self.assertRaises(ValidationError):
            make_observation(release, self.series)
        self.reject_sql(lambda: self.raw_observation(release_id=release.pk))

    def test_missing_foreign_keys_are_rejected(self):
        self.reject_sql(lambda: self.raw_observation(series_id=987654321))
        self.reject_sql(lambda: self.raw_observation(release_id=987654321))

    def test_run_and_issue_cross_dataset_guards(self):
        other = MarketDataset.objects.create(source=self.source, code='other', name='Other')
        foreign_release = make_release(other, 'other-release')
        with self.assertRaises(ValidationError):
            self.make_run(release=foreign_release)
        run = self.make_run()
        self.reject_sql(lambda: ImportRun.objects.filter(pk=run.pk).update(release=foreign_release))
        foreign_run = self.make_run(dataset=other, release=foreign_release)
        issue = ValidationIssue(run=foreign_run, series=self.series, severity='error', code='TEST', message='Test')
        with self.assertRaises(ValidationError):
            issue.save()
        self.reject_sql(lambda: ValidationIssue.objects.bulk_create([issue]))

    def test_metadata_is_object_bounded_and_keeps_source_fields(self):
        for metadata in ([], {'x': 'a' * 17000}, {'api_key': 'not-a-real-key'}, {'x': float('nan')}):
            with self.subTest(metadata_type=type(metadata).__name__), self.assertRaises(ValidationError):
                validate_metadata(metadata)
        self.reject_sql(lambda: self.raw_observation(observation_metadata='[]'))
        self.reject_sql(lambda: self.raw_observation(observation_metadata='{"x":"' + ('a' * 17000) + '"}'))
        observation = make_observation(self.release, self.series, observation_metadata={'survey_vintage': '2025', 'moe_90': '12.3'})
        observation.refresh_from_db()
        self.assertEqual(observation.observation_metadata, {'survey_vintage': '2025', 'moe_90': '12.3'})

    def test_artifact_deduplication_and_private_paths(self):
        link = add_artifact(self.release, 'source_input', 'raw_source')
        artifact = link.artifact
        duplicate = DataArtifact(sha256=artifact.sha256, storage_path='sha256/duplicate', kind='raw_source',
                                 content_type='text/csv', size_bytes=0, original_filename='test.csv')
        self.reject_sql(lambda: DataArtifact.objects.bulk_create([duplicate]))
        for path in ('/tmp/file', '../file', 'dir/../file', 'dir/./file', 'C:/file', 'dir' + chr(92) + 'file', 'dir//file', 'dir/'):
            with self.subTest(path=path):
                candidate = DataArtifact(sha256=digest(path), storage_path=path, kind='prepared',
                                         content_type='text/csv', size_bytes=1, original_filename='test.csv')
                with self.assertRaises(ValidationError):
                    candidate.full_clean()
                self.reject_sql(lambda: DataArtifact.objects.bulk_create([candidate]))

    def test_unreferenced_artifacts_remain_immutable(self):
        artifact = DataArtifact.objects.create(sha256=digest('unreferenced-artifact'), storage_path='sha256/test-only',
                                               kind='raw_source', content_type='text/csv', size_bytes=0, original_filename='test.csv')
        self.reject_sql(lambda: DataArtifact.objects.filter(pk=artifact.pk).delete())
        self.reject_sql(lambda: DataArtifact.objects.filter(pk=artifact.pk).update(size_bytes=1))

    def test_multi_artifact_role_and_position_constraints(self):
        first = add_artifact(self.release, 'source_input', 'raw_source', 0)
        add_artifact(self.release, 'source_input', 'raw_source', 1)
        self.assertEqual(self.release.artifact_links.count(), 2)
        self.reject_sql(lambda: ReleaseArtifact.objects.bulk_create([
            ReleaseArtifact(release=self.release, artifact=first.artifact, role='source_input', position=2)]))
        other = make_release(self.dataset, 'other-release')
        link = add_artifact(other, 'source_input', 'raw_source')
        self.reject_sql(lambda: ReleaseArtifact.objects.bulk_create([
            ReleaseArtifact(release=self.release, artifact=link.artifact, role='source_input', position=0)]))
        self.reject_sql(lambda: ReleaseArtifact.objects.filter(pk=first.pk).update(position=-1))

    def test_validation_requires_matching_prepared_and_manifest_artifacts(self):
        self.release.validation_state = 'validated'
        self.release.validated_at = timezone.now()
        with self.assertRaises(ValidationError):
            self.release.save()
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=self.release.pk).update(validation_state='validated', validated_at=timezone.now()))
        raw = add_artifact(self.release, 'source_input', 'raw_source')
        self.reject_sql(lambda: ReleaseArtifact.objects.filter(pk=raw.pk).update(role='manifest'))
        self.release.refresh_from_db()
        validate_release(self.release)
        self.assertEqual(self.release.validation_state, 'validated')

    def test_validation_requires_timestamp(self):
        add_artifact(self.release, 'manifest', 'manifest')
        add_artifact(self.release, 'prepared_observations', 'prepared')
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=self.release.pk).update(validation_state='validated'))

    def test_identity_changes_do_not_reinterpret_historical_data(self):
        observation = make_observation(self.release, self.series)
        cases = [(self.source, {'code': 'changed'}), (self.dataset, {'source_id': 999}),
                 (self.geography, {'boundary_version': 'new'}), (self.metric, {'unit': 'percent'}),
                 (self.series, {'dataset_id': 999}), (self.release, {'contract_version': 'v2'})]
        for obj, values in cases:
            with self.subTest(model=type(obj).__name__):
                self.reject_sql(lambda: type(obj).objects.filter(pk=obj.pk).update(**values))
        observation.refresh_from_db()
        self.assertEqual(observation.series.metric.unit, 'USD')

    def test_provenance_artifacts_and_release_records_cannot_be_deleted(self):
        artifact = add_artifact(self.release, 'source_input', 'raw_source').artifact
        self.reject_sql(lambda: DataArtifact.objects.filter(pk=artifact.pk).update(original_filename='changed'))
        with self.assertRaises(ProtectedError):
            artifact.delete()
        standalone = make_release(self.dataset, 'standalone')
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=standalone.pk).delete())
        with self.assertRaises(ProtectedError):
            self.source.delete()
        with self.assertRaises(ProtectedError):
            self.geography.delete()


class PublicationTests(MarketDataTestCase):
    def test_one_active_publication_with_retained_history_and_rollback(self):
        observation = make_observation(self.release, self.series)
        validate_release(self.release)
        first = publish_for_test(self.release)
        newer = validate_release(make_release(self.dataset, 'v2'))
        second = publish_for_test(newer, event_first=True)
        rollback = publish_for_test(self.release, reason='rollback')
        self.assertEqual(DatasetPublication.objects.count(), 1)
        self.assertEqual(PublicationEvent.objects.count(), 3)
        self.assertEqual(second.previous_release, first.new_release)
        self.assertEqual(rollback.previous_release, newer)
        self.assertEqual(DatasetPublication.objects.get(dataset=self.dataset).active_release, self.release)
        self.assertTrue(MarketObservation.objects.filter(pk=observation.pk).exists())

    def test_pending_and_rejected_candidates_cannot_displace_publication(self):
        validate_release(self.release)
        publish_for_test(self.release)
        candidate = make_release(self.dataset, 'test-incomplete-tax-candidate')
        for state in ('pending', 'rejected'):
            if state == 'rejected':
                candidate.validation_state = state
                candidate.save()
            with self.subTest(state=state):
                with self.assertRaises(ValidationError):
                    DatasetPublication(dataset=self.dataset, active_release=candidate).full_clean()
                self.reject_sql(lambda: DatasetPublication.objects.filter(dataset=self.dataset).update(active_release=candidate))
        self.assertEqual(DatasetPublication.objects.get(dataset=self.dataset).active_release, self.release)

    def test_cross_dataset_publication_and_event_provenance_rejected(self):
        validate_release(self.release)
        other = MarketDataset.objects.create(source=self.source, code='other', name='Other')
        foreign = validate_release(make_release(other, 'other-release'))
        self.reject_sql(lambda: DatasetPublication.objects.bulk_create([
            DatasetPublication(dataset=self.dataset, active_release=foreign)]))
        with self.assertRaises(ValidationError):
            PublicationEvent(dataset=self.dataset, new_release=foreign, reason='initial').full_clean()
        self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
            PublicationEvent(dataset=self.dataset, new_release=foreign, reason='initial')]))
        foreign_run = self.make_run(dataset=other, release=foreign)
        self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
            PublicationEvent(dataset=self.dataset, new_release=self.release, run=foreign_run, reason='initial')]))

    def test_publication_is_unique_per_dataset(self):
        validate_release(self.release)
        publish_for_test(self.release)
        self.reject_sql(lambda: DatasetPublication.objects.bulk_create([
            DatasetPublication(dataset_id=self.dataset.pk, active_release=self.release)]))

    def test_unvalidated_and_rejected_snapshots_do_not_acquire_history(self):
        for state in ('pending', 'rejected'):
            candidate = make_release(self.dataset, f'candidate-{state}')
            if state == 'rejected':
                candidate.validation_state = state
                candidate.save()
            with self.subTest(state=state):
                self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
                    PublicationEvent(dataset=self.dataset, new_release=candidate, reason='initial')]))
        self.assertFalse(PublicationEvent.objects.exists())

    def test_event_timestamp_must_match_pointer_and_history_cannot_skip(self):
        validate_release(self.release)
        publish_for_test(self.release)
        newer = validate_release(make_release(self.dataset, 'v2'))
        skipped = validate_release(make_release(self.dataset, 'skipped'))
        self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
            PublicationEvent(dataset=self.dataset, previous_release=skipped, new_release=newer, reason='update')]))
        self.reject_sql(lambda: DatasetPublication.objects.filter(dataset=self.dataset).update(activated_at=timezone.now()))

    def test_pointer_and_event_must_commit_together(self):
        validate_release(self.release)
        self.reject_sql(lambda: DatasetPublication.objects.bulk_create([
            DatasetPublication(dataset=self.dataset, active_release=self.release)]))
        self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
            PublicationEvent(dataset=self.dataset, new_release=self.release, reason='initial')]))
        publish_for_test(self.release)
        newer = validate_release(make_release(self.dataset, 'v2'))
        self.reject_sql(lambda: DatasetPublication.objects.filter(dataset=self.dataset).update(active_release=newer))

    def test_failed_atomic_publication_rolls_back_pointer_and_event(self):
        validate_release(self.release)
        publish_for_test(self.release)
        candidate = validate_release(make_release(self.dataset, 'v2'))
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                publish_for_test(candidate)
                raise RuntimeError('synthetic failure before commit')
        self.assertEqual(self.dataset.publication.active_release_id, self.release.pk)
        self.assertEqual(PublicationEvent.objects.count(), 1)

    def test_events_are_append_only_and_history_chain_is_validated(self):
        validate_release(self.release)
        event = publish_for_test(self.release)
        self.reject_sql(lambda: PublicationEvent.objects.filter(pk=event.pk).update(reason='rollback'))
        self.reject_sql(lambda: PublicationEvent.objects.filter(pk=event.pk).delete())
        event.reason = 'rollback'
        with self.assertRaises(ValidationError):
            event.save()
        other = validate_release(make_release(self.dataset, 'v2'))
        self.reject_sql(lambda: PublicationEvent.objects.bulk_create([
            PublicationEvent(dataset=self.dataset, new_release=other, reason='initial')]))
        self.reject_sql(lambda: DatasetPublication.objects.filter(dataset=self.dataset).delete())

    def test_finalized_snapshot_and_old_releases_are_immutable(self):
        observation = make_observation(self.release, self.series)
        validate_release(self.release)
        publish_for_test(self.release)
        newer = validate_release(make_release(self.dataset, 'v2'))
        publish_for_test(newer)
        self.reject_sql(lambda: MarketObservation.objects.filter(pk=observation.pk).update(value=0))
        self.reject_sql(lambda: MarketObservation.objects.filter(pk=observation.pk).delete())
        self.reject_sql(self.raw_observation)
        link = self.release.artifact_links.first()
        self.reject_sql(lambda: ReleaseArtifact.objects.filter(pk=link.pk).delete())
        self.reject_sql(lambda: ReleaseArtifact.objects.filter(pk=link.pk).update(position=2))
        self.reject_sql(lambda: DatasetRelease.objects.filter(pk=self.release.pk).update(validation_state='rejected'))
        with self.assertRaises(ProtectedError):
            self.release.delete()

    def test_publication_run_cannot_be_retargeted(self):
        run = self.make_run()
        validate_release(self.release)
        publish_for_test(self.release, run=run)
        other = make_release(self.dataset, 'v2')
        self.reject_sql(lambda: ImportRun.objects.filter(pk=run.pk).update(release=other))

