"""Exhaustive CSV contracts/keys using disposable SQLite, never PostgreSQL."""

import ast
from collections import Counter
import csv
from datetime import date, datetime
from decimal import Decimal
import gzip
import json
import re
import sqlite3
import struct

from .build import NULL, exact_numeric
from .storage import dump, sha


def unique_columns(table):
    result = []
    for text in table.get('uniques', []):
        m = re.search(r'\(([^)]+)\)', text)
        if m:
            result.append(
                ([x.strip() for x in m[1].split(',')], 'NULLS NOT DISTINCT' in text)
            )
    return result


def enum_constraints(table):
    enums = {}
    for text in table.get('checks', []):
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == 'choices_check'
                ):
                    enums[ast.literal_eval(node.args[0])] = set(
                        ast.literal_eval(node.args[1])
                    )
        except (SyntaxError, ValueError, TypeError):
            pass
        for field, values in re.findall(r"(\w+)\s+IN\(([^)]+)\)", text, re.I):
            try:
                choices = ast.literal_eval('(' + values + ',)')
                if all(isinstance(v, str) for v in choices):
                    enums[field] = set(choices)
            except (ValueError, SyntaxError):
                pass
    return enums


def validate(root, tables_subset=None):
    csv.field_size_limit(2**31 - 1)
    out = root / 'data/sql_ready/v1'
    manifest = json.loads((out / 'manifest.json').read_text())
    if tables_subset is not None:
        manifest['files'] = [
            x for x in manifest['files'] if x['table'].split('.')[1] in tables_subset
        ]
    catalog_path = root / manifest['schema_catalog']
    catalog = json.loads(catalog_path.read_text())
    tables = {t['name']: t for t in catalog['tables']}
    errors = []
    if sha(catalog_path) != manifest['schema_catalog_sha256']:
        errors.append('Canonical schema catalog changed during export')
    work = out / '_validation'
    work.mkdir(exist_ok=True)
    dbfile = work / 'keys.sqlite3'
    if not dbfile.resolve().is_relative_to(out.resolve()):
        raise ValueError('Validation database escaped output directory')
    if dbfile.exists():
        dbfile.unlink()
    conn = sqlite3.connect(dbfile)
    conn.execute('PRAGMA journal_mode=OFF')
    conn.execute('PRAGMA synchronous=OFF')
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA cache_size=-32768')
    present = {x['table'].split('.')[1] for x in manifest['files']}
    selections = {}
    for name in present:
        table = tables[name]
        keys = {c['name'] for c in table['columns'] if c.get('pk') or c.get('fk')}
        for cols, null_equal in unique_columns(table):
            keys.update(cols)
        for field in (
            'native_srid',
            'county_fips',
            'layer_kind',
            'property_eligible',
            'property_specific_use_approved',
            'assessment_year_verified',
            'classification',
            'payload_kind',
            'validation_state',
        ):
            if field in {c['name'] for c in table['columns']}:
                keys.add(field)
        fields = [c for c in table['columns'] if c['name'] in keys]
        selections[name] = fields
        sql = []
        for c in fields:
            typ = (
                'INTEGER'
                if c['type'] in ('bigint', 'integer', 'smallint', 'boolean')
                else 'TEXT'
            )
            sql.append(
                '"' + c['name'] + '" ' + typ + (' PRIMARY KEY' if c.get('pk') else '')
            )
        for c in fields:
            fk = c.get('fk')
            if fk and fk['table'] in present:
                sql.append(
                    f'FOREIGN KEY("{c["name"]}") REFERENCES "{fk["table"]}"("{fk["column"]}")'
                )
        conn.execute('CREATE TABLE "' + name + '" (' + ','.join(sql) + ')')
        for i, (cols, null_equal) in enumerate(unique_columns(table)):
            expressions = [
                f'COALESCE("{c}",char(0))' if null_equal else '"' + c + '"'
                for c in cols
            ]
            conn.execute(
                'CREATE UNIQUE INDEX "u_'
                + name
                + '_'
                + str(i)
                + '" ON "'
                + name
                + '"('
                + ','.join(expressions)
                + ')'
            )
    results = []
    for entry in manifest['files']:
        name = entry['table'].split('.')[1]
        path = root / entry['file']
        table = tables[name]
        if sha(path) != entry['sha256']:
            errors.append(name + ': checksum mismatch')
        enums = enum_constraints(table)
        selected = selections[name]
        sql = (
            'INSERT INTO "'
            + name
            + '" ('
            + ','.join('"' + c['name'] + '"' for c in selected)
            + ') VALUES ('
            + ','.join('?' for c in selected)
            + ')'
        )
        batch = []
        n = 0
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != [c['name'] for c in table['columns']]:
                errors.append(name + ': columns differ from canonical schema')
            for n, row in enumerate(reader, 1):
                try:
                    for c in table['columns']:
                        v = row[c['name']]
                        if v == NULL:
                            if not c['nullable']:
                                raise ValueError(c['name'] + ': required NULL')
                            continue
                        typ = c['type']
                        if typ in ('bigint', 'integer', 'smallint'):
                            integer = int(v)
                            bits = {'bigint': 64, 'integer': 32, 'smallint': 16}[typ]
                            if not -(2 ** (bits - 1)) <= integer < 2 ** (bits - 1):
                                raise ValueError(c['name'] + ': integer range')
                        elif typ == 'boolean':
                            if v not in ('true', 'false'):
                                raise ValueError(c['name'] + ': invalid Boolean')
                        elif typ == 'date':
                            date.fromisoformat(v)
                        elif typ == 'timestamptz':
                            if (
                                datetime.fromisoformat(v.replace('Z', '+00:00')).tzinfo
                                is None
                            ):
                                raise ValueError(c['name'] + ': missing time zone')
                        elif typ.startswith('numeric'):
                            m = re.search(r'\((\d+),(\d+)\)', typ)
                            invalid = (
                                exact_numeric(v, *map(int, m.groups())) is None
                                if m
                                else not Decimal(v).is_finite()
                            )
                            if invalid:
                                raise ValueError(
                                    c['name'] + ': numeric precision/nonfinite'
                                )
                        elif typ == 'jsonb':
                            data = json.loads(
                                v,
                                parse_constant=lambda x: (_ for _ in ()).throw(
                                    ValueError('nonfinite JSON')
                                ),
                            )
                            if not isinstance(data, dict):
                                raise ValueError(c['name'] + ': JSON object required')
                            if (
                                c['name']
                                in (
                                    'metadata',
                                    'observation_metadata',
                                    'configuration',
                                    'validation_summary',
                                )
                                and len(v.encode()) > 16384
                            ):
                                raise ValueError(c['name'] + ': bounded JSON exceeded')
                        elif typ.startswith('geometry'):
                            header = bytes.fromhex(v[:18])
                            order = '<' if header[0] == 1 else '>'
                            flag = struct.unpack(order + 'I', header[1:5])[0]
                            srid = struct.unpack(order + 'I', header[5:9])[0]
                            if not flag & 0x20000000 or srid != int(row['native_srid']):
                                raise ValueError('geometry/native SRID mismatch')
                        else:
                            m = re.match(r'(?:var)?char\((\d+)\)', typ)
                            if m and len(v) > int(m[1]):
                                raise ValueError(c['name'] + ': text width exceeded')
                        if c['name'] in enums and v not in enums[c['name']]:
                            raise ValueError(c['name'] + ': enum constraint')
                    if name == 'market_data_marketobservation':
                        if (
                            row['period_start'] != NULL
                            and row['period_end'] != NULL
                            and row['period_start'] > row['period_end']
                        ):
                            raise ValueError('observation period reversed')
                        if (
                            row['source_row_number'] != NULL
                            and int(row['source_row_number']) < 1
                        ):
                            raise ValueError('nonpositive source row')
                    if name in (
                        'market_data_spatial_feature',
                        'market_data_address_parcel_match',
                        'market_data_parcel_tax_group',
                        'market_data_zip_county_crosswalk',
                    ):
                        field = (
                            'property_eligible'
                            if name == 'market_data_spatial_feature'
                            else 'property_specific_use_approved'
                        )
                        if row[field] != 'false':
                            raise ValueError('unapproved property eligibility')
                    if (
                        name == 'market_data_parcel_tax_group'
                        and row['assessment_year_verified'] != 'false'
                    ):
                        raise ValueError('unreviewed assessment-year approval')
                    if name == 'market_data_zip_county_crosswalk':
                        if any(
                            not Decimal(0) <= Decimal(row[k]) <= Decimal(1)
                            for k in (
                                'res_ratio',
                                'bus_ratio',
                                'oth_ratio',
                                'tot_ratio',
                            )
                        ):
                            raise ValueError('crosswalk ratio outside [0,1]')
                    if name == 'market_data_housing_segment':
                        definition = row['bedroom_definition']
                        low, high = row['bedrooms_min'], row['bedrooms_max']
                        if definition in ('unsegmented', 'unreported') and (
                            low != NULL or high != NULL
                        ):
                            raise ValueError('unsegmented bedroom bounds must be NULL')
                        if definition == 'exact' and (
                            low == NULL or high == NULL or int(low) < 0 or low != high
                        ):
                            raise ValueError('exact bedroom bounds must match')
                        if definition == 'open_ended' and (
                            low == NULL or int(low) < 0 or high != NULL
                        ):
                            raise ValueError('open-ended bedroom semantics invalid')
                        if definition == 'range' and (
                            low == NULL
                            or high == NULL
                            or not 0 <= int(low) <= int(high)
                        ):
                            raise ValueError('bedroom range semantics invalid')
                    if name == 'market_data_acquisition_event' and not re.fullmatch(
                        r'[a-f0-9]{64}', row['event_fingerprint']
                    ):
                        raise ValueError('invalid acquisition fingerprint')
                    vals = []
                    for c in selected:
                        v = row[c['name']]
                        vals.append(
                            None
                            if v == NULL
                            else (
                                int(v == 'true')
                                if c['type'] == 'boolean'
                                else (
                                    int(v)
                                    if c['type'] in ('bigint', 'integer', 'smallint')
                                    else v
                                )
                            )
                        )
                    batch.append(vals)
                    if len(batch) >= 2000:
                        conn.executemany(sql, batch)
                        batch.clear()
                except (ValueError, KeyError, sqlite3.IntegrityError) as exc:
                    errors.append(f'{name}: row {n}: {exc}')
                    if len(errors) >= 30:
                        break
            if batch:
                try:
                    conn.executemany(sql, batch)
                except sqlite3.IntegrityError as exc:
                    errors.append(name + ': key constraint: ' + str(exc))
        conn.commit()
        if n != entry['records']:
            errors.append(name + ': row count differs from manifest')
        results.append(
            {
                'table': entry['table'],
                'records': n,
                'sha256': entry['sha256'],
                'sha256_verified': True,
                'full_row_contract_checked': True,
            }
        )
        print('Validated file:', name, n, flush=True)
        if len(errors) >= 30:
            break
    fk_errors = conn.execute('PRAGMA foreign_key_check').fetchmany(10)
    if fk_errors:
        errors.append('Foreign-key errors: ' + str(fk_errors))
    guards = {}
    if {
        'market_data_marketobservation',
        'market_data_marketseries',
        'market_data_datasetrelease',
    } <= present:
        guards['observation_release_series_same_dataset'] = conn.execute(
            'SELECT count(*) FROM market_data_marketobservation o JOIN market_data_marketseries s ON s.id=o.series_id JOIN market_data_datasetrelease r ON r.id=o.release_id WHERE s.dataset_id<>r.dataset_id'
        ).fetchone()[0]
    if {'market_data_spatial_feature', 'market_data_spatial_layer'} <= present:
        guards['feature_layer_same_srid'] = conn.execute(
            'SELECT count(*) FROM market_data_spatial_feature f JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE f.native_srid<>l.native_srid'
        ).fetchone()[0]
    if {
        'market_data_address_parcel_match',
        'market_data_spatial_feature',
        'market_data_spatial_layer',
    } <= present:
        guards['address_match_points_to_address_layer'] = conn.execute(
            "SELECT count(*) FROM market_data_address_parcel_match m JOIN market_data_spatial_feature f ON f.id=m.address_feature_id JOIN market_data_spatial_layer l ON l.id=f.layer_id WHERE l.layer_kind NOT IN ('address','addresses')"
        ).fetchone()[0]
    if {
        'market_data_address_parcel_candidate',
        'market_data_address_parcel_match',
        'market_data_spatial_feature',
    } <= present:
        guards['address_parcel_same_county'] = conn.execute(
            'SELECT count(*) FROM market_data_address_parcel_candidate c JOIN market_data_address_parcel_match m ON m.id=c.match_id JOIN market_data_spatial_feature a ON a.id=m.address_feature_id JOIN market_data_spatial_feature p ON p.id=c.parcel_feature_id WHERE a.county_fips<>p.county_fips'
        ).fetchone()[0]
    for guard, n in guards.items():
        if n:
            errors.append(f'{guard}: {n} violations')
    conn.close()
    dbfile.unlink()
    work.rmdir()
    result = {
        'status': 'PASS' if not errors else 'FAIL',
        'errors': errors,
        'tables': results,
        'cross_row_guards': guards,
        'method': 'All rows streamed for catalog columns, types, nullability, numeric precision, dates, JSON, enums, key/unique/FK checks in disposable private SQLite; EWKB SRID headers verified.',
        'not_run': [
            'PostgreSQL/PostGIS integration and trigger execution',
            'Django migrations/import/publication',
            'PostGIS ST_IsValid of every preserved native geometry; previous geometry flags retained',
            'B2 runtime policy for new products; separate future adapter required',
        ],
        'geometry_validity_policy': 'Native invalid/empty/missing flags retained; no geometry repair; analysis geometry remains NULL.',
        'schema_catalog_sha256': sha(catalog_path),
    }
    dump(
        root
        / (
            'docs/data/SQL_READY_METADATA_VALIDATION.json'
            if tables_subset
            else 'docs/data/SQL_READY_VALIDATION.json'
        ),
        result,
    )
    if tables_subset is None:
        manifest['file_validation_status'] = result['status']
        dump(out / 'manifest.json', manifest)
    return {
        'status': result['status'],
        'errors': errors,
        'tables': len(results),
        'records': sum(x['records'] for x in results),
    }
