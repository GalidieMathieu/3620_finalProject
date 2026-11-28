"""Register immutable original inputs and reconcile redundant archive copies."""

import csv
from datetime import datetime
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil

from .build import identity, read_csv, NULL
from .storage import dump, sha, write_csv
from .validation import validate


def enrich(root):
    out = root / 'data/sql_ready/v1'
    mp = out / 'manifest.json'
    manifest = json.loads(mp.read_text())
    if manifest.get('source_lineage_finalized'):
        seal_fingerprints(root)
        return
    resultpath = root / 'docs/data/SQL_READY_VALIDATION.json'
    prior = json.loads(resultpath.read_text())
    if prior['status'] != 'PASS':
        raise ValueError('Full file validation must pass before lineage enrichment')
    dump(root / 'data/reports/consolidation/full_validation_before_lineage.json', prior)
    dump(root / 'data/reports/consolidation/manifest_before_lineage.json', manifest)
    ledger = list(read_csv(root / 'docs/data/DATA_RELOCATION_MANIFEST.csv'))
    write_csv(root / 'docs/data/INITIAL_COPY_DESTINATIONS.csv', ledger)
    groups = {}
    for x in ledger:
        groups.setdefault(x['sha256'], []).append(x)
    archive_aliases = {}
    for h, group in groups.items():
        ordered = sorted(
            group,
            key=lambda x: (
                x['final_destination'].startswith('data/archive/'),
                x['final_destination'],
            ),
        )
        best = ordered[0]['final_destination']
        for x in group:
            if (
                x['final_destination'].startswith('data/archive/')
                and x['final_destination'] != best
            ):
                archive_aliases[x['final_destination']] = best
                x['final_destination'] = best
                x['disposition'] = (
                    'EXACT_REDUNDANT_WORKSPACE_COPY_REUSED_CHECKSUM_VERIFIED'
                )
    write_csv(root / 'docs/data/DATA_RELOCATION_MANIFEST.csv', ledger)
    index = json.loads((root / 'data/relocation_index.json').read_text())
    index['paths'].update({x['original_path']: x['final_destination'] for x in ledger})
    index['paths'].update(archive_aliases)
    dump(root / 'data/relocation_index.json', index)
    byfile = {x['table'].split('.')[1]: x for x in manifest['files']}

    def rows(name):
        return list(read_csv(root / byfile[name]['file']))

    artifacts = rows('market_data_dataartifact')
    associations = rows('market_data_releaseartifact')
    datasets = rows('market_data_marketdataset')
    releases = rows('market_data_datasetrelease')
    artifact_by_hash = {x['sha256']: x for x in artifacts}
    rid_by_code = {
        d['code']: next(r['id'] for r in releases if r['dataset_id'] == d['id'])
        for d in datasets
    }
    existing = {
        (str(x['release_id']), str(x['artifact_id']), x['role']) for x in associations
    }
    positions = {}
    for x in associations:
        positions[(str(x['release_id']), x['role'])] = max(
            positions.get((str(x['release_id']), x['role']), -1), int(x['position'])
        )
    now = manifest['created_at']
    added = 0
    unresolved = []

    def link(code, path, checksum=None, role='source_input'):
        nonlocal added
        if code not in rid_by_code:
            return
        rel = index['paths'].get(path, path)
        p = root / rel
        if not p.is_file():
            unresolved.append({'dataset': code, 'missing_reference': path})
            return
        h = checksum or sha(p)
        if h not in artifact_by_hash:
            if sha(p) != h:
                raise ValueError('Lineage source checksum mismatch: ' + path)
            item = dict(
                id=str(identity('market_data_dataartifact', h)),
                sha256=h,
                storage_path=rel,
                kind=(
                    'quality_report'
                    if 'receipt' in p.name or '/reports/' in rel
                    else 'raw_source' if rel.startswith('data/raw/') else 'prepared'
                ),
                content_type='application/octet-stream',
                size_bytes=str(p.stat().st_size),
                original_filename=p.name,
                source_url=NULL,
                first_seen_at=now,
                retrieved_at=NULL,
                metadata=json.dumps(
                    {
                        'origin': 'preserved_source_or_receipt',
                        'alias_ledger': 'docs/data/DATA_RELOCATION_MANIFEST.csv',
                    }
                ),
            )
            artifacts.append(item)
            artifact_by_hash[h] = item
        aid = artifact_by_hash[h]['id']
        rid = rid_by_code[code]
        key = (str(rid), str(aid), role)
        if key in existing:
            return
        pos = positions.get((str(rid), role), -1) + 1
        positions[(str(rid), role)] = pos
        associations.append(
            dict(
                id=str(identity('market_data_releaseartifact', (rid, aid, role))),
                release_id=str(rid),
                artifact_id=str(aid),
                role=role,
                position=str(pos),
            )
        )
        existing.add(key)
        added += 1

    legacy = json.loads((root / 'market_import_drop/manifest.json').read_text())
    for d in legacy['datasets']:
        for a in d.get('input_artifacts', []):
            link(
                d['dataset_code'],
                'market_import_drop/' + a['relative_path'],
                a['sha256'],
                a.get('role', 'source_input'),
            )
    d2base = root / 'data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e'
    for d in json.loads((d2base / 'numerical/candidate_manifest.json').read_text())[
        'datasets'
    ]:
        for a in d.get('input_artifacts', []):
            link(d['dataset_code'], a['relative_path'], a['sha256'])
    d1original = 'data/raw/acquired/d1-4a1df79c1101e81fe2e0d897/'
    prov = json.loads(
        (root / index['paths'][d1original + 'provenance.json']).read_text()
    )
    hashes = {x['path']: x['sha256'] for x in prov['files']}
    d2 = json.loads((root / 'data/reports/acquired/manifest.json').read_text())
    for d in d2['spatial_datasets']:
        code = d['source_id']
        selected = prov['source_files'].get(code, [])
        if code.startswith('address_'):
            county = code.split('_')[1]
            selected = [
                p
                for key, ps in prov['source_files'].items()
                if 'address' in key
                for p in ps
                if '/' + county + '/' in p
            ]
        if code == 'utah_tax_areas_2025':
            selected = [
                p
                for key, ps in prov['source_files'].items()
                if 'tax_area_geometry' in key
                for p in ps
            ]
        for p in selected:
            link(code, d1original + p, hashes.get(p))
    for key, paths in prov['source_files'].items():
        if 'insurance' in key:
            for p in paths:
                link('insurance_hypothetical_2025', d1original + p, hashes.get(p))
    rp = root / 'data/reports/acquired/v4-fa705c1c85f0ef84a1f24149'
    registry = {
        x['sha256']: x['path']
        for x in json.loads((rp / 'ARTIFACT_REGISTRY.json').read_text())
    }
    for p in (rp / 'dataset_descriptors').glob('*.json'):
        d = json.loads(p.read_text())
        for a in d.get('inputs', []):
            link(d['dataset_code'], registry.get(a['sha256'], a['path']), a['sha256'])
    raw_metadata = {
        x['sha256']: x
        for p in (root / 'data/raw').glob('*/source_manifest.json')
        for x in json.loads(p.read_text())['files']
    }
    for x in artifacts:
        x['storage_path'] = index['paths'].get(x['storage_path'], x['storage_path'])
        native = raw_metadata.get(x['sha256'])
        if native:
            urls = [u for u in native['source_urls'] if len(u) <= 2048]
            if urls:
                x['source_url'] = urls[0]
            dates = []
            for v in native['acquisition_dates_from_receipts']:
                try:
                    d = datetime.fromisoformat(v.replace('Z', '+00:00'))
                    if d.tzinfo:
                        dates.append(d.isoformat())
                except (ValueError, TypeError, AttributeError):
                    pass
            if dates:
                x['retrieved_at'] = min(dates)
            m = json.loads(x['metadata'])
            m['raw_source_manifest'] = (
                '/'.join(native['path'].split('/')[:3]) + '/source_manifest.json'
            )
            if native.get('original_representation'):
                m['original_representation'] = native['original_representation']
            x['metadata'] = json.dumps(m, separators=(',', ':'))
    catalog = json.loads((root / manifest['schema_catalog']).read_text())
    tables = {t['name']: t for t in catalog['tables']}
    for name, objects in [
        ('market_data_dataartifact', artifacts),
        ('market_data_releaseartifact', associations),
    ]:
        p = root / byfile[name]['file']
        with (
            p.open('wb') as raw,
            gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
            io.TextIOWrapper(gz, encoding='utf-8', newline='') as f,
        ):
            w = csv.DictWriter(
                f,
                fieldnames=[c['name'] for c in tables[name]['columns']],
                lineterminator='\n',
            )
            w.writeheader()
            w.writerows(objects)
        byfile[name].update(sha256=sha(p), bytes=p.stat().st_size, records=len(objects))
    manifest['source_lineage_finalized'] = True
    manifest['file_validation_status'] = 'PENDING_METADATA_DELTA'
    dump(mp, manifest)
    subset = {
        'market_data_dataartifact',
        'market_data_datasource',
        'market_data_marketdataset',
        'market_data_datasetrelease',
        'market_data_releaseartifact',
    }
    delta = validate(root, subset)
    errors = list(delta['errors'])
    oldfiles = {
        x['table']: x
        for x in json.loads(
            (
                root / 'data/reports/consolidation/manifest_before_lineage.json'
            ).read_text()
        )['files']
    }
    unchanged = []
    for x in manifest['files']:
        name = x['table'].split('.')[1]
        if name in subset:
            continue
        if (
            x['sha256'] != oldfiles[x['table']]['sha256']
            or sha(root / x['file']) != x['sha256']
        ):
            errors.append('Unchanged file validation cannot be reused: ' + name)
        else:
            unchanged.append(x['table'])
    if unresolved:
        errors.append('Unresolved original lineage references: ' + str(len(unresolved)))
    metadata = json.loads(
        (root / 'docs/data/SQL_READY_METADATA_VALIDATION.json').read_text()
    )
    replacement = {x['table']: x for x in metadata['tables']}
    prior['tables'] = [replacement.get(x['table'], x) for x in prior['tables']]
    prior['errors'] = errors
    prior['status'] = 'PASS' if not errors else 'FAIL'
    prior['lineage_delta'] = {
        'status': prior['status'],
        'new_original_or_evidence_associations': added,
        'unresolved': unresolved,
        'fully_revalidated_metadata_tables': sorted(subset),
        'unchanged_full_row_validation_reused_after_sha256_check': unchanged,
        'source_parent_ids': 'Existing parent IDs retained; new artifact identities/associations validated for PK, unique keys and FK.',
        'redundant_archive_copies_reconciled': len(archive_aliases),
    }
    dump(resultpath, prior)
    manifest['file_validation_status'] = prior['status']
    dump(mp, manifest)
    dump(
        root / 'docs/data/LINEAGE_AND_DUPLICATE_RECONCILIATION.json',
        prior['lineage_delta'],
    )
    if errors:
        raise ValueError('Lineage enrichment validation failed: ' + str(errors))
    seal_fingerprints(root)


def seal_fingerprints(root):
    """Pin ordered actual provenance, scope and schema in each release identity."""
    out = root / 'data/sql_ready/v1'
    mp = out / 'manifest.json'
    manifest = json.loads(mp.read_text())
    if manifest.get('provenance_fingerprints_sealed'):
        return
    prior_path = root / 'docs/data/SQL_READY_VALIDATION.json'
    prior = json.loads(prior_path.read_text())
    if prior['status'] != 'PASS':
        raise ValueError('Refuse to seal failed files')
    entries = {x['table'].split('.')[1]: x for x in manifest['files']}
    hashes = {
        x['id']: x['sha256']
        for x in read_csv(root / entries['market_data_dataartifact']['file'])
    }
    datasets = {
        x['id']: x['code']
        for x in read_csv(root / entries['market_data_marketdataset']['file'])
    }
    dataset_kinds = {
        x['id']: x['payload_kind']
        for x in read_csv(root / entries['market_data_marketdataset']['file'])
    }
    associations = {}
    for x in read_csv(root / entries['market_data_releaseartifact']['file']):
        associations.setdefault(x['release_id'], []).append(
            (x['role'], int(x['position']), hashes[x['artifact_id']])
        )
    releases = list(read_csv(root / entries['market_data_datasetrelease']['file']))
    scope = sha(root / 'data/prepared/approved_municipalities.csv')
    for x in releases:
        payload = {
            'dataset': datasets[x['dataset_id']],
            'payload_kind': dataset_kinds[x['dataset_id']],
            'contract': x['contract_version'],
            'preparation': x['preparation_version'],
            'schema': manifest['schema_catalog_sha256'],
            'display_scope_reference_sha256': scope,
            'ordered_artifacts': sorted(associations[x['id']]),
        }
        x['release_fingerprint'] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
        ).hexdigest()
    target = root / entries['market_data_datasetrelease']['file']
    shutil.copy2(
        target,
        root / 'data/reports/consolidation/releases_before_provenance_seal.csv.gz',
    )
    with (
        target.open('wb') as raw,
        gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
        io.TextIOWrapper(gz, encoding='utf-8', newline='') as stream,
    ):
        w = csv.DictWriter(
            stream,
            fieldnames=entries['market_data_datasetrelease']['columns'],
            lineterminator='\n',
        )
        w.writeheader()
        w.writerows(releases)
    entries['market_data_datasetrelease'].update(
        sha256=sha(target), bytes=target.stat().st_size
    )
    manifest['provenance_fingerprints_sealed'] = True
    manifest['file_validation_status'] = 'PENDING_METADATA_DELTA'
    dump(mp, manifest)
    subset = {
        'market_data_dataartifact',
        'market_data_datasource',
        'market_data_marketdataset',
        'market_data_datasetrelease',
        'market_data_releaseartifact',
    }
    checked = validate(root, subset)
    errors = list(checked['errors'])
    for x in manifest['files']:
        if (
            x['table'].split('.')[1] not in subset
            and sha(root / x['file']) != x['sha256']
        ):
            errors.append('Full-row validation reuse failed: ' + x['table'])
    metadata = json.loads(
        (root / 'docs/data/SQL_READY_METADATA_VALIDATION.json').read_text()
    )
    replacement = {x['table']: x for x in metadata['tables']}
    prior['tables'] = [replacement.get(x['table'], x) for x in prior['tables']]
    prior['errors'] = errors
    prior['status'] = 'PASS' if not errors else 'FAIL'
    prior['provenance_fingerprint_seal'] = {
        'status': prior['status'],
        'release_count': len(releases),
        'basis': 'Dataset, contracts/preparation, exact catalog/scope hashes and ordered role/position/source SHA256; no publisher timestamp invented',
        'existing_release_and_dataset_ids_unchanged': True,
    }
    dump(prior_path, prior)
    manifest['file_validation_status'] = prior['status']
    dump(mp, manifest)
    if errors:
        raise ValueError('Provenance fingerprint seal failed')
