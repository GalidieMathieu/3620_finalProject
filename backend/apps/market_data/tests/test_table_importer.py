"""Real transaction/precision/failure tests for the COPY table adapter."""
import csv
import gzip
import hashlib
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import IntegrityError, connection
from django.test import TransactionTestCase
from django.utils import timezone

from apps.market_data.models import DataSource, DataArtifact
from apps.market_data.table_files.importer import ingest_table, insert_supplement
from apps.market_data.table_files.attestation import NULL
from .helpers import make_fixture, digest


class TableCopyTests(TransactionTestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.root=Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.columns=['id','code','name','homepage_url','documentation_url','terms_url','access_method','created_at']
        self.catalog={'tables':[{'name':'market_data_datasource','columns':[{'name':name,'pk':name=='id'} for name in self.columns]}]}

    def file(self, values):
        buffer=StringIO(newline='');writer=csv.writer(buffer);writer.writerow(self.columns);writer.writerows(values)
        path=self.root/'sources.csv.gz';path.write_bytes(gzip.compress(buffer.getvalue().encode(),mtime=0))
        return {'table':'public.market_data_datasource','file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'bytes':path.stat().st_size,'columns':self.columns,'records':len(values)}

    def row(self,ident=11,code='synthetic_source'):
        # Use the real sealed contract token, independently of the adapter constant.
        manifest=Path('/workspace/data/sql_ready/v1/manifest.json')
        token=json.loads(manifest.read_text())['csv']['null']
        return [ident,code,'Synthetic only','',token,token,'local','2025-01-01T00:00:00+00:00']

    def test_duplicate_natural_key_rolls_back_entire_table(self):
        entry=self.file([self.row(),self.row(12)])
        with self.assertRaises(IntegrityError):ingest_table(self.root,entry,self.catalog)
        self.assertFalse(DataSource.objects.exists())

    def test_changed_checksum_is_rejected_before_public_insert(self):
        entry=self.file([self.row()]);entry['sha256']='0'*64
        with self.assertRaises(ValueError):ingest_table(self.root,entry,self.catalog)
        self.assertFalse(DataSource.objects.exists())

    def test_retry_reuses_identical_keys_and_values(self):
        entry=self.file([self.row()])
        self.assertEqual(ingest_table(self.root,entry,self.catalog)['inserted'],1)
        self.assertEqual(ingest_table(self.root,entry,self.catalog)['reused'],1)
        self.assertEqual(DataSource.objects.count(),1)
        self.assertIsNone(DataSource.objects.get().documentation_url)
        self.assertEqual(DataSource.objects.get().homepage_url,'')

    def test_conflicting_existing_value_is_not_silently_ignored(self):
        entry=self.file([self.row()]);ingest_table(self.root,entry,self.catalog)
        DataSource.objects.update(name='Deliberate test conflict')
        with self.assertRaises(ValueError):ingest_table(self.root,entry,self.catalog)
        self.assertEqual(DataSource.objects.get().name,'Deliberate test conflict')

    def test_multiple_copy_statements_preserve_multiline_csv_and_retry(self):
        values = [self.row(11,'a'), self.row(12,'b'), self.row(13,'c')]
        values[0][2] = 'Synthetic "quoted"\nsource name'
        entry = self.file(values)
        with patch.dict('os.environ', {'NORTHSTAR_IMPORT_BATCH_ROWS':'1'}):
            self.assertEqual(ingest_table(self.root,entry,self.catalog)['inserted'],3)
            self.assertEqual(ingest_table(self.root,entry,self.catalog)['reused'],3)
        self.assertEqual(DataSource.objects.get(pk=11).name, values[0][2])

    def test_late_copy_batch_failure_rolls_back_all_earlier_batches(self):
        values = [self.row(11,'a'), self.row(12,'b')]
        values[1][7] = 'not-a-date'
        entry = self.file(values)
        from django.db import DatabaseError
        with patch.dict('os.environ', {'NORTHSTAR_IMPORT_BATCH_ROWS':'1'}):
            with self.assertRaises(DatabaseError):
                ingest_table(self.root,entry,self.catalog)
        self.assertFalse(DataSource.objects.exists())

    def test_null_primary_key_is_not_skipped_by_bounded_ranges(self):
        entry = self.file([self.row('\\N', 'synthetic_null_key')])
        with self.assertRaisesRegex(ValueError, 'Missing canonical primary key'):
            ingest_table(self.root,entry,self.catalog,batch_threshold=1)
        self.assertFalse(DataSource.objects.exists())

    def test_reconciliation_rejects_conflict_in_later_key_range(self):
        entry = self.file([self.row(11,'a'), self.row(12,'b'), self.row(13,'c')])
        ingest_table(self.root,entry,self.catalog)
        DataSource.objects.filter(pk=13).update(name='Synthetic late-range conflict')
        with patch.dict('os.environ', {'NORTHSTAR_IMPORT_BATCH_ROWS':'1'}):
            with self.assertRaisesRegex(ValueError, 'Existing rows differ'):
                ingest_table(self.root,entry,self.catalog)
        self.assertEqual(DataSource.objects.get(pk=13).name, 'Synthetic late-range conflict')

    def test_bulk_path_rebuilds_secondary_index_and_keeps_unique_constraints(self):
        with connection.cursor() as cursor:
            cursor.execute('CREATE INDEX ns_test_source_lookup ON market_data_datasource(name)')
        try:
            entry=self.file([self.row(11,'a'),self.row(12,'b'),self.row(13,'c')])
            self.assertEqual(ingest_table(self.root,entry,self.catalog,batch_threshold=2)['inserted'],3)
            with connection.cursor() as cursor:
                cursor.execute("SELECT count(*) FROM pg_indexes WHERE indexname='ns_test_source_lookup'")
                self.assertEqual(cursor.fetchone()[0],1)
        finally:
            with connection.cursor() as cursor:cursor.execute('DROP INDEX IF EXISTS ns_test_source_lookup')

    def test_adapter_artifact_first_receipt_is_current_and_immutable_on_retry(self):
        *_,release=make_fixture()
        artifact={'id':'9001','sha256':digest('synthetic-adapter-manifest'),'storage_path':'test/adapter-manifest.json',
            'kind':'manifest','content_type':'application/json','size_bytes':'123','original_filename':'synthetic-only.json',
            'source_url':NULL,'first_seen_at':'2020-01-01T00:00:00+00:00','retrieved_at':NULL,'metadata':'{}'}
        link={'id':'9002','release_id':str(release.pk),'artifact_id':'9001','role':'manifest','position':'0'}
        before=timezone.now();insert_supplement([artifact],[link])
        first=DataArtifact.objects.get(pk=9001).first_seen_at
        self.assertGreaterEqual(first,before)
        insert_supplement([artifact],[link])
        self.assertEqual(DataArtifact.objects.get(pk=9001).first_seen_at,first)
