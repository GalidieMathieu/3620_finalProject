"""Transactional, resumable adapter for the verified canonical table handoff.

Reuses Market Data locks, audit records, immutable release lifecycle and safe
file reads. No acquisition, preparation, publication or private-record writes.
"""
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from psycopg import sql

from ..models import DatasetRelease, ImportRun, MarketDataset, DatasetPublication
from ..prepared_import.artifacts import safe_open, strict_json
from ..prepared_import.sync import dataset_lock
from .attestation import NULL, VERSION, rows, supplemental_links, verify_files
from .contracts import amendment, classify_instrument, sha, require_import_space, import_limits, raw_copy_batches


class TableImportInterrupted(RuntimeError):
    def __init__(self, report):
        self.report = report
        super().__init__('Controlled isolated interruption after committed table')


class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def read(self, size=-1):
        data = self.stream.read(size)
        self.digest.update(data)
        return data


def key_ranges(cursor, stage, pk, batch_rows):
    last = None
    while True:
        lower = sql.SQL('TRUE') if last is None else sql.SQL('s.{} > %s').format(sql.Identifier(pk))
        params = [] if last is None else [last]
        cursor.execute(sql.SQL('SELECT max(k) FROM (SELECT s.{} AS k FROM {} s WHERE {} ORDER BY s.{} LIMIT %s) batch').format(
            sql.Identifier(pk), sql.Identifier(stage), lower, sql.Identifier(pk)), params + [batch_rows])
        end = cursor.fetchone()[0]
        if end is None:
            return
        yield lower + sql.SQL(' AND s.{} <= %s').format(sql.Identifier(pk)), params + [end]
        last = end


def compare(cursor, table, stage, columns, pk, batch_rows=5000):
    """Compare every supplied value, including native EWKB, not just counts."""
    conditions = []
    for column in columns:
        if table == 'market_data_datasetrelease' and column in ('validation_state', 'validation_summary', 'validated_at'):
            continue  # Runtime lifecycle fields are checked separately before reuse.
        left = sql.SQL('s.{}').format(sql.Identifier(column))
        right = sql.SQL('t.{}').format(sql.Identifier(column))
        if column in ('native_geom', 'analysis_geom'):
            left = sql.SQL('ST_AsEWKB({})').format(left)
            right = sql.SQL('ST_AsEWKB({})').format(right)
        conditions.append(sql.SQL('{} IS DISTINCT FROM {}').format(left, right))
    # OFFSET 0 keeps this correlated lookup from being flattened into one wide
    # multi-million-row hash join. Each source PK performs one indexed target
    # lookup; the statement covers only one bounded source range.
    differences = sql.SQL('t.{} IS NULL OR ').format(sql.Identifier(pk)) + sql.SQL(' OR ').join(conditions)
    for bounds, params in key_ranges(cursor, stage, pk, batch_rows):
        cursor.execute(sql.SQL('SELECT count(*) FROM {} s LEFT JOIN LATERAL (SELECT t.* FROM {} t WHERE t.{}=s.{} OFFSET 0) t ON TRUE WHERE ({}) AND ({})').format(
            sql.Identifier(stage), sql.Identifier(table), sql.Identifier(pk), sql.Identifier(pk), bounds, differences), params)
        if cursor.fetchone()[0]:
            raise ValueError('Existing rows differ from canonical values: ' + table)


def ingest_table(root, entry, catalog, batch_threshold=100000):
    """One table transaction: hash while COPYing, compare, insert, reconcile."""
    table = entry['table'].split('.')[1]
    schema = next(t for t in catalog['tables'] if t['name'] == table)
    pk = next(c['name'] for c in schema['columns'] if c['pk'])
    columns = list(entry['columns'])
    stage = 'ns_table_stage'
    batch_rows, work_mem_mb = import_limits()
    with transaction.atomic(), connection.cursor() as cursor, connection.wrap_database_errors:
        cursor.execute("SELECT set_config('work_mem', %s, true)", [f'{work_mem_mb}MB'])
        cursor.execute("SET LOCAL max_parallel_workers_per_gather=0")
        cursor.execute(sql.SQL('CREATE TEMP TABLE {} ON COMMIT DROP AS SELECT {} FROM {} WITH NO DATA').format(
            sql.Identifier(stage), sql.SQL(',').join(map(sql.Identifier, columns)), sql.Identifier(table)))
        statement = sql.SQL('COPY {} ({}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL {})').format(
            sql.Identifier(stage), sql.SQL(',').join(map(sql.Identifier, columns)), sql.Literal(NULL))
        with safe_open(root, entry['file'], entry['bytes']) as compressed:
            tracked = HashReader(compressed)
            with gzip.GzipFile(fileobj=tracked) as stream:
                staged = 0
                next_stage_report = 200000
                for block, count in raw_copy_batches(stream, batch_rows):
                    require_import_space(root, runtime=True)
                    with cursor.cursor.copy(statement) as copy:
                        copy.write(block)
                    staged += count
                    if staged >= next_stage_report:
                        print('Canonical COPY:', table, staged, 'staged', flush=True)
                        next_stage_report = staged + 200000
            if tracked.digest.hexdigest() != entry['sha256']:
                raise ValueError('Canonical bytes changed during COPY: ' + table)
        cursor.execute(sql.SQL('SELECT count(*) FROM {}').format(sql.Identifier(stage)))
        examined = cursor.fetchone()[0]
        if examined != entry['records']:
            raise ValueError('Unexpected canonical row count: ' + table)
        cursor.execute(sql.SQL('SELECT EXISTS(SELECT 1 FROM {} WHERE {} IS NULL)').format(sql.Identifier(stage), sql.Identifier(pk)))
        if cursor.fetchone()[0]:
            raise ValueError('Missing canonical primary key: ' + table)
        cursor.execute(sql.SQL('CREATE UNIQUE INDEX ns_stage_import_key ON {} ({})').format(sql.Identifier(stage),sql.Identifier(pk)))
        if table == 'market_data_instrument':
            cursor.execute(sql.SQL('ALTER TABLE {} ADD identity_kind varchar(40), ADD source_tradable boolean, ADD usage_restriction varchar(30)').format(sql.Identifier(stage)))
            cursor.execute(sql.SQL('SELECT id,namespace,asset_class,definition FROM {}').format(sql.Identifier(stage)))
            source_rows = cursor.fetchall()
            for ident, namespace, asset_class, definition in source_rows:
                values = classify_instrument({'namespace': namespace, 'asset_class': asset_class, 'definition': definition}, amendment(root))
                cursor.execute(sql.SQL('UPDATE {} SET identity_kind=%s,source_tradable=%s,usage_restriction=%s WHERE id=%s').format(sql.Identifier(stage)),
                               [values['identity_kind'], values['source_tradable'], values['usage_restriction'], ident])
            columns += ['identity_kind', 'source_tradable', 'usage_restriction']
        fields = sql.SQL(',').join(map(sql.Identifier, columns))
        cursor.execute(sql.SQL('SELECT EXISTS(SELECT 1 FROM {} LIMIT 1)').format(sql.Identifier(table)))
        fresh = not cursor.fetchone()[0]
        rebuild=[]
        if examined >= batch_threshold and fresh:
            # Only non-constraint lookup/spatial indexes are rebuilt. PK, natural
            # uniqueness, FKs, checks and lifecycle guards remain in force.
            cursor.execute("SELECT n.nspname,c.relname,pg_get_indexdef(c.oid) FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE i.indrelid=%s::regclass AND NOT i.indisunique AND NOT i.indisprimary AND NOT EXISTS(SELECT 1 FROM pg_constraint k WHERE k.conindid=i.indexrelid)",[table])
            rebuild=cursor.fetchall()
            for namespace,name,_ in rebuild:
                cursor.execute(sql.SQL('DROP INDEX {}').format(sql.Identifier(namespace,name)))
        if examined >= batch_threshold:
            # Large writes must check deferred foreign keys per statement. Keeping
            # every pending trigger until the end can exhaust backend memory.
            cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
            insert = sql.SQL('INSERT INTO {} ({}) SELECT {} FROM {} s WHERE ({})')
            missing_key = sql.SQL(' AND NOT EXISTS (SELECT 1 FROM {} t WHERE t.{}=s.{} OFFSET 0)').format(
                sql.Identifier(table), sql.Identifier(pk), sql.Identifier(pk))
            inserted=0
            for bounds, params in key_ranges(cursor, stage, pk, batch_rows):
                require_import_space(root, runtime=True)
                statement = insert.format(sql.Identifier(table), fields, fields, sql.Identifier(stage), bounds)
                # Keep lookups indexed within each range when a retry encounters
                # existing rows. A whole-table anti-join can spill wide geometries.
                cursor.execute(statement if fresh else statement + missing_key, params)
                inserted+=cursor.rowcount
                if inserted and inserted % 200000 == 0:
                    print('Canonical bulk insert:',table,inserted,flush=True)
        else:
            cursor.execute(sql.SQL('INSERT INTO {} ({}) SELECT {} FROM {} s WHERE NOT EXISTS (SELECT 1 FROM {} t WHERE t.{}=s.{})').format(
                sql.Identifier(table), fields, fields, sql.Identifier(stage), sql.Identifier(table), sql.Identifier(pk), sql.Identifier(pk)))
            inserted = cursor.rowcount
        # Exact post-insert comparison occurs before commit. A reused PK with
        # different values fails the entire table transaction, never a blind skip.
        compare(cursor, table, stage, columns, pk, batch_rows)
        cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
        cursor.execute('SET CONSTRAINTS ALL DEFERRED')
        for _,_,definition in rebuild:
            require_import_space(root, runtime=True)
            cursor.execute(definition)
    return {'table': entry['table'], 'examined': examined, 'inserted': inserted,
            'reused': examined - inserted, 'updated': 0, 'rejected': 0, 'skipped': 0,
            'key_value_reconciliation': 'PASS', 'sha256': entry['sha256']}


def insert_supplement(artifacts, links):
    # Tiny supplemental metadata only; source fact tables always use COPY.
    from ..models import DataArtifact, ReleaseArtifact
    from django.utils.dateparse import parse_datetime
    with transaction.atomic():
        for row in artifacts:
            values = dict(row)
            values['id'] = int(values['id']); values['size_bytes'] = int(values['size_bytes'])
            for field in ('first_seen_at', 'retrieved_at'):
                values[field] = None if values[field] == NULL else parse_datetime(values[field])
            values['source_url'] = None if values['source_url'] == NULL else values['source_url']
            values['metadata'] = json.loads(values['metadata'])
            existing = DataArtifact.objects.filter(pk=values['id']).first()
            if existing:
                if any(getattr(existing, field) != value for field, value in values.items() if field != 'first_seen_at'):
                    raise ValueError('Conflicting supplemental artifact identity')
            else:
                # New adapter artifacts are first received now, not backdated to
                # the source handoff's historical creation time. Keep this first
                # receipt immutable on retries and across later source versions.
                values['first_seen_at'] = timezone.now()
                DataArtifact.objects.create(**values)
        for row in links:
            values = {key: int(value) if key != 'role' else value for key, value in row.items()}
            existing = ReleaseArtifact.objects.filter(pk=values['id']).first()
            if existing:
                if any(getattr(existing, field) != value for field, value in values.items()):
                    raise ValueError('Conflicting supplemental association identity')
            else:
                ReleaseArtifact.objects.create(**values)


def scoped_counts(root, manifest, release_ids):
    """Count original small-table keys and immutable release-scoped large facts."""
    queries = {
        'market_data_marketobservation': 'SELECT count(*) FROM market_data_marketobservation WHERE release_id=ANY(%s)',
        'market_data_spatial_feature': 'SELECT count(*) FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE l.release_id=ANY(%s)',
        'market_data_address_parcel_match': 'SELECT count(*) FROM market_data_address_parcel_match WHERE release_id=ANY(%s)',
        'market_data_address_parcel_candidate': 'SELECT count(*) FROM market_data_address_parcel_candidate c JOIN market_data_address_parcel_match m ON m.id=c.match_id WHERE m.release_id=ANY(%s)',
    }
    counts = {}
    with connection.cursor() as cursor:
        for entry in manifest['files']:
            table = entry['table'].split('.')[1]
            if table in queries:
                cursor.execute(queries[table], [release_ids])
            else:
                pk = entry['columns'][0]
                ids = [int(row[pk]) for row in rows(root, entry)]
                cursor.execute(sql.SQL('SELECT count(*) FROM {} WHERE {}=ANY(%s)').format(sql.Identifier(table), sql.Identifier(pk)), [ids])
            count = cursor.fetchone()[0]
            if count != entry['records']:
                raise ValueError('Live row reconciliation failed: ' + table)
            counts[entry['table']] = count
    return counts


def verify_release_states(releases, index):
    expected = {int(row['id']): row for row in releases}
    entries = {int(row['release_id']): row for row in index['releases']}
    actual = DatasetRelease.objects.filter(pk__in=expected).values('id','release_fingerprint','validation_state','validation_summary')
    if len(actual) != len(expected):
        return False
    for row in actual:
        item = entries[row['id']]
        if row['release_fingerprint'] != expected[row['id']]['release_fingerprint']:
            raise ValueError('Release fingerprint changed')
        if item['eligible_for_finalization']:
            if row['validation_state'] != 'validated' or row['validation_summary'].get('attestation_sha256') != item['sha256']:
                return False
        elif row['validation_state'] != 'pending':
            raise ValueError('Ineligible evidence release must remain pending')
    if DatasetPublication.objects.filter(active_release_id__in=expected).exists():
        raise ValueError('Table-file research release unexpectedly published')
    return True


def import_tables(root, fail_after_table=None, full_verify=False):
    run_started = timezone.now()
    root = Path(root).resolve()
    pointer = root / 'data/sql_ready/v1/manifest.json'
    if not pointer.is_file():
        return {'status': 'NO_INPUT', 'tables': [], 'imported': 0}
    from django.db.migrations.executor import MigrationExecutor
    executor=MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        raise ValueError('Apply all pending migrations before canonical import.')
    manifest = strict_json(pointer.read_bytes())
    if manifest['contract_version'] != 'northstar-table-files/v1' or manifest['file_validation_status'] != 'PASS':
        raise ValueError('Unsupported/unvalidated table handoff')
    if sha(root / manifest['schema_catalog']) != manifest['schema_catalog_sha256']:
        raise ValueError('Sealed catalog changed')
    catalog = strict_json((root / manifest['schema_catalog']).read_bytes())
    receipt = strict_json((root / 'docs/database/FULL_FILE_VALIDATION.json').read_bytes())
    if receipt['status'] != 'PASS' or receipt['schema_catalog_sha256'] != manifest['schema_catalog_sha256']:
        raise ValueError('Missing matching completed full-file validation')
    validated = {entry['table']: entry for entry in receipt['tables']}
    tables = {table['name']: table for table in catalog['tables']}
    for entry in manifest['files']:
        if entry['table'] not in validated or any(entry[key] != validated[entry['table']][key] for key in ('sha256','records')):
            raise ValueError('File differs from completed validation')
        if entry['columns'] != [c['name'] for c in tables[entry['table'].split('.')[1]]['columns']]:
            raise ValueError('Unexpected canonical columns')
    verify_files(root, manifest)
    by_table = {entry['table']: entry for entry in manifest['files']}
    releases = list(rows(root, by_table['public.market_data_datasetrelease']))
    artifacts, links = supplemental_links(root, manifest, releases)
    index = strict_json((root / 'data/reports/database_foundation/attestations_v1_1/index.json').read_bytes())
    manifest_sha = sha(pointer)
    release_ids = [int(row['id']) for row in releases]
    if fail_after_table is not None and (settings.DATABASES['default']['NAME'] != 'northstar_integration' and not settings.DATABASES['default']['NAME'].startswith('test_')):
        raise ValueError('Failure injection is restricted to explicitly isolated databases')
    with dataset_lock('northstar', 'canonical-table-import-v1'):
        completed = ImportRun.objects.filter(contract_version=VERSION, summary__sealed_manifest_sha256=manifest_sha,
                                             summary__complete=True, status='validated').exists()
        if completed and not full_verify and verify_release_states(releases,index):
            counts = scoped_counts(root,manifest,release_ids)
            return {'status':'NOOP','tables':[{'table':key,'examined':value,'inserted':0,'reused':value,'updated':0,'rejected':0,'skipped':0} for key,value in counts.items()],
                    'input_records':sum(counts.values()),'imported':0,'finalized_releases':sum(x['eligible_for_finalization'] for x in index['releases']),
                    'pending_evidence_releases':sum(not x['eligible_for_finalization'] for x in index['releases']),
                    'verification':'Input hashes, release identity/immutability, artifact attestations and live scoped counts; prior full key/value reconciliation retained.'}
        require_import_space(root)
        # Verify all retained evidence before initial/resumed ingestion. No provider calls.
        aliases = strict_json((root / 'data/relocation_index.json').read_bytes())['paths']
        cache_path=Path(settings.MARKET_ARTIFACT_ROOT)/'table_source_verification.json'
        cache=strict_json(cache_path.read_bytes()) if cache_path.exists() else {}
        verified_cache={}
        for number, row in enumerate(rows(root,by_table['public.market_data_dataartifact']),1):
            relative=row['storage_path'];visited=set()
            while not (root/relative).is_file() and relative in aliases and relative not in visited:
                visited.add(relative);relative=aliases[relative]
            with safe_open(root,relative,int(row['size_bytes'])) as stream:
                stat=os.fstat(stream.fileno())
                stamp={'sha256':row['sha256'],'bytes':stat.st_size,'mtime_ns':stat.st_mtime_ns,'inode':stat.st_ino,'device':stat.st_dev}
                if cache.get(relative)!=stamp and hashlib.file_digest(stream,'sha256').hexdigest()!=row['sha256']:
                    raise ValueError('Changed retained evidence')
                verified_cache[relative]=stamp
            if number % 250 == 0:
                print('Canonical import: verified retained artifacts',number,flush=True)
        cache_path.parent.mkdir(parents=True,exist_ok=True)
        temporary=cache_path.with_suffix('.tmp')
        temporary.write_text(json.dumps(verified_cache),encoding='utf8')
        temporary.replace(cache_path)
        print('Canonical import: retained evidence verified',flush=True)
        results=[]
        for entry in sorted(manifest['files'],key=lambda item:item['import_sequence']):
            require_import_space(root, runtime=True)
            outcome=ingest_table(root,entry,catalog)
            results.append(outcome)
            print('Canonical import:',entry['table'],outcome['inserted'],'inserted,',outcome['reused'],'reused',flush=True)
            if fail_after_table==entry['import_sequence']:
                raise TableImportInterrupted({'status':'INTERRUPTED_TEST','tables':results,'finalized_releases':0})
        insert_supplement(artifacts,links)
        # Finalization is one transaction and checks exact original source associations,
        # per-release row counts, prepared file hashes/roles and runtime attestation.
        with transaction.atomic():
            for item in index['releases']:
                if not item['eligible_for_finalization']:
                    continue
                release=DatasetRelease.objects.select_for_update().get(pk=int(item['release_id']))
                if release.validation_state=='pending':
                    release.validation_summary={'attestation_sha256':item['sha256'],'selection_verified':True,'publication_approved':False,'usage_restriction':'research_only'}
                    release.validation_state='validated';release.validated_at=timezone.now();release.save()
                elif release.validation_state!='validated' or release.validation_summary.get('attestation_sha256')!=item['sha256']:
                    raise ValueError('Final release differs from verified attestation')
        counts=scoped_counts(root,manifest,release_ids)
        if not verify_release_states(releases,index):
            raise ValueError('Release finalization did not reconcile')
        with connection.cursor() as cursor:
            for entry in manifest['files']:
                table=entry['table'].split('.')[1];pk=entry['columns'][0]
                cursor.execute('SELECT pg_get_serial_sequence(%s,%s)',[table,pk]);sequence=cursor.fetchone()[0]
                if sequence:
                    cursor.execute(sql.SQL('SELECT setval(%s,COALESCE(max({}),1),count(*)>0) FROM {}').format(sql.Identifier(pk),sql.Identifier(table)),[sequence])
        # Publish the completion ledger atomically across all release dispositions.
        with transaction.atomic():
            for item in index['releases']:
                release=DatasetRelease.objects.get(pk=int(item['release_id']))
                observed=next((t['selected_rows'] for t in item['prepared_tables'] if t['table']=='public.market_data_marketobservation'),0)
                ImportRun.objects.create(dataset_id=release.dataset_id,release=release,status='validated',trigger='manual',
                    contract_version=VERSION,preparation_version=manifest['preparation_version'],started_at=run_started,finished_at=timezone.now(),
                    rows_examined=sum(t['selected_rows'] for t in item['prepared_tables']),observations_valid=observed,
                    summary={'complete':True,'sealed_manifest_sha256':manifest_sha,'disposition':item['disposition'],'attestation_sha256':item['sha256']})
        return {'status':'IMPORTED','tables':results,'input_records':sum(counts.values()),'imported':sum(x['inserted'] for x in results),
                'reused':sum(x['reused'] for x in results),'updated':0,'rejected':0,'skipped':0,
                'finalized_releases':sum(x['eligible_for_finalization'] for x in index['releases']),
                'pending_evidence_releases':sum(not x['eligible_for_finalization'] for x in index['releases']),
                'supplemental_artifacts':len(artifacts),'supplemental_associations':len(links),'live_input_counts':counts,
                'publication_executed':False,'sealed_manifest_sha256':manifest_sha}
