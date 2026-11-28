"""Refresh per-file/product dispositions from the actual populated table files."""

from collections import Counter, defaultdict
import csv
import json

from .build import read_csv
from .storage import write_csv


def refresh(root):
    csv.field_size_limit(2**31 - 1)
    docs = root / 'docs/data'
    manifest = json.loads((root / 'data/sql_ready/v1/manifest.json').read_text())
    if manifest['file_validation_status'] != 'PASS':
        raise ValueError('Mapping reports require final validated files')
    files = {x['table'].split('.')[1]: root / x['file'] for x in manifest['files']}
    datasets = {x['id']: x for x in read_csv(files['market_data_marketdataset'])}
    codes = {k: x['code'] for k, x in datasets.items()}
    releases = {x['id']: x for x in read_csv(files['market_data_datasetrelease'])}
    series = {
        x['id']: codes[x['dataset_id']]
        for x in read_csv(files['market_data_marketseries'])
    }
    artifacts = {x['id']: x for x in read_csv(files['market_data_dataartifact'])}
    by_hash = {x['sha256']: x for x in artifacts.values()}
    links = list(read_csv(files['market_data_releaseartifact']))
    layers = {
        codes[releases[x['release_id']]['dataset_id']]: x
        for x in read_csv(files['market_data_spatial_layer'])
    }
    observed = Counter(
        series[x['series_id']] for x in read_csv(files['market_data_marketobservation'])
    )
    segments = (
        Counter(
            series[x['series_id']]
            for x in read_csv(files['market_data_housing_segment'])
        )
        if 'market_data_housing_segment' in files
        else Counter()
    )
    acquisitions = (
        Counter(
            codes[x['dataset_id']]
            for x in read_csv(files['market_data_acquisition_event'])
        )
        if 'market_data_acquisition_event' in files
        else Counter()
    )
    prior = list(read_csv(docs / 'DATASET_DISPOSITIONS.csv'))
    specs = {x['dataset']: x for x in prior}
    empty = {key: '' for key in prior[0]}
    for did, d in datasets.items():
        code = d['code']
        if code not in specs:
            a = artifacts[layers[code]['artifact_id']]
            specs[code] = dict(
                empty,
                dataset=code,
                prepared_input=a['storage_path'],
                prepared_sha256=a['sha256'],
                definition=d['description'],
                rights=json.loads(d['configuration']).get(
                    'rights', 'UNKNOWN_NOT_PERMISSION'
                ),
                original_records_examined=layers[code]['feature_count'],
                original_count_claim=layers[code]['feature_count'],
                disposition='FILE_READY_NATIVE_REFERENCE_REPRESENTATION_NO_PROPERTY_APPROVAL',
            )
        s = specs[code]
        targets = set(filter(None, s['target_tables'].split('|')))
        targets.update(
            {
                'market_data_datasource',
                'market_data_marketdataset',
                'market_data_datasetrelease',
                'market_data_dataartifact',
                'market_data_releaseartifact',
            }
        )
        if observed[code]:
            targets.update(
                {
                    'market_data_marketobservation',
                    'market_data_marketseries',
                    'market_data_marketmetric',
                    'market_data_geography',
                }
            )
            s['import_observations'] = observed[code]
        if segments[code]:
            targets.add('market_data_housing_segment')
        if acquisitions[code]:
            targets.add('market_data_acquisition_event')
        if code in layers:
            targets.update({'market_data_spatial_layer', 'market_data_spatial_feature'})
            s['spatial_features'] = layers[code]['feature_count']
        if code.startswith('ugrc_') or code == 'fema_utah_county_risk_reference':
            targets.update({'market_data_geography', 'market_data_geography_feature'})
            s['disposition'] = (
                'FILE_READY_REFERENCE_GEOMETRY_NATIVE_IDENTIFIERS_CANDIDATE_LINKS_NO_PROPERTY_APPROVAL'
            )
        if code == 'fema_utah_county_risk_reference':
            s['original_records_examined'] = 29
        if code == 'hud_fmr_area_fy2027_backlog':
            s.update(
                disposition='FILE_READY_FISCAL_AREA_POLICY_BENCHMARK_NOT_CURRENT_ASKING_RENT',
                original_records_examined=20,
            )
        if code.startswith('fhfa_uad_'):
            s['disposition'] = (
                'RESEARCH_ARTIFACT_NATIVE_UNIT_AND_SUPPRESSION_SEMANTICS_NOT_CLEARED_FOR_SCALAR_USE'
            )
        s['target_tables'] = '|'.join(sorted(targets))
        s['housing_segment_records'] = segments[code]
        s['acquisition_context_records'] = acquisitions[code]
    fields = sorted({key for x in specs.values() for key in x})
    write_csv(
        docs / 'DATASET_DISPOSITIONS.csv',
        [{key: x.get(key, '') for key in fields} for x in specs.values()],
        fields,
    )
    consumers = defaultdict(set)
    for x in links:
        consumers[artifacts[x['artifact_id']]['sha256']].add(
            codes[releases[x['release_id']]['dataset_id']]
        )
    ledger = list(read_csv(docs / 'DATA_RELOCATION_MANIFEST.csv'))
    index = json.loads((root / 'data/relocation_index.json').read_text())['paths']
    for x in ledger:
        h = x['sha256']
        targets = {'market_data_dataartifact'} if h in by_hash else set()
        outputs = set()
        for code in consumers[h]:
            s = specs[code]
            targets.update(s['target_tables'].split('|'))
            source = s['prepared_input']
            if source and index.get(source, source) != x['final_destination']:
                outputs.add(source)
        outputs.update(
            files[t].relative_to(root).as_posix() for t in targets if t in files
        )
        x['target_table'] = (
            '|'.join('public.' + t for t in sorted(targets) if t)
            or 'NOT_APPLICABLE_NO_DIRECT_IMPORT_ARCHIVED_CODE_OR_EVIDENCE'
        )
        x['derived_outputs'] = '|'.join(sorted(outputs))
        if x['original_path'] == 'data/prepared/fhfa_state.csv':
            x['disposition'] = (
                'PRESERVED_RESEARCH_STATE_HPI_BLOCKED_BY_EXISTING_STATEWIDE_SCOPE_POLICY'
            )
        if 'tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv' in x['original_path']:
            x['disposition'] = (
                'PRESERVED_PARTIAL_TRANSCRIPTION_QUARANTINED_COMPLETE_OFFICIAL_SOURCE_USED_SEPARATELY'
            )
        if '/approved_scope_candidates/' in x['original_path']:
            x['disposition'] = (
                'HISTORICAL_DERIVED_SCOPE_SUBSET_NOT_DOUBLE_IMPORTED_CANONICAL_FULL_RESEARCH_REUSED'
            )
    write_csv(docs / 'DATA_RELOCATION_MANIFEST.csv', ledger)
    per_hash = {x['sha256']: x for x in ledger}
    for p in (root / 'data/raw').glob('*/source_manifest.json'):
        source = json.loads(p.read_text())
        for x in source['files']:
            row = per_hash[x['sha256']]
            x['related_postgres_tables'] = row['target_table'].split('|')
            x['derived_output_references'] = (
                row['derived_outputs'].split('|') if row['derived_outputs'] else []
            )
        p.write_text(json.dumps(source, indent=2) + '\n', encoding='utf-8')
    # Preserve the original architecture's complete baseline product map as a
    # separate reconciliation, rather than assuming V4 superseded those products.
    catalog = json.loads((root / manifest['schema_catalog']).read_text())
    historical = []
    for x in catalog['dataset_mappings']:
        s = specs.get(x['dataset_id'])
        historical.append(
            {
                'kind': x['kind'],
                'dataset_id': x['dataset_id'],
                'original_input': x['input_path'],
                'final_input': index.get(x['input_path'], x['input_path']),
                'prior_design_status': x['status'],
                'current_projection': (
                    s['disposition']
                    if s
                    else 'PRESERVED_PRIOR_SOURCE_REFERENCE_SUBSET_OR_BLOCKED_PRODUCT; see original status'
                ),
                'original_target_tables': '|'.join(x['target_tables']),
                'current_canonical_files': '|'.join(
                    files[t].relative_to(root).as_posix()
                    for t in x['target_tables']
                    if s and t in files
                ),
                'dedup_or_scope_note': x.get(
                    'dedup',
                    x.get(
                        'limitation',
                        'Preserved source/exclusion record; no duplicate import.',
                    ),
                ),
            }
        )
    write_csv(docs / 'HISTORICAL_PRODUCT_DISPOSITIONS.csv', historical)
