from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.apps import apps
from django.db import IntegrityError, close_old_connections, connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone

from apps.market_data.models import DatasetPublication, DatasetRelease, MarketDataset, PublicationEvent
from .helpers import digest, make_fixture, make_release, publish_for_test, validate_release


class PostgreSQLSchemaTests(TransactionTestCase):
    def test_migrated_tables_constraints_indexes_and_numeric_type(self):
        self.assertEqual(connection.vendor, 'postgresql')
        expected_indexes = {
            'series_metric_geo_idx', 'release_dataset_seen_idx', 'observation_series_date_idx',
            'import_dataset_started_idx', 'issue_run_severity_idx', 'event_dataset_time_idx',
            'md_use_release_latest',
        }
        with connection.cursor() as cursor:
            tables = set(connection.introspection.table_names(cursor))
            models = list(apps.get_app_config('market_data').get_models())
            self.assertEqual(len(models), 30)
            constraints = {}
            for model in models:
                self.assertIn(model._meta.db_table, tables)
                found = connection.introspection.get_constraints(cursor, model._meta.db_table)
                constraints.update(found)
                for constraint in model._meta.constraints:
                    self.assertIn(constraint.name, found)
            self.assertTrue(expected_indexes <= constraints.keys())
            cursor.execute("""SELECT numeric_precision, numeric_scale FROM information_schema.columns
                              WHERE table_name = 'market_data_marketobservation' AND column_name = 'value'""")
            self.assertEqual(cursor.fetchone(), (34, 18))
            cursor.execute("""SELECT tgname, tgdeferrable, tginitdeferred FROM pg_trigger
                              WHERE tgname IN ('md_publication_history_consistent', 'md_event_pointer_consistent')""")
            self.assertEqual(set(cursor.fetchall()), {
                ('md_publication_history_consistent', True, True),
                ('md_event_pointer_consistent', True, True),
            })

    def test_guard_migration_reverse_and_reapply_preserves_existing_rows(self):
        # Only Django's isolated test database is modified; never the application DB.
        self.assertTrue(connection.settings_dict['NAME'].startswith('test_'))
        target = [('market_data', '0001_initial')]
        executor = MigrationExecutor(connection)
        final_targets = executor.loader.graph.leaf_nodes()
        executor.migrate(target)
        historical = executor.loader.project_state(target).apps
        source = historical.get_model('market_data', 'DataSource').objects.create(
            code='test_migration_source', name='Migration fixture',
            homepage_url='https://example.com', access_method='local')
        dataset = historical.get_model('market_data', 'MarketDataset').objects.create(
            source=source, code='test_migration_dataset', name='Migration fixture')
        release = historical.get_model('market_data', 'DatasetRelease').objects.create(
            dataset=dataset, release_fingerprint=digest('migration-fixture'),
            contract_version='northstar-prepared-data/v1', preparation_version='test-migration')
        try:
            executor = MigrationExecutor(connection)
            executor.migrate(final_targets)
            self.assertTrue(DatasetRelease.objects.filter(pk=release.pk).exists())
            with self.assertRaises(IntegrityError), transaction.atomic():
                DatasetRelease.objects.filter(pk=release.pk).update(release_fingerprint=digest('cannot-reidentify'))
            executor = MigrationExecutor(connection)
            self.assertEqual(executor.migration_plan(executor.loader.graph.leaf_nodes()), [])
        finally:
            MigrationExecutor(connection).migrate(final_targets)

    def test_commit_rejects_pointer_without_history_event(self):
        _, dataset, _, _, _, release = make_fixture()
        validate_release(release)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DatasetPublication.objects.create(dataset=dataset, active_release=release)
        self.assertFalse(DatasetPublication.objects.exists())
        self.assertFalse(PublicationEvent.objects.exists())

    def test_concurrent_first_publication_locks_existing_dataset_parent(self):
        _, dataset, _, _, _, release = make_fixture()
        validate_release(release)
        other = validate_release(make_release(dataset, 'concurrent-release'))
        barrier = Barrier(2)

        def publish(release_id):
            close_old_connections()
            try:
                barrier.wait(timeout=15)
                candidate = DatasetRelease.objects.get(pk=release_id)
                event = publish_for_test(candidate)
                return event.pk
            finally:
                connections['default'].close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(publish, [release.pk, other.pk]))
        self.assertEqual(len(set(results)), 2)
        self.assertEqual(DatasetPublication.objects.count(), 1)
        events = list(PublicationEvent.objects.order_by('id'))
        self.assertEqual(len(events), 2)
        self.assertIsNone(events[0].previous_release_id)
        self.assertEqual(events[1].previous_release_id, events[0].new_release_id)
        self.assertEqual(DatasetPublication.objects.get(dataset=dataset).active_release_id, events[1].new_release_id)

    def test_one_dataset_cannot_publish_another_datasets_release_at_commit(self):
        source, dataset, _, _, _, release = make_fixture()
        validate_release(release)
        other = MarketDataset.objects.create(source=source, code='other', name='Synthetic other')
        with self.assertRaises(IntegrityError), transaction.atomic():
            DatasetPublication.objects.bulk_create([
                DatasetPublication(dataset=other, active_release=release, activated_at=timezone.now())])
        self.assertFalse(DatasetPublication.objects.exists())
