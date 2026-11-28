from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
import tempfile
from threading import Barrier

from django.db import close_old_connections, connection, connections
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings

from apps.market_data.models import (
    DatasetPublication,
    DatasetRelease,
    ImportRun,
    MarketObservation,
    PublicationEvent,
)
from apps.market_data.prepared_import.sync import synchronize
from .helpers import make_fixture
from .import_fixtures import Bundle


class ImporterTransactionTests(TransactionTestCase):
    def test_concurrent_same_bundle_commits_one_release_and_one_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            bundle = Bundle(base / 'imports')
            barrier = Barrier(2)

            def run(_):
                close_old_connections()
                try:
                    barrier.wait(timeout=15)
                    return synchronize(bundle.root, publish=True, trigger='test')
                finally:
                    connections['default'].close()

            with override_settings(MARKET_ARTIFACT_ROOT=base / 'artifacts'):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(run, range(2)))
            self.assertCountEqual(
                [row['outcome'] for row in results], ['PUBLISHED', 'NOOP']
            )
            self.assertEqual(DatasetRelease.objects.count(), 1)
            self.assertEqual(MarketObservation.objects.count(), 1)
            self.assertEqual(DatasetPublication.objects.count(), 1)
            self.assertEqual(PublicationEvent.objects.count(), 1)
            self.assertEqual(ImportRun.objects.count(), 2)

    def test_precision_migration_preserves_existing_values_and_refuses_lossy_reverse(
        self,
    ):
        self.assertTrue(connection.settings_dict['NAME'].startswith('test_'))
        _, _, _, _, series, release = make_fixture()
        old = [('market_data', '0002_integrity_guards')]
        latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            executor = MigrationExecutor(connection)
            executor.migrate(old)
            historical = executor.loader.project_state(old).apps
            historical.get_model('market_data', 'MarketObservation').objects.create(
                release_id=release.pk,
                series_id=series.pk,
                reference_date='2024-01-01',
                value=Decimal('123.12345678'),
            )
            MigrationExecutor(connection).migrate(latest)
            self.assertEqual(
                MarketObservation.objects.get().value, Decimal('123.12345678')
            )
            MarketObservation.objects.create(
                release=release,
                series=series,
                reference_date='2024-02-01',
                value=Decimal('123.1234567890123'),
            )
            with self.assertRaises(IrreversibleError):
                MigrationExecutor(connection).migrate(old)
            self.assertEqual(
                MarketObservation.objects.get(reference_date='2024-02-01').value,
                Decimal('123.1234567890123'),
            )
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT numeric_scale FROM information_schema.columns WHERE table_name = 'market_data_marketobservation' AND column_name = 'value'"
                )
                self.assertEqual(cursor.fetchone(), (18,))
        finally:
            MigrationExecutor(connection).migrate(latest)
