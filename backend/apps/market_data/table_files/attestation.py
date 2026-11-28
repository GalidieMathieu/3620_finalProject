"""Verify existing evidence and write supplemental manifests, never reprepare facts.

Each prepared artifact is the actual immutable shared table file. Its release
manifest explicitly scopes the rows through the recorded FK path and exact count.
No per-dataset file or publisher manifest is invented.
"""
from collections import Counter, defaultdict
import hashlib
import csv
import gzip
import json
from pathlib import Path

from .contracts import amendment, classify_instrument, sha

VERSION = 'northstar-table-attestation/v1.1'
NULL = '\\N'


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False) + '\n').encode()


def rows(root, entry):
    csv.field_size_limit(32 * 1024 * 1024)
    path = (root / entry['file']).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Unsafe table path')
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        yield from csv.DictReader(stream)


def verify_files(root, manifest):
    for entry in manifest['files']:
        path = root / entry['file']
        if sha(path) != entry['sha256'] or path.stat().st_size != entry['bytes']:
            raise ValueError('Changed canonical file: ' + entry['file'])


def supplemental_links(root, manifest, releases):
    """Independently verify generated evidence, then expose supplemental rows.

    Returned rows supplement the sealed files; they do not overwrite them.
    Full source byte verification occurs in build and again before DB ingestion.
    """
    delta = amendment(root)
    index = json.loads((root / 'data/reports/database_foundation/attestations_v1_1/index.json').read_text())
    if index['sealed_manifest_sha256'] != sha(root / 'data/sql_ready/v1/manifest.json'):
        raise ValueError('Attestations refer to a different sealed manifest')
    if index['schema_amendment_sha256'] != sha(root / 'contracts/sql_ready/v1_1/schema_amendment.json'):
        raise ValueError('Attestation schema amendment changed')
    by_id = {row['id']: row for row in releases}
    entries = {entry['table']: entry for entry in manifest['files']}
    def read_original_rows(short):
        return list(rows(root, entries['public.market_data_' + short]))
    datasets = {row['id']: row for row in read_original_rows('marketdataset')}
    sources = {row['id']: row for row in read_original_rows('datasource')}
    originals = {row['id']: row for row in read_original_rows('dataartifact')}
    original_links = defaultdict(list)
    for link in read_original_rows('releaseartifact'):
        original_links[link['release_id']].append(link)
    observation_counts = Counter(row['release_id'] for row in rows(root,entries['public.market_data_marketobservation']))
    if len(index['releases']) != len(by_id) or {x['release_id'] for x in index['releases']} != set(by_id):
        raise ValueError('Incomplete/duplicate supplemental release inventory')
    artifacts, associations = {}, []
    def register(path, checksum, kind, size):
        # Stable export-local IDs; importing into nonempty targets is prohibited.
        ident = str(int(hashlib.sha256(('attestation:' + checksum).encode()).hexdigest()[:15], 16))
        value = {'id': ident, 'sha256': checksum, 'storage_path': path, 'kind': kind,
                 'content_type': 'application/json' if kind == 'manifest' else 'application/gzip',
                 'size_bytes': str(size), 'original_filename': Path(path).name,
                 'source_url': NULL, 'first_seen_at': manifest['created_at'], 'retrieved_at': NULL,
                 'metadata': json.dumps({'adapter_contract': VERSION, 'publication_approved': False})}
        if checksum in artifacts and artifacts[checksum] != value:
            raise ValueError('Ambiguous shared artifact descriptor')
        artifacts[checksum] = value
        return ident
    for item in index['releases']:
        relative = item['manifest_file']
        path = (root / relative).resolve()
        if not path.is_relative_to(root / 'data/reports/database_foundation/attestations_v1_1') or sha(path) != item['sha256']:
            raise ValueError('Unsafe or changed supplemental manifest')
        doc = json.loads(path.read_text())
        original = by_id[item['release_id']]
        if doc['release'] != original or doc['dataset']['id'] != original['dataset_id']:
            raise ValueError('Changed release identity in attestation')
        if doc['dataset'] != datasets[original['dataset_id']] or doc['source'] != sources[doc['dataset']['source_id']]:
            raise ValueError('Publisher/dataset metadata differs from sealed evidence')
        if item['eligible_for_finalization'] != doc['eligible_for_finalization'] or item['prepared_tables'] != doc['prepared_tables']:
            raise ValueError('Supplemental index differs from its manifest')
        if doc['dataset']['payload_kind'] == 'numerical' and doc['eligible_for_finalization'] != bool(observation_counts[original['id']]):
            raise ValueError('Eligibility differs from actual SQL-ready scalar rows')
        expected_links=sorted(original_links[original['id']],key=lambda link:(link['role'],int(link['position'])))
        if len(expected_links) != len(doc['source_lineage']):
            raise ValueError('Original source links were lost or fabricated')
        for expected_link, actual_link in zip(expected_links,doc['source_lineage']):
            if any(actual_link.get(key)!=value for key,value in expected_link.items()):
                raise ValueError('Original source association changed')
            expected_artifact=originals[expected_link['artifact_id']]
            if any(actual_link['artifact'].get(key)!=value for key,value in expected_artifact.items()):
                raise ValueError('Original source artifact descriptor changed')
        expected_role = delta['payload_roles'][doc['dataset']['payload_kind']]
        if not doc['eligible_for_finalization']:
            if doc['dataset']['payload_kind'] != 'numerical' or any(t['table'] == 'public.market_data_marketobservation' for t in doc['prepared_tables']):
                raise ValueError('Only zero-observation numerical evidence can remain pending')
            expected_role = 'prepared_reference'
        if doc['payload_role'] != expected_role:
            raise ValueError('Wrong payload-specific artifact role')
        if doc['publication_approved'] is not False or doc['usage_restriction'] != 'research_only':
            raise ValueError('Attestation cannot authorize publication or erase restrictions')
        if not doc['source_lineage'] or doc['source']['id'] != doc['dataset']['source_id']:
            raise ValueError('Missing source/release lineage')
        manifest_id = register(relative, item['sha256'], 'manifest', path.stat().st_size)
        artifacts[item['sha256']]['metadata'] = json.dumps({
            'adapter_contract': VERSION, 'release_id': original['id'],
            'release_fingerprint': original['release_fingerprint'],
            'payload_kind': doc['dataset']['payload_kind'], 'publication_approved': False,
            'eligible_for_finalization': doc['eligible_for_finalization'],
            'selected_tables': {t['table']: t['selected_rows'] for t in doc['prepared_tables']},
            'prepared_sha256s': [t['sha256'] for t in doc['prepared_tables']],
            'original_lineage_sha256': hashlib.sha256('\n'.join(
                link['artifact_id'] + ':' + link['artifact']['sha256'] + ':' + link['role'] + ':' + link['position']
                for link in doc['source_lineage']).encode()).hexdigest(),
        })
        selected = [(manifest_id, 'manifest', 0)]
        seen = set()
        for position, table in enumerate(doc['prepared_tables']):
            entry = entries[table['table']]
            if any(table[key] != entry[key] for key in ('file', 'sha256', 'records', 'columns', 'bytes')):
                raise ValueError('Prepared table descriptor diverges from sealed file')
            if table['table'] in seen or table['release_id'] != original['id'] or table['selected_rows'] < 1:
                raise ValueError('Invalid scoped prepared payload')
            seen.add(table['table'])
            prepared_id = register(entry['file'], entry['sha256'], 'prepared', entry['bytes'])
            selected.append((prepared_id, doc['payload_role'], position))
        if not seen:
            raise ValueError('Missing prepared payload')
        for artifact_id, role, position in selected:
            identity = ':'.join((original['id'], artifact_id, role))
            associations.append({'id': str(int(hashlib.sha256(identity.encode()).hexdigest()[:15], 16)),
                                 'release_id': original['id'], 'artifact_id': artifact_id,
                                 'role': role, 'position': str(position)})
    return list(artifacts.values()), associations


def build(root):
    root = Path(root).resolve()
    manifest = json.loads((root / 'data/sql_ready/v1/manifest.json').read_text())
    delta = amendment(root)
    if sha(root / manifest['schema_catalog']) != manifest['schema_catalog_sha256']:
        raise ValueError('Changed sealed catalog')
    verify_files(root, manifest)
    files = {f['table'].split('.')[1]: f for f in manifest['files']}
    def small(name):
        return list(rows(root, files['market_data_' + name]))
    datasets = {r['id']: r for r in small('marketdataset')}
    releases = small('datasetrelease')
    rid = {r['dataset_id']: r['id'] for r in releases}
    sources = {r['id']: r for r in small('datasource')}
    artifacts = {r['id']: r for r in small('dataartifact')}
    links = defaultdict(list)
    for row in small('releaseartifact'):
        links[row['release_id']].append(row)
    aliases = json.loads((root / 'data/relocation_index.json').read_text())['paths']
    verified = {}
    for artifact in artifacts.values():
        relative = artifact['storage_path']
        visited = set()
        while not (root / relative).is_file() and relative in aliases and relative not in visited:
            visited.add(relative)
            relative = aliases[relative]
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError('Missing retained artifact: ' + artifact['storage_path'])
        if sha(path) != artifact['sha256'] or path.stat().st_size != int(artifact['size_bytes']):
            raise ValueError('Retained evidence mismatch: ' + relative)
        verified[artifact['id']] = {**artifact, 'resolved_storage_path': relative}
    print('Verified existing source/prepared evidence:', len(verified), flush=True)
    cache = root / '.cache/database-foundation'
    cache.mkdir(parents=True, exist_ok=True)
    (cache / 'verified_artifacts.json').write_bytes(canonical(verified))
    for row in small('instrument'):
        classify_instrument(row, delta)
    # Explicit ownership paths. All ID maps are release identities, never guessed geography.
    maps = {'dataset_id': rid, 'series_id': {}, 'layer_id': {}, 'policy_id': {}, 'match_id': {}, 'group_id': {}, 'feature_id': {}}
    geography_links = small('geography_feature')
    wanted_features = {r['feature_id'] for r in geography_links}
    counts = defaultdict(Counter)
    paths = {}
    rules = {
        'marketseries': ('dataset_id', 'id', 'series_id'),
        'acquisition_event': ('dataset_id', None, None),
        'housing_segment': ('series_id', None, None),
        'instrument_series': ('series_id', None, None),
        'coverage_policy': ('release_id', 'id', 'policy_id'),
        'coverage_rule': ('policy_id', None, None),
        'spatial_layer': ('release_id', 'id', 'layer_id'),
        'spatial_feature': ('layer_id', None, None),
        'geography_feature': ('feature_id', None, None),
        'marketobservation': ('release_id', None, None),
        'address_parcel_match': ('release_id', 'id', 'match_id'),
        'address_parcel_candidate': ('match_id', None, None),
        'parcel_tax_group': ('release_id', 'id', 'group_id'),
        'parcel_tax_candidate_key': ('group_id', None, None),
        'zip_county_crosswalk': ('release_id', None, None),
        'tax_nomenclature': ('release_id', None, None),
    }
    for entry in sorted(manifest['files'], key=lambda f: f['import_sequence']):
        short = entry['table'].split('market_data_', 1)[1]
        if short not in rules:
            continue
        field, save, map_name = rules[short]
        paths[entry['table']] = field
        total = 0
        for row in rows(root, entry):
            owner = row[field] if field == 'release_id' else maps[field][row[field]]
            counts[owner][entry['table']] += 1
            if save:
                maps[map_name][row[save]] = owner
            if short == 'spatial_feature' and row['id'] in wanted_features:
                maps['feature_id'][row['id']] = owner
            total += 1
        if total != entry['records']:
            raise ValueError('Row count changed: ' + entry['table'])
        print('Attested ownership:', short, total, flush=True)
    (cache / 'ownership_counts.json').write_bytes(canonical({'counts': counts, 'paths': paths}))
    out = root / 'data/reports/database_foundation/attestations_v1_1'
    out.mkdir(parents=True, exist_ok=True)
    result = []
    for release in releases:
        dataset = datasets[release['dataset_id']]
        source = sources[dataset['source_id']]
        selected = []
        for table, count in sorted(counts[release['id']].items()):
            entry = files[table.split('.')[1]]
            selected.append({**entry, 'selected_rows': count, 'ownership_key': paths[table], 'release_id': release['id']})
        # An artifact-only reference (FEMA) is kept as metadata evidence, not fake risk facts.
        eligible = dataset['payload_kind'] != 'numerical' or counts[release['id']]['public.market_data_marketobservation'] > 0
        mode = 'relational_rows' if eligible else 'retained_research_metadata'
        if not selected:
            if not links[release['id']]:
                raise ValueError('Release has no verified payload: ' + dataset['code'])
            mode = 'retained_artifact_reference'
            selected = [{**files['market_data_dataartifact'], 'selected_rows': len({r['artifact_id'] for r in links[release['id']]}),
                         'ownership_key': 'releaseartifact.artifact_id', 'release_id': release['id']}]
        provenance = [{**link, 'artifact': verified[link['artifact_id']]}
                      for link in sorted(links[release['id']], key=lambda x: (x['role'], int(x['position'])))]
        if not provenance:
            raise ValueError('Missing source lineage for ' + dataset['code'])
        document = {
            'contract_version': VERSION, 'sealed_manifest_sha256': sha(root / 'data/sql_ready/v1/manifest.json'),
            'sealed_catalog_sha256': manifest['schema_catalog_sha256'],
            'schema_amendment_sha256': sha(root / 'contracts/sql_ready/v1_1/schema_amendment.json'),
            'source': source, 'dataset': dataset, 'release': release,
            'payload_role': delta['payload_roles'][dataset['payload_kind']] if eligible else 'prepared_reference', 'payload_mode': mode,
            'eligible_for_finalization': eligible,
            'disposition': 'ELIGIBLE_VALIDATED_RESEARCH' if eligible else 'RETAINED_PENDING_NO_ELIGIBLE_SCALAR_ROWS',
            'prepared_tables': selected, 'source_lineage': provenance,
            'publication_approved': False, 'usage_restriction': 'research_only',
            'identity_policy': 'Original release fingerprint retained; this is supplemental verified adapter evidence, not a publisher manifest.',
        }
        path = out / (release['release_fingerprint'] + '.json')
        content = canonical(document)
        if path.exists() and path.read_bytes() != content:
            raise ValueError('Refusing to replace an existing attestation')
        if not path.exists():
            path.write_bytes(content)
        result.append({'release_id': release['id'], 'dataset_code': dataset['code'], 'payload_kind': dataset['payload_kind'],
                       'manifest_file': str(path.relative_to(root)).replace('\\', '/'), 'sha256': sha(path),
                       'payload_role': document['payload_role'], 'prepared_tables': selected,
                       'eligible_for_finalization': eligible, 'disposition': document['disposition']})
    receipt = {'contract_version': VERSION, 'status': 'PASS', 'releases': result,
               'verified_existing_artifacts': len(verified), 'sealed_manifest_sha256': sha(root / 'data/sql_ready/v1/manifest.json'),
               'schema_amendment_sha256': sha(root / 'contracts/sql_ready/v1_1/schema_amendment.json'),
               'database_finalization_executed': False}
    (out / 'index.json').write_bytes(canonical(receipt))
    return receipt
