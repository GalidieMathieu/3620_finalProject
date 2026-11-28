"""Protection against loss, rounding and broken keys in offline consolidation."""

import csv
import gzip
import json
from pathlib import Path

import pytest

from northstar_data.consolidation.build import exact_numeric, identity
from northstar_data.consolidation.storage import is_raw, safe_url, sha
from northstar_data.consolidation.validation import validate
from northstar_data.layout import resolve_reference


def test_exact_numeric_rejects_rounding_and_nonfinite():
    assert exact_numeric('0.123456789012345678') == '0.123456789012345678'
    assert exact_numeric('0.1234567890123456789') is None
    assert exact_numeric('0.123456789012345678000') is not None
    assert exact_numeric('10000000000000000') is None
    assert exact_numeric('NaN') is None
    assert exact_numeric('Infinity') is None
    assert exact_numeric('') is None
    assert exact_numeric('0') == '0'


def test_stable_ids_distinguish_tables_and_keys():
    assert identity('a', '001') == identity('a', '001')
    assert identity('a', '001') != identity('a', '1')
    assert identity('a', '001') != identity('b', '001')
    assert 0 < identity('a', '001') < 2**63


def test_origin_classification_excludes_receipts_and_test_sources():
    assert is_raw('data/raw/acquired/v4/snapshot/01_raw_downloads/native.csv')
    assert not is_raw('data/raw/acquired/d1/03_preview/derived.csv')
    assert not is_raw('data/raw/acquired/d1/01_downloads/a.receipt.json')
    assert not is_raw('data/raw/acquired/d1/01_downloads/fixtures/native.csv')


def test_relocation_resolves_only_explicit_safe_alias(tmp_path):
    (tmp_path / 'data').mkdir()
    target = tmp_path / 'data/native.csv'
    target.write_text('original')
    (tmp_path / 'data/relocation_index.json').write_text(
        json.dumps(
            {
                'paths': {
                    'data/raw/old.csv': 'data/native.csv',
                    'bad.csv': '../escape.csv',
                }
            }
        )
    )
    assert resolve_reference(tmp_path, 'data/raw/old.csv') == target
    assert (
        resolve_reference(tmp_path, 'unregistered.csv') == tmp_path / 'unregistered.csv'
    )
    with pytest.raises(ValueError):
        resolve_reference(tmp_path, '../escape.csv')
    with pytest.raises(ValueError):
        resolve_reference(tmp_path, 'bad.csv')


def test_url_metadata_redacts_credentials():
    text = safe_url(
        'https://user:password@example.org/data?api_key=secret&series=CPI#private'
    )
    assert 'secret' not in text and 'password' not in text and 'user:' not in text
    assert 'series=CPI' in text


@pytest.mark.parametrize(
    'defect', [None, 'foreign_key', 'duplicate_unique', 'invalid_boolean', 'text_width']
)
def test_full_file_contract_catches_constraint_defects(tmp_path, defect):
    repository = Path(__file__).resolve().parents[2]
    cat = json.loads(
        (repository / 'docs/architecture/postgre/SCHEMA_CATALOG.json').read_text()
    )
    names = ['market_data_datasource', 'market_data_marketdataset']
    cat['tables'] = [x for x in cat['tables'] if x['name'] in names]
    cpath = tmp_path / 'docs/architecture/postgre/SCHEMA_CATALOG.json'
    cpath.parent.mkdir(parents=True)
    cpath.write_text(json.dumps(cat))
    rows = {
        names[0]: [
            {
                'id': '1',
                'code': 'source',
                'name': 'Source',
                'homepage_url': 'https://example.org',
                'documentation_url': '\\N',
                'terms_url': '\\N',
                'access_method': 'local',
                'created_at': '2026-11-14T00:00:00+00:00',
            }
        ],
        names[1]: [
            {
                'id': '2',
                'source_id': '1',
                'code': 'dataset',
                'name': 'Dataset',
                'description': 'native',
                'source_url': '\\N',
                'methodology_url': '\\N',
                'configuration': '{}',
                'active': 'true',
                'last_checked_at': '\\N',
                'payload_kind': 'numerical',
            }
        ],
    }
    if defect == 'foreign_key':
        rows[names[1]][0]['source_id'] = '999'
    if defect == 'duplicate_unique':
        rows[names[0]].append(dict(rows[names[0]][0], id='3'))
    if defect == 'invalid_boolean':
        rows[names[1]][0]['active'] = 'yes'
    if defect == 'text_width':
        rows[names[1]][0]['code'] = 'x' * 161
    entries = []
    for table in cat['tables']:
        name = table['name']
        path = tmp_path / 'data/sql_ready/v1/public' / f'{name}.csv.gz'
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, 'wt', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=[x['name'] for x in table['columns']])
            w.writeheader()
            w.writerows(rows[name])
        entries.append(
            {
                'table': 'public.' + name,
                'file': path.relative_to(tmp_path).as_posix(),
                'sha256': sha(path),
                'records': len(rows[name]),
            }
        )
    manifest = {
        'schema_catalog': cpath.relative_to(tmp_path).as_posix(),
        'schema_catalog_sha256': sha(cpath),
        'files': entries,
    }
    mp = tmp_path / 'data/sql_ready/v1/manifest.json'
    mp.write_text(json.dumps(manifest))
    result = validate(tmp_path)
    assert (result['status'] == 'PASS') == (defect is None)
