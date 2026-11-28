"""Read-only Stage 1 audit of the sealed table-file handoff (no Django/DB writes).

This complements, rather than replaces, consolidate.py validate. In particular,
file-level validity must not be confused with release lifecycle readiness.
"""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from apps.market_data.table_files.contracts import amendment, classify_instrument, effective_catalog
from apps.market_data.table_files.attestation import supplemental_links


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_rows(root, entry):
    path = (root / entry['file']).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Manifest path escapes repository')
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream)


def release_readiness(releases, links, artifacts, datasets, payload_roles=None, ineligible_releases=()):
    """Check the existing numerical finalization guard without changing states."""
    kinds = {row['id']: row['kind'] for row in artifacts}
    by_release = defaultdict(set)
    for row in links:
        by_release[row['release_id']].add((row['role'], kinds.get(row['artifact_id'])))
    payload_roles = payload_roles or {'numerical': 'prepared_observations'}
    dataset_roles = {row['id']: payload_roles[row['payload_kind']] for row in datasets if row['payload_kind'] in payload_roles}
    missing = []
    for row in releases:
        if row['id'] in ineligible_releases:
            continue
        if row['dataset_id'] not in dataset_roles:
            continue
        required = {('manifest', 'manifest'), (dataset_roles[row['dataset_id']], 'prepared')}
        absent = required - by_release[row['id']]
        if absent:
            missing.append({
                'release_id': row['id'], 'dataset_id': row['dataset_id'],
                'missing': [list(pair) for pair in sorted(absent)],
            })
    return missing


def inspect_catalog(catalog):
    tables = {table['name']: table for table in catalog['tables']}
    errors = []
    if len(tables) != len(catalog['tables']):
        errors.append('Duplicate canonical table names')
    for table in tables.values():
        columns = {col['name']: col for col in table['columns']}
        if sum(bool(col['pk']) for col in columns.values()) != 1:
            errors.append(table['name'] + ': expected one primary key')
        for col in columns.values():
            fk = col['fk']
            if not fk:
                continue
            parent = tables.get(fk['table'])
            target = next((x for x in parent['columns'] if x['name'] == fk['column']), None) if parent else None
            if target is None or target['type'] != col['type']:
                errors.append(table['name'] + '.' + col['name'] + ': invalid FK target/type')
        for fk in table['composite_foreign_keys']:
            parent = tables.get(fk['target_table'])
            target = {col['name']: col for col in parent['columns']} if parent else {}
            if len(fk['columns']) != len(fk['target_columns']):
                errors.append(table['name'] + ': invalid composite arity')
                continue
            for left, right in zip(fk['columns'], fk['target_columns']):
                if left not in columns or right not in target or columns[left]['type'] != target[right]['type']:
                    errors.append(table['name'] + ': invalid composite FK target/type')
            unique_keys = []
            for expression in parent.get('uniques', []) if parent else []:
                match = re.search(r'\(([^)]+)\)', expression)
                if match and ' WHERE ' not in expression:
                    unique_keys.append([name.strip() for name in match[1].split(',')])
            if fk['target_columns'] not in unique_keys:
                errors.append(table['name'] + ': composite FK target lacks a nonpartial unique key')
    remaining = set(tables)
    visited = set()
    while remaining:
        ready = {name for name in remaining if all(
            not col['fk'] or col['fk']['table'] in visited
            for col in tables[name]['columns'])}
        if not ready:
            errors.append('Unresolved or cyclic FK dependency graph: ' + ', '.join(sorted(remaining)))
            break
        visited.update(ready)
        remaining.difference_update(ready)
    return errors


def inspect_diagrams(root, tables):
    """Canonical field/edge checks only; deliberately NOT a Mermaid parser claim."""
    errors = []
    diagrams = 0
    signatures = defaultdict(set)
    for path in sorted((root / 'docs/architecture/postgre').glob('*.md')):
        for block in re.findall(r'```mermaid\s*\n(.*?)```', path.read_text(encoding='utf-8'), re.S):
            diagrams += 1
            if not block.lstrip().startswith('erDiagram'):
                errors.append(path.name + ': expected erDiagram')
                continue
            for name, body in re.findall(r'^\s*(\w+)\s*\{([^}]+)\}', block, re.M):
                if name not in tables:
                    errors.append(path.name + ': unknown entity ' + name)
                    continue
                columns = {col['name']: col for col in tables[name]['columns']}
                for line in body.splitlines():
                    parts = line.split()
                    if not parts:
                        continue
                    if len(parts) < 2 or parts[1] not in columns:
                        errors.append(path.name + ': unknown field ' + name + '.' + line.strip())
                        continue
                    col = columns[parts[1]]
                    expected = ('decimal' if col['type'].startswith('numeric') else
                                'string' if col['type'].startswith(('varchar', 'char', 'text', 'geometry', 'jsonb')) else
                                'datetime' if col['type'] == 'timestamptz' else col['type'])
                    # Some ERDs use json/geometry labels, checked for cross-view consistency below.
                    signatures[(name, parts[1])].add(tuple(parts))
                    if parts[0] != expected and not (col['type'].startswith(('geometry', 'jsonb'))):
                        errors.append(path.name + ': type mismatch ' + name + '.' + parts[1])
                    flags = set(''.join(parts[2:]).split(','))
                    if ('PK' in flags) != bool(col['pk']) or ('FK' in flags) != bool(col['fk']):
                        errors.append(path.name + ': key mismatch ' + name + '.' + parts[1])
            for parent, relation, child, field in re.findall(r'^\s*(\w+)\s+([|o}{.\-]+)\s+(\w+)\s*:\s*(\w+)\s*$', block, re.M):
                col = next((x for x in tables.get(child, {}).get('columns', []) if x['name'] == field), None)
                if col is None or not col['fk'] or col['fk']['table'] != parent:
                    errors.append(path.name + ': invalid relationship ' + parent + ' -> ' + child + '.' + field)
                elif relation.startswith('o|') != bool(col['nullable']):
                    errors.append(path.name + ': nullable cardinality mismatch ' + child + '.' + field)
    for (table, field), values in signatures.items():
        if len(values) != 1:
            errors.append('Inconsistent shared field: ' + table + '.' + field)
    return {'diagrams': diagrams, 'errors': errors,
            'official_mermaid_parser': 'NOT RUN: mermaid package is not installed',
            'method': 'Local entity/column/type/key/FK/nullable-cardinality consistency checks; not a Mermaid syntax parser'}


def audit(root):
    root = root.resolve()
    manifest_path = root / 'data/sql_ready/v1/manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    catalog_path = root / manifest['schema_catalog']
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    tables = {table['name']: table for table in catalog['tables']}
    errors = inspect_catalog(catalog)
    if digest(catalog_path) != manifest['schema_catalog_sha256']:
        errors.append('Sealed catalog checksum mismatch')
    entries = {}
    files = []
    for entry in manifest['files']:
        name = entry['table'].split('.')[1]
        entries[name] = entry
        path = (root / entry['file']).resolve()
        if not path.is_relative_to(root / 'data/sql_ready/v1/public'):
            raise ValueError('Table file escapes canonical directory')
        columns = [col['name'] for col in tables[name]['columns']]
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
            reader = csv.reader(stream)
            header = next(reader)
            sample = next(reader, None)
        matches = digest(path) == entry['sha256'] and path.stat().st_size == entry['bytes']
        if not matches or header != columns or header != entry['columns']:
            errors.append(name + ': checksum/size/columns mismatch')
        files.append({
            **entry, 'sha256_verified': matches, 'header_verified': header == columns,
            'sample_present': sample is not None,
            'column_mapping': [{'source': col['name'], 'target': col['name'],
                                'type': col['type'], 'nullable': col['nullable'],
                                'pk': col['pk'], 'fk': col['fk']} for col in tables[name]['columns']],
            'natural_keys': tables[name]['uniques'],
            'disposition': 'RESEARCH_ONLY' if entry['schema_status'] == 'PROPOSED_DEFERRED' else 'SQL_READY',
            'import_eligibility': 'File-valid candidate; pending release; no publication approval implied',
        })
    def rows(suffix):
        return list(read_rows(root, entries['market_data_' + suffix]))
    releases, links, artifacts, datasets = map(rows, ('datasetrelease', 'releaseartifact', 'dataartifact', 'marketdataset'))
    delta = amendment(root)
    supplemental_error = None
    try:
        new_artifacts, new_links = supplemental_links(root, manifest, releases)
        artifacts += new_artifacts
        links += new_links
    except (ValueError, KeyError, OSError) as exc:
        supplemental_error = str(exc)
    numeric_counts = Counter(row['release_id'] for row in read_rows(root, entries['market_data_marketobservation']))
    numerical_ids = {row['id'] for row in datasets if row['payload_kind'] == 'numerical'}
    ineligible = {row['id'] for row in releases if row['dataset_id'] in numerical_ids and not numeric_counts[row['id']]}
    missing = release_readiness(releases, links, artifacts, datasets, delta['payload_roles'], ineligible)
    instruments = rows('instrument')
    outside = []
    classifications_verified = []
    for row in instruments:
        try:
            classifications_verified.append({'id': row['id'], 'original_asset_class': row['asset_class'], **classify_instrument(row, delta)})
        except ValueError as exc:
            outside.append({'id': row['id'], 'error': str(exc)})
    # Sealed CSV columns were checked against the original pinned catalog above.
    # The effective schema adds derived identity fields without rewriting those CSVs.
    catalog = effective_catalog(root)
    tables = {table['name']: table for table in catalog['tables']}
    errors.extend(inspect_catalog(catalog))
    blockers = []
    if supplemental_error:
        blockers.append({'code': 'SUPPLEMENTAL_ATTESTATION_INVALID', 'details': supplemental_error})
    if errors:
        blockers.append({'code': 'STATIC_CONTRACT_FAILURE', 'details': errors})
    if missing:
        blockers.append({'code': 'RELEASE_FINALIZATION_CONTRACT',
                         'details': 'Numerical releases lack required manifest/prepared-observation associations. '
                                    'Define a table-file adapter attestation/finalization contract before model changes. '
                                    'Retain original release identity and numerical guards; do not mark pending data validated.',
                         'affected_releases': len(missing), 'releases': missing})
    if outside:
        blockers.append({'code': 'INSTRUMENT_TAXONOMY_CONFLICT', 'rows': outside,
                         'details': 'Catalog documented asset classes and literal file values disagree; '
                                    'research universes must remain distinguishable from investable funds. '
                                    'Do not silently relabel sealed source values.'})
    diagrams = inspect_diagrams(root, tables)
    if diagrams['errors']:
        blockers.append({'code': 'DIAGRAM_CONSISTENCY', 'details': diagrams['errors']})
    classifications = []
    for table in tables.values():
        status = ('DEFER' if table['name'] in {'customer_business_case', 'customer_business_cashflow', 'simulation_forecast_evaluation'}
                  else 'MODIFY' if table['proposed_changes'] or table['name'] in {'market_data_instrument', 'market_data_instrument_series'}
                  else 'KEEP' if table['status'] in {'EXISTING_B2', 'FRAMEWORK_EXPECTED'} else 'ADD')
        classifications.append({**table, 'audit_classification': status,
                                'external_file': entries.get(table['name'], {}).get('file'),
                                'audit_note': 'Instrument identity/proxy reference required by retained F04-F06/F25; specialist features remain deferred.'
                                if table['name'] in {'market_data_instrument', 'market_data_instrument_series'} else
                                'Retained schema structure; application-owned rows are not supplied by external data.'
                                if table['owner'] in {'customer', 'simulation'} else 'Preserve source meaning and lifecycle.'})
    docs = sorted((root / 'docs/architecture/postgre').glob('*'))
    return {
        'executed_at_utc': datetime.now(timezone.utc).isoformat(),
        'stage_1': 'BLOCKED' if blockers else 'PASS_WITH_NONBLOCKING_LIMITATIONS',
        'stage_2': 'NOT RUN', 'stage_3': 'NOT RUN',
        'schema': 'public', 'catalog_sha256': digest(catalog_path),
        'manifest_sha256': digest(manifest_path),
        'counts': {'catalog_tables': len(tables), 'table_files': len(files),
                   'file_records': sum(entry['records'] for entry in files),
                   'source_rows': len(rows('datasource')), 'dataset_releases': len(releases),
                   'scalar_observations': entries['market_data_marketobservation']['records']},
        'static_errors': errors, 'blockers': blockers, 'diagrams': diagrams,
        'instrument_classifications': classifications_verified,
        'supplemental_associations_verified': supplemental_error is None,
        'eligible_release_count': len(releases) - len(ineligible),
        'retained_pending_zero_scalar_releases': sorted(ineligible),
        'effective_schema_amendment': 'contracts/sql_ready/v1_1/schema_amendment.json',
        'release_states': dict(Counter(row['validation_state'] for row in releases)),
        'artifact_kinds': dict(Counter(row['kind'] for row in artifacts)),
        'artifact_roles': dict(Counter(row['role'] for row in links)),
        'payload_kinds': dict(Counter(row['payload_kind'] for row in datasets)),
        'tables': classifications, 'files': files,
        'architecture_inputs': [{'file': str(path.relative_to(root)).replace('\\', '/'),
                                 'sha256': digest(path)} for path in docs if path.is_file()],
        'limitations': ['Full row/key/type validation is the separate consolidate.py validate command.',
                        'No live database introspection, migrations, imports or PostGIS execution.',
                        'All input counts in this report are manifest counts, not imported row counts.'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('stage_1', 'counts', 'static_errors')}))
    print('Blockers:', ', '.join(item['code'] for item in report['blockers']))
    return 2 if report['stage_1'] == 'BLOCKED' else 0


if __name__ == '__main__':
    raise SystemExit(main())
