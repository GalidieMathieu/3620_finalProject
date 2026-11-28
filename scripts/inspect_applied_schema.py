"""Run via Django shell to inspect a migrated database without writing to it.

docker compose ... run --rm backend python manage.py shell -c \
    "exec(open('/workspace/scripts/inspect_applied_schema.py').read())"
"""
from collections import Counter
import json
from pathlib import Path

from django.apps import apps
from django.db import connection, transaction
from apps.market_data.table_files.contracts import effective_catalog


def normalized_type(value):
    return (value.lower().replace('character varying', 'varchar')
            .replace('character(', 'char(').replace('timestamp with time zone', 'timestamptz')
            .replace('double precision', 'float8').replace(' ', '')
            .replace('geometry(geometry)', 'geometry'))


def inspect():
    catalog = effective_catalog(Path('/workspace'))
    deferred = {'customer_business_case', 'customer_business_cashflow', 'simulation_forecast_evaluation'}
    expected = {t['name']: t for t in catalog['tables'] if t['name'] not in deferred}
    report = {'database': connection.settings_dict['NAME'], 'read_only': True, 'errors': [], 'tables': {}}
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
        cursor.execute('SELECT version(), PostGIS_Full_Version()')
        report['postgresql'], report['postgis'] = cursor.fetchone()
        cursor.execute("SELECT schemaname,count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema') GROUP BY schemaname")
        report['physical_schema_table_counts'] = dict(cursor.fetchall())
        cursor.execute("SELECT c.relname,a.attname,format_type(a.atttypid,a.atttypmod),a.attnotnull,pg_get_expr(d.adbin,d.adrelid) FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum WHERE n.nspname='public' AND c.relkind='r' AND a.attnum>0 AND NOT a.attisdropped ORDER BY c.relname,a.attnum")
        for table, column, typ, required, default in cursor.fetchall():
            report['tables'].setdefault(table, {'columns': {}, 'constraints': [], 'indexes': []})['columns'][column] = {'type': typ, 'nullable': not required, 'sql_default': default}
        cursor.execute("SELECT c.relname,k.contype,k.convalidated,pg_get_constraintdef(k.oid) FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid WHERE k.connamespace='public'::regnamespace ORDER BY c.relname,k.conname")
        counts = Counter()
        for table, kind, valid, definition in cursor.fetchall():
            counts[kind] += 1
            report['tables'][table]['constraints'].append({'kind': kind, 'validated': valid, 'definition': definition})
            if not valid:
                report['errors'].append(f'Unvalidated constraint: {table}: {definition}')
        report['constraint_counts'] = dict(counts)
        cursor.execute("SELECT t.relname,pg_get_indexdef(i.indexrelid),i.indisvalid,i.indisready FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid WHERE t.relnamespace='public'::regnamespace")
        for table, definition, valid, ready in cursor.fetchall():
            report['tables'][table]['indexes'].append(definition)
            if not valid or not ready:
                report['errors'].append(f'Invalid/unready index: {table}: {definition}')
        for table, specification in expected.items():
            if table not in report['tables']:
                report['errors'].append('Missing table: ' + table)
                continue
            columns = report['tables'][table]['columns']
            for col in specification['columns']:
                actual = columns.get(col['name'])
                if not actual:
                    report['errors'].append(f'Missing column: {table}.{col["name"]}')
                elif normalized_type(actual['type']) != normalized_type(col['type']) or actual['nullable'] != col['nullable']:
                    report['errors'].append({'column': table + '.' + col['name'], 'expected': {'type': col['type'], 'nullable': col['nullable']}, 'actual': actual})
        cursor.execute("SELECT count(*) FROM django_migrations")
        report['applied_migrations'] = cursor.fetchone()[0]
        cursor.execute("SELECT name,setting,unit FROM pg_settings WHERE name IN ('shared_buffers','work_mem','hash_mem_multiplier','maintenance_work_mem','max_connections','temp_file_limit')")
        report['memory_settings'] = [{'name': name, 'setting': setting, 'unit': unit} for name, setting, unit in cursor.fetchall()]
        cursor.execute("SELECT ST_SRID(ST_Transform(ST_SetSRID(ST_Point(-111.9,40.7),4326),26912)),ST_Contains(ST_MakeEnvelope(-112,40,-111,41,4326),ST_SetSRID(ST_Point(-111.9,40.7),4326))")
        report['synthetic_postgis'] = dict(zip(('transformed_srid', 'point_contained'), cursor.fetchone()))
        if report['synthetic_postgis'] != {'transformed_srid': 26912, 'point_contained': True}:
            report['errors'].append('Synthetic PostGIS transformation/containment check failed')
        report['domain_model_counts'] = dict(Counter(m._meta.app_label for m in apps.get_models() if m._meta.app_label in ('customer','simulation','market_data')))
    report['expected_active_tables'] = len(expected)
    report['status'] = 'FAIL' if report['errors'] else 'PASS'
    print(json.dumps(report, default=str))
    if report['errors']:
        raise RuntimeError('Applied schema differs from effective catalog; inspect errors above')


inspect()
