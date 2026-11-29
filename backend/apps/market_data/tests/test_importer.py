import copy
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from django.core.management import call_command
from django.db import transaction
from django.test import TestCase, override_settings

from apps.market_data.models import (
    DataArtifact,
    DataSource,
    DatasetPublication,
    DatasetRelease,
    Geography,
    ImportRun,
    MarketDataset,
    MarketMetric,
    MarketObservation,
    PublicationEvent,
    ValidationIssue,
)
from apps.market_data.prepared_import.manifest import fingerprint
from apps.market_data.prepared_import.readers import exact_decimal
from apps.market_data.prepared_import.errors import ImportRejected
from apps.market_data.prepared_import.sync import synchronize
from apps.market_data.services.publication import publish_release
from .import_fixtures import Bundle, digest


class ImporterTests(TestCase):
    def test_product_staging_preserves_the_restricted_catalog(self):
        source = DataSource.objects.create(code='fred', name='FRED', access_method='local')
        code = 'fred_mortgage30us'
        restriction = {'file_export_only': True, 'publication_approved': False}
        research = MarketDataset.objects.create(
            source=source, code=code, name=code, configuration=restriction,
        )
        artifact = DataArtifact.objects.create(
            sha256='c' * 64, storage_path='sha256/native-dictionary', kind='prepared',
            content_type='application/json', size_bytes=100, original_filename='definitions.json',
        )
        metric = MarketMetric.objects.create(
            code='pmms_30y_fixed_rate_percent', name='Recorded native metric',
            definition='Synthetic canonical definition', unit='percent_not_fraction',
            measurement_type='source_defined', metadata={'native_definition_artifact': artifact.sha256},
        )
        outcome = synchronize(self.bundle.root, dataset_code=code, product_candidate=True)
        self.assertEqual(outcome['outcome'], 'STAGED')
        candidate = DatasetRelease.objects.get(dataset__code=f'product_{code}')
        self.assertEqual(candidate.dataset.configuration['provider_dataset_code'], code)
        with self.assertRaises(ImportRejected):
            publish_release(candidate)
        research.refresh_from_db()
        self.assertEqual(research.configuration, restriction)
        self.assertFalse(DatasetPublication.objects.exists())
        self.assertEqual(candidate.observations.get().series.metric_id, metric.pk)
        rejected = synchronize(self.bundle.root, publish=True, dataset_code=code, product_candidate=True)
        self.assertEqual(rejected['code'], 'PRODUCT_STAGING_ONLY')

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.overrides = override_settings(MARKET_ARTIFACT_ROOT=self.base / 'artifacts')
        self.overrides.enable()
        self.addCleanup(self.overrides.disable)
        self.bundle = Bundle(self.base / 'imports')

    def sync(self, **options):
        result = synchronize(self.bundle.root, publish=True, trigger='test', **options)
        # TestCase never commits, so exercise deferred publication guards now.
        from .helpers import assert_deferred_constraints

        assert_deferred_constraints()
        return result

    def assert_rejected(self, code=None):
        result = self.sync()
        self.assertEqual(result['exit_code'], 2, result)
        self.assertEqual(result['outcome'], 'REJECTED', result)
        if code:
            self.assertEqual(
                result['datasets'][0]['code'] if result['datasets'] else result['code'],
                code,
            )
        self.assertFalse(DatasetPublication.objects.exists())
        self.assertFalse(MarketObservation.objects.exists())
        return result

    def test_first_import_publishes_exact_values_and_multiple_artifacts(self):
        result = self.sync()
        self.assertEqual(result['outcome'], 'PUBLISHED', result)
        observation = MarketObservation.objects.get()
        self.assertEqual(observation.value, Decimal('6.1234567890123'))
        self.assertEqual(
            observation.observation_metadata,
            json.loads(
                self.bundle.rows['fred_mortgage30us'][0]['observation_metadata_json']
            ),
        )
        self.assertEqual(observation.release.artifact_links.count(), 5)
        self.assertEqual(PublicationEvent.objects.count(), 1)
        for artifact in DataArtifact.objects.all():
            path = self.base / 'artifacts' / artifact.storage_path
            self.assertTrue(path.exists())
            self.assertEqual(digest(path), artifact.sha256)

    def test_identical_import_is_noop_without_new_data_or_events(self):
        self.sync()
        before = (
            DatasetRelease.objects.count(),
            MarketObservation.objects.count(),
            DataArtifact.objects.count(),
            PublicationEvent.objects.count(),
        )
        result = self.sync()
        self.assertEqual(result['outcome'], 'NOOP', result)
        self.assertEqual(
            before,
            (
                DatasetRelease.objects.count(),
                MarketObservation.objects.count(),
                DataArtifact.objects.count(),
                PublicationEvent.objects.count(),
            ),
        )
        self.assertEqual(ImportRun.objects.count(), 2)
        self.assertEqual(ImportRun.objects.latest('id').status, 'noop')

    def test_transport_timestamp_and_paths_do_not_define_release_identity(self):
        self.sync()
        before = fingerprint(self.bundle.entries['fred_mortgage30us'])
        self.bundle.generated_at = '2026-11-11T00:01:00Z'
        self.bundle.write_manifest()
        self.assertEqual(self.sync()['outcome'], 'NOOP')
        descriptor = copy.deepcopy(self.bundle.entries['fred_mortgage30us'])
        descriptor['prepared_file'] = 'renamed.csv'
        self.assertEqual(before, fingerprint(descriptor))
        descriptor['preparation_version'] = 'v2'
        self.assertNotEqual(before, fingerprint(descriptor))

    def test_new_corrected_release_retains_history(self):
        self.sync()
        previous = DatasetPublication.objects.get().active_release
        self.bundle.corrected()
        self.assertEqual(self.sync()['outcome'], 'PUBLISHED')
        current = DatasetPublication.objects.get().active_release
        self.assertNotEqual(current.pk, previous.pk)
        self.assertEqual(previous.observations.get().value, Decimal('6.1234567890123'))
        self.assertEqual(current.observations.get().value, Decimal('7.1234567890123'))
        self.assertEqual(PublicationEvent.objects.count(), 2)
        self.assertEqual(DatasetPublication.objects.count(), 1)

    def test_redelivered_old_bundle_does_not_implicitly_rollback(self):
        old = copy.deepcopy(self.bundle.rows)
        self.sync()
        self.bundle.corrected()
        self.sync()
        current = DatasetPublication.objects.get().active_release_id
        self.bundle.rows = old
        self.bundle.write()
        self.assertEqual(self.sync()['outcome'], 'NOOP')
        self.assertEqual(DatasetPublication.objects.get().active_release_id, current)

    def test_reviewed_rollback_uses_atomic_publication_and_retains_history(self):
        self.sync()
        previous = DatasetPublication.objects.get().active_release
        self.bundle.corrected()
        self.sync()
        self.assertTrue(publish_release(previous, reason='rollback'))
        from .helpers import assert_deferred_constraints

        assert_deferred_constraints()
        self.assertEqual(
            DatasetPublication.objects.get().active_release_id, previous.pk
        )
        self.assertEqual(PublicationEvent.objects.latest('id').reason, 'rollback')
        self.assertEqual(DatasetRelease.objects.count(), 2)
        self.assertEqual(MarketObservation.objects.count(), 2)

    def test_multiple_provider_datasets_share_catalog_without_mixing_observations(self):
        from apps.market_data.models import DataSource
        from apps.market_data.prepared_import.policies import POLICIES

        self.sync()
        other = Bundle(self.base / 'fhfa')
        entry = other.entries.pop('fred_mortgage30us')
        rows = other.rows.pop('fred_mortgage30us')
        quality = other.qualities.pop('fred_mortgage30us')
        code = 'fhfa_all_transactions_metro_nsa_1995q1_100'
        policy = POLICIES[code]
        other.geography.update(
            namespace='fhfa_cbsa',
            code='30860',
            name='Logan research fixture',
            level='metro',
            boundary_version='unknown_source_boundary_version',
            research_only=True,
            market_data_display_eligible=False,
        )
        rows[0].update(
            source_code='fhfa',
            dataset_code=code,
            metric_code=next(iter(policy.metrics)),
            geography_namespace='fhfa_cbsa',
            geography_code='30860',
            geography_name=other.geography['name'],
            geography_level='metro',
            boundary_version=other.geography['boundary_version'],
            reference_date='2024-03-31',
            period_start='2024-01-01',
            period_end='2024-03-31',
            value='123.45',
            unit=next(iter(policy.metrics.values())),
            frequency=policy.frequency,
            segment_code=policy.segment,
            seasonal_adjustment=policy.adjustment,
            methodology_code=policy.methodology,
            observation_metadata_json=json.dumps(
                {'fixture_only': True, 'geography': other.geography}
            ),
        )
        entry.update(source_code='fhfa', dataset_code=code, scope_id=policy.scope)
        other.entries[code], other.rows[code], other.qualities[code] = (
            entry,
            rows,
            quality,
        )
        other.write()
        other.entries[code]['input_artifacts'][0][
            'source_url'
        ] = 'https://www.fhfa.gov/'
        other.write_manifest()
        self.bundle = other
        self.assertEqual(self.sync()['outcome'], 'PUBLISHED')
        self.assertEqual(DataSource.objects.count(), 2)
        self.assertEqual(DatasetPublication.objects.count(), 2)
        self.assertEqual(MarketObservation.objects.count(), 2)
        self.assertTrue(
            Geography.objects.get(namespace='fhfa_cbsa').metadata['research_only']
        )

    def test_stage_without_publish_then_activate_same_release(self):
        staged = synchronize(self.bundle.root, trigger='test')
        self.assertEqual(staged['outcome'], 'STAGED', staged)
        self.assertFalse(DatasetPublication.objects.exists())
        self.assertEqual(
            synchronize(self.bundle.root, trigger='test')['outcome'], 'NOOP'
        )
        self.assertFalse(DatasetPublication.objects.exists())
        self.assertEqual(self.sync()['outcome'], 'PUBLISHED')
        self.assertEqual(DatasetRelease.objects.count(), 1)

    def test_unsafe_or_unsupported_manifest_is_globally_rejected(self):
        for change in ({'contract_version': 'unsupported/v2'}, {'extra': 'unknown'}):
            self.bundle.write_manifest()
            manifest = self.bundle.manifest | change
            (self.bundle.root / 'manifest.json').write_text(json.dumps(manifest))
            self.assert_rejected('MANIFEST_SCHEMA')

    def test_duplicate_json_keys_are_rejected(self):
        (self.bundle.root / 'manifest.json').write_text(
            '{"contract_version":"a","contract_version":"b"}'
        )
        self.assert_rejected('JSON_DUPLICATE_KEY')

    def test_missing_input_is_successful_no_input_without_database_records(self):
        result = synchronize(self.base / 'absent', publish=True)
        self.assertEqual((result['outcome'], result['exit_code']), ('NO_INPUT', 0))
        self.assertFalse(MarketDataset.objects.exists())
        self.assertFalse(ImportRun.objects.exists())

    def test_missing_prepared_file_is_rejected_and_audited(self):
        (
            self.bundle.root / self.bundle.entries['fred_mortgage30us']['prepared_file']
        ).unlink()
        self.assert_rejected('FILE_MISSING')
        self.assertEqual(ImportRun.objects.get().status, 'rejected')
        self.assertEqual(ValidationIssue.objects.get().code, 'FILE_MISSING')

    def test_incorrect_checksum_is_rejected(self):
        self.bundle.entries['fred_mortgage30us']['prepared_sha256'] = '0' * 64
        self.bundle.write_manifest()
        self.assert_rejected('HASH_MISMATCH')

    def test_path_traversal_and_absolute_paths_are_rejected(self):
        for path in (
            '../outside.csv',
            '/absolute.csv',
            'folder/../file.csv',
            'dir' + chr(92) + 'file.csv',
        ):
            self.bundle.entries['fred_mortgage30us']['prepared_file'] = path
            self.bundle.write_manifest()
            self.assert_rejected('UNSAFE_PATH')

    def test_symlink_and_symlink_parent_are_rejected(self):
        outside = self.base / 'outside.csv'
        prepared = (
            self.bundle.root / self.bundle.entries['fred_mortgage30us']['prepared_file']
        )
        outside.write_bytes(prepared.read_bytes())
        prepared.unlink()
        prepared.symlink_to(outside)
        self.assert_rejected('SYMLINK')
        prepared.unlink()
        linked = self.bundle.root / 'linked-parent'
        linked.symlink_to(self.base, target_is_directory=True)
        self.bundle.entries['fred_mortgage30us'][
            'prepared_file'
        ] = 'linked-parent/outside.csv'
        self.bundle.write_manifest()
        self.assert_rejected('SYMLINK')

    def test_prepared_archives_are_not_extracted(self):
        self.bundle.entries['fred_mortgage30us']['prepared_file'] = 'data.zip'
        self.bundle.write_manifest()
        self.assert_rejected('FILE_FORMAT')

    def test_file_and_row_limits_are_enforced(self):
        with override_settings(MARKET_MAX_PREPARED_BYTES=10):
            self.assert_rejected('FILE_LIMIT')
        with override_settings(MARKET_MAX_ROWS=0):
            self.assert_rejected('QUALITY_COUNTS')

    def test_missing_header_and_wrong_order_are_rejected(self):
        self.bundle.columns = self.bundle.columns[1:] + self.bundle.columns[:1]
        self.bundle.write()
        self.assert_rejected('CSV_HEADER')

    def test_invalid_dates_nonfinite_units_frequency_and_metadata(self):
        cases = [
            ('reference_date', '2024-02-30', 'DATE_INVALID'),
            ('value', 'NaN', 'VALUE_INVALID'),
            ('value', 'Infinity', 'VALUE_INVALID'),
            ('value', '', 'VALUE_INVALID'),
            ('value', '1_000', 'VALUE_INVALID'),
            ('value', '101', 'VALUE_RANGE'),
            ('value', '1e-1000000', 'DECIMAL_PRECISION'),
            ('unit', 'usd_home_value', 'METRIC_UNIT'),
            ('frequency', 'monthly', 'SERIES_DEFINITION'),
            ('methodology_code', 'invented', 'SERIES_DEFINITION'),
            ('observation_metadata_json', '{bad json', 'JSON_INVALID'),
            ('observation_metadata_json', '[]', 'METADATA_INVALID'),
            (
                'observation_metadata_json',
                '{"api_key":"do-not-retain"}',
                'METADATA_INVALID',
            ),
            ('period_start', '2024-01-01', 'PERIOD_DEFINITION'),
        ]
        original = self.bundle.rows['fred_mortgage30us'][0].copy()
        for field, value, code in cases:
            with self.subTest(field=field, value=value):
                self.bundle.rows['fred_mortgage30us'][0] = original | {field: value}
                self.bundle.write()
                self.assert_rejected(code)

    def test_duplicate_observations_rejected(self):
        self.bundle.rows['fred_mortgage30us'] *= 2
        self.bundle.write()
        self.assert_rejected('OBSERVATION_DUPLICATE')

    def test_unknown_geography_and_wrong_dataset_rejected(self):
        self.bundle.rows['fred_mortgage30us'][0]['geography_code'] = 'UNKNOWN'
        self.bundle.write()
        self.assert_rejected('GEOGRAPHY_UNKNOWN')
        self.bundle.rows['fred_mortgage30us'][0]['geography_code'] = 'US'
        self.bundle.rows['fred_mortgage30us'][0]['dataset_code'] = 'fred_cpiaucsl'
        self.bundle.write()
        self.assert_rejected('DATASET_IDENTITY')

    def test_quality_expected_count_and_publication_gate_rejected(self):
        self.bundle.qualities['fred_mortgage30us'][
            'publishable_contract_candidate'
        ] = False
        self.bundle.write()
        self.assert_rejected('QUALITY_GATE')
        self.bundle.qualities['fred_mortgage30us'][
            'publishable_contract_candidate'
        ] = True
        self.bundle.write()
        self.bundle.entries['fred_mortgage30us']['expected_observations'] = 2
        self.bundle.write_manifest()
        self.assert_rejected('QUALITY_COUNTS')

    def test_partial_snapshot_rejected(self):
        self.bundle.entries['fred_mortgage30us']['snapshot_type'] = 'partial'
        self.bundle.write_manifest()
        self.assert_rejected('MANIFEST_SCHEMA')

    def test_input_artifact_corruption_is_rejected(self):
        self.bundle.entries['fred_mortgage30us']['input_artifacts'][0]['sha256'] = (
            '0' * 64
        )
        self.bundle.write_manifest()
        self.assert_rejected('HASH_MISMATCH')

    def test_scope_and_preparation_version_are_required(self):
        self.bundle.entries['fred_mortgage30us']['scope_id'] = 'northstar_local_v2'
        self.bundle.write_manifest()
        self.assert_rejected('DATASET_SCOPE')
        self.bundle.entries['fred_mortgage30us']['scope_id'] = 'national_benchmarks_v1'
        del self.bundle.entries['fred_mortgage30us']['preparation_version']
        self.bundle.write_manifest()
        self.assert_rejected('MANIFEST_SCHEMA')

    def test_bad_preparation_versions_are_rejected_with_durable_audits(self):
        for value in ('   ', 'x' * 161, 'version\nwith-control'):
            with self.subTest(value=value):
                self.bundle.entries['fred_mortgage30us']['preparation_version'] = value
                self.bundle.write_manifest()
                self.assert_rejected('PREPARATION_VERSION')
        self.assertEqual(ImportRun.objects.count(), 3)
        self.assertEqual(ValidationIssue.objects.count(), 3)

    def test_unavailable_artifact_store_reports_failure_without_staging(self):
        with patch(
            'apps.market_data.prepared_import.sync.ArtifactStore',
            side_effect=PermissionError,
        ):
            result = self.sync()
        self.assertEqual((result['outcome'], result['exit_code']), ('FAILED', 1))
        self.assertEqual(result['code'], 'ARTIFACT_STORE_UNAVAILABLE')
        self.assertFalse(DatasetRelease.objects.exists())

    def test_monthly_period_bounds_and_series_aliases_are_rejected(self):
        self.bundle = Bundle(self.base / 'monthly', ('fred_cpiaucsl',))
        self.bundle.rows['fred_cpiaucsl'][0]['period_end'] = '2024-01-30'
        self.bundle.write()
        self.assert_rejected('PERIOD_DEFINITION')
        self.bundle.rows['fred_cpiaucsl'][0]['period_end'] = '2024-01-31'
        alias = self.bundle.rows['fred_cpiaucsl'][0] | {'series_key': 'different-key'}
        self.bundle.rows['fred_cpiaucsl'].append(alias)
        self.bundle.write()
        self.assert_rejected('SERIES_DUPLICATE')

    def test_two_valid_datasets_import_independently(self):
        self.bundle = Bundle(self.base / 'two', ('fred_mortgage30us', 'fred_cpiaucsl'))
        result = self.sync()
        self.assertEqual(
            [row['outcome'] for row in result['datasets']],
            ['PUBLISHED', 'PUBLISHED'],
            result,
        )
        self.assertEqual(MarketObservation.objects.count(), 2)
        self.assertEqual(Geography.objects.count(), 1)

    def test_one_invalid_dataset_does_not_block_another(self):
        self.bundle = Bundle(
            self.base / 'mixed', ('fred_mortgage30us', 'fred_cpiaucsl')
        )
        self.bundle.entries['fred_mortgage30us']['prepared_sha256'] = '0' * 64
        self.bundle.write_manifest()
        result = self.sync()
        self.assertEqual(
            [row['outcome'] for row in result['datasets']],
            ['REJECTED', 'PUBLISHED'],
            result,
        )
        self.assertEqual(MarketObservation.objects.count(), 1)

    def test_blocked_tax_is_audited_without_preventing_valid_import(self):
        self.bundle.extra = [
            {
                'source_code': 'utah_property_tax',
                'dataset_code': 'tax_area_2025',
                'scope_id': 'northstar_local_v2',
                'status': 'blocked',
                'snapshot_type': 'partial',
            }
        ]
        self.bundle.write_manifest()
        result = self.sync()
        self.assertEqual(result['exit_code'], 0, result)
        self.assertEqual(result['datasets'][1]['outcome'], 'REJECTED')
        self.assertTrue(result['datasets'][1]['expected_block'])
        self.assertEqual(MarketObservation.objects.count(), 1)
        self.assertFalse(
            DatasetRelease.objects.filter(dataset__code='tax_area_2025').exists()
        )

    def test_failed_publication_rolls_back_pointer_event_and_preserves_staged_candidate(
        self,
    ):
        self.sync()
        previous = DatasetPublication.objects.get().active_release_id
        self.bundle.corrected()
        with patch(
            'apps.market_data.services.publication.PublicationEvent.objects.create',
            side_effect=RuntimeError('test-only failure'),
        ):
            result = self.sync()
        self.assertEqual(result['outcome'], 'FAILED', result)
        self.assertEqual(DatasetPublication.objects.get().active_release_id, previous)
        self.assertEqual(PublicationEvent.objects.count(), 1)
        self.assertEqual(DatasetRelease.objects.count(), 2)
        self.assertEqual(ImportRun.objects.latest('id').status, 'failed')
        self.assertEqual(self.sync()['outcome'], 'PUBLISHED')
        self.assertEqual(DatasetRelease.objects.count(), 2)

    def test_failed_staging_leaves_no_partial_release_rows(self):
        self.sync()
        self.bundle.corrected()
        with patch(
            'apps.market_data.prepared_import.staging.MarketObservation.objects.bulk_create',
            side_effect=RuntimeError('test-only staging failure'),
        ):
            result = self.sync()
        self.assertEqual(result['outcome'], 'FAILED', result)
        self.assertEqual(DatasetRelease.objects.count(), 1)
        self.assertEqual(MarketObservation.objects.count(), 1)
        self.assertEqual(ImportRun.objects.latest('id').status, 'failed')

    def test_coverage_loss_requires_explicit_review(self):
        row = copy.deepcopy(self.bundle.rows['fred_mortgage30us'][0])
        row['reference_date'] = '2024-01-11'
        self.bundle.rows['fred_mortgage30us'].append(row)
        self.bundle.write()
        self.sync()
        self.bundle.rows['fred_mortgage30us'].pop()
        self.bundle.write()
        result = self.sync()
        self.assertEqual(result['datasets'][0]['code'], 'COVERAGE_REGRESSION', result)
        self.assertEqual(
            DatasetPublication.objects.get().active_release.observations.count(), 2
        )
        self.assertEqual(self.sync(allow_coverage_loss=True)['outcome'], 'PUBLISHED')

    def test_invalid_new_hash_keeps_previous_publication(self):
        self.sync()
        active = DatasetPublication.objects.get().active_release_id
        self.bundle.corrected()
        self.bundle.entries['fred_mortgage30us']['prepared_sha256'] = '0' * 64
        self.bundle.write_manifest()
        self.assertEqual(self.sync()['outcome'], 'REJECTED')
        self.assertEqual(DatasetPublication.objects.get().active_release_id, active)
        self.assertEqual(MarketObservation.objects.count(), 1)

    def test_zero_mortgage_percentage_is_not_missing(self):
        self.bundle.rows['fred_mortgage30us'][0]['value'] = '0'
        self.bundle.write()
        self.assertEqual(self.sync()['outcome'], 'PUBLISHED')
        self.assertEqual(MarketObservation.objects.get().value, Decimal(0))

    def test_source_url_credentials_and_future_timestamps_rejected(self):
        entry = self.bundle.entries['fred_mortgage30us']
        entry['input_artifacts'][0][
            'source_url'
        ] = 'https://user:password@fred.stlouisfed.org/'
        self.bundle.write_manifest()
        self.assert_rejected('SOURCE_URL')
        self.bundle.write()
        entry['retrieved_at'] = '2999-01-01T00:00:00Z'
        self.bundle.write_manifest()
        self.assert_rejected('PROVENANCE_TIME')

    def test_management_commands_emit_json_and_exit_codes(self):
        output = io.StringIO()
        call_command(
            'market_sync_prepared',
            root=str(self.bundle.root),
            publish=True,
            trigger='test',
            stdout=output,
        )
        self.assertEqual(json.loads(output.getvalue())['outcome'], 'PUBLISHED')
        status = io.StringIO()
        call_command('market_status', all=True, stdout=status)
        self.assertEqual(json.loads(status.getvalue())['published_observations'], 1)
        self.bundle.entries['fred_mortgage30us']['prepared_sha256'] = '0' * 64
        self.bundle.write_manifest()
        with self.assertRaises(SystemExit) as error:
            call_command(
                'market_sync_prepared',
                root=str(self.bundle.root),
                publish=True,
                stdout=io.StringIO(),
            )
        self.assertEqual(error.exception.code, 2)

    def test_numeric_edges_are_exact_and_never_underflow(self):
        self.assertEqual(exact_decimal('0e-1000000'), 0)
        self.assertEqual(exact_decimal('0.000000000000000001'), Decimal('1e-18'))
        for text in ('1e-1000000', '1e1000000', '1.1234567890123456789'):
            with self.subTest(text=text), self.assertRaises(ImportRejected):
                exact_decimal(text)
