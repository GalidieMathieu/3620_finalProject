"""D2 negative cases and source-to-prepared invariants, using labelled synthetic fixtures."""

from collections import Counter
import csv
from decimal import Decimal
import json
from pathlib import Path

import pytest

pytest.importorskip(
    'pyogrio', reason='D2 requires the optional requirements-spatial.txt environment'
)

from northstar_data.export_bridge.common import (
    ExportError,
    sha256,
    write_json,
    write_rows,
)
from northstar_data.preparation.audit import (
    promote,
    source_files,
    verify_d1,
    verify_promoted,
)
from northstar_data.preparation.numerical import (
    NumericalWriter,
    decimal_value,
    observation,
    redfin_rows,
    tax_rows,
)
from northstar_data.preparation.relations import crosswalks, match_classification
from northstar_data.preparation.validation import validate_numeric

ROOT = Path(__file__).resolve().parents[2]
COLUMNS = (
    (ROOT / 'contracts/v1/observations.columns.txt').read_text().strip().split(',')
)


def seal(stage):
    write_json(stage / '02_validation/final_checks.json', {'tests': {'status': 'PASS'}})
    write_json(stage / '02_validation/dataset_reports/a.json', {'status': 'VERIFIED'})
    (stage / '01_downloads').mkdir(exist_ok=True)
    (stage / '01_downloads/a.csv').write_text('original source bytes\n')
    (stage / '01_downloads/incomplete.csv').write_text('partial\n')
    paths = sorted(p for p in stage.rglob('*') if p.is_file())
    index = [
        dict(
            path=p.relative_to(stage).as_posix(),
            sha256=sha256(p),
            bytes=p.stat().st_size,
        )
        for p in paths
    ]
    sources = [
        dict(
            source_id='a',
            status='VERIFIED',
            source_path='01_downloads/a.csv',
            qa_report='02_validation/dataset_reports/a.json',
        ),
        dict(
            source_id='bad',
            status='INCOMPLETE',
            source_path='01_downloads/incomplete.csv',
        ),
    ]
    manifest = dict(
        contract_version='northstar-acquisition-audit/v1',
        phase='D1',
        files=index,
        sources=sources,
        logical_source_count=2,
        status_counts={'VERIFIED': 1, 'INCOMPLETE': 1},
    )
    write_json(stage / 'manifest.json', manifest)
    sums = [f'{record["sha256"]}  {record["path"]}' for record in index] + [
        f'{sha256(stage/"manifest.json")}  manifest.json'
    ]
    checksum = stage / '02_validation/checksums/SHA256SUMS.txt'
    checksum.parent.mkdir(parents=True)
    checksum.write_text('\n'.join(sums) + '\n')
    return manifest


def test_d1_seal_and_selective_promotion_preserve_source_bytes(tmp_path):
    stage = tmp_path / 'stage'
    stage.mkdir()
    seal(stage)
    manifest, index = verify_d1(stage)
    destination = tmp_path / 'permanent'
    proof = promote(stage, destination, manifest, index)
    assert len(proof['sources']) == 1
    assert (destination / '01_downloads/a.csv').read_bytes() == (
        stage / '01_downloads/a.csv'
    ).read_bytes()
    assert not (destination / '01_downloads/incomplete.csv').exists()
    assert verify_promoted(destination)['source_files'] == {'a': ['01_downloads/a.csv']}
    (destination / '01_downloads/a.csv').write_text('corrupt')
    with pytest.raises(ExportError, match='checksum'):
        verify_promoted(destination)


@pytest.mark.parametrize('change', ['source', 'manifest', 'checksum', 'qa'])
def test_d1_tampering_is_rejected_before_promotion(tmp_path, change):
    seal(tmp_path)
    if change == 'source':
        (tmp_path / '01_downloads/a.csv').write_text('changed')
    if change == 'manifest':
        doc = json.loads((tmp_path / 'manifest.json').read_text())
        doc['phase'] = 'D0'
        write_json(tmp_path / 'manifest.json', doc)
    if change == 'checksum':
        (tmp_path / '02_validation/checksums/SHA256SUMS.txt').write_text(
            '0' * 64 + '  manifest.json\n'
        )
    if change == 'qa':
        write_json(
            tmp_path / '02_validation/dataset_reports/a.json', {'status': 'INCOMPLETE'}
        )
    with pytest.raises(ExportError):
        verify_d1(tmp_path)


@pytest.mark.parametrize('text', ['NaN', 'Infinity', '-Infinity', 'garbage'])
def test_nonfinite_or_invalid_values_are_not_serialized(text):
    with pytest.raises(ExportError):
        decimal_value(text)


def sample_observation(value='1.1234567890123', county='49057'):
    return observation(
        'fixture',
        'fixture_dataset',
        'fixture_metric',
        'census_county',
        county,
        'Synthetic County',
        'county',
        '2025-01-01',
        '2025-12-31',
        Decimal(value),
        'USD',
        'annual',
        'test_only',
        'not_applicable',
        dict(county_fips=county, property_specific_use_approved=False),
    )


def test_exact_decimal_zero_missing_and_contract_roundtrip(tmp_path):
    assert decimal_value('0') == Decimal(0)
    assert decimal_value('N/A') is None
    writer = NumericalWriter(tmp_path, tmp_path / 'prepared', COLUMNS)
    entry = writer.write('fixture', [sample_observation()], ['a'])
    assert entry['expected_observations'] == 1
    assert validate_numeric(tmp_path / entry['research_file'], COLUMNS, 1) == 1
    with (tmp_path / entry['research_file']).open(newline='') as stream:
        row = next(csv.DictReader(stream))
    assert row['value'] == '1.1234567890123'


def test_research_counties_and_whole_utah_are_preserved_but_not_local_candidates(
    tmp_path,
):
    writer = NumericalWriter(tmp_path, tmp_path / 'prepared', COLUMNS)
    entry = writer.write(
        'fixture',
        [sample_observation(county=fips) for fips in ['49057', '49049', '49003']],
        ['a'],
    )
    assert entry['expected_observations'] == 3
    assert entry['approved_scope_candidate_observations'] == 1


def test_duplicate_numerical_identity_fails(tmp_path):
    writer = NumericalWriter(tmp_path, tmp_path / 'prepared', COLUMNS)
    with pytest.raises(ExportError, match='Duplicate'):
        writer.write('fixture', [sample_observation(), sample_observation()], ['a'])


def test_wrong_header_order_and_nan_are_rejected(tmp_path):
    path = tmp_path / 'bad.csv'
    row = sample_observation()
    write_rows(path, list(reversed(COLUMNS)), [row])
    with pytest.raises(ExportError, match='19-column'):
        validate_numeric(path, COLUMNS, 1)
    row['value'] = 'NaN'
    write_rows(path, COLUMNS, [row])
    with pytest.raises(ExportError, match='Nonfinite'):
        validate_numeric(path, COLUMNS, 1)


def test_tax_namespaces_certified_proposed_adopted_and_missing_stay_distinct():
    rows = list(
        tax_rows(
            [
                dict(
                    county_number='15',
                    county_fips='49029',
                    tax_area_id='01A',
                    tax_area_extension='0000',
                    county_name='MORGAN',
                    certified_rate='0.001234',
                    proposed_rate='0.000000',
                    adopted_rate=None,
                    source_page=143,
                )
            ]
        )
    )
    assert [row['value'] for row in rows] == ['0.001234', '0.000000']
    assert {row['metric_code'] for row in rows} == {
        'utah_tax_certified_rate',
        'utah_tax_proposed_rate',
    }
    assert all(row['geography_code'] == '15:01A:0000' for row in rows)


def test_redfin_native_percent_scale_nsa_and_negative_quarantine(tmp_path):
    path = tmp_path / 'source.csv'
    row = {
        'LAST UPDATED': '2026-11-03',
        'FREQUENCY': 'Monthly',
        'PERIOD BEGIN': '2026-10-01',
        'PERIOD END': '2026-10-31',
        'REGION ID': '1',
        'REGION TYPE': 'County',
        'REGION NAME': 'Weber County, UT',
        'IS SEASONALLY ADJUSTED': 'true',
        'AVERAGE SALE TO LIST RATIO (%)': '98.51',
        'MEDIAN SALE PRICE NSA ($)': '500000.1234567890123',
        'OFF MARKET IN ONE WEEK': '-1',
        'NEW LISTINGS': 'NA',
    }
    write_rows(path, list(row), [row])
    counters = dict(
        metrics={}, source_rows=0, missing=Counter(), excluded=Counter(), quarantine=[]
    )
    result = list(redfin_rows(path, 'redfin_county_monthly', 'county', counters))
    assert (
        next(record['value'] for record in result if record['unit'] == 'percent')
        == '98.51'
    )
    assert (
        next(
            record['seasonal_adjustment']
            for record in result
            if record['unit'] == 'USD'
        )
        == 'not_seasonally_adjusted'
    )
    assert counters['excluded']['negative_adjusted_or_invalid_level_value'] == 1
    assert counters['missing']['NEW LISTINGS'] == 1


@pytest.mark.parametrize(
    'source,candidates,known,expected',
    [
        ('p1', ['p1'], {'p1': 1}, 'VERIFIED_IDENTIFIER_MATCH'),
        ('p1', ['p2'], {'p1': 1}, 'CONFLICTING_INFORMATION'),
        (None, ['p2'], {}, 'UNIQUE_SPATIAL_CANDIDATE'),
        ('p1', ['p1'], {'p1': 2}, 'AMBIGUOUS_MATCH'),
        (None, [], {}, 'UNMATCHED'),
    ],
)
def test_match_quality_never_implies_ownership(source, candidates, known, expected):
    assert match_classification(source, candidates, known) == expected


def test_geometry_preparation_retains_invalids_source_ids_and_eligibility(tmp_path):
    gpd = pytest.importorskip('geopandas')
    pytest.importorskip('pyogrio')
    from shapely.geometry import box, Polygon
    from northstar_data.preparation.spatial import prepare_spatial

    source = tmp_path / 'source.gpkg'
    frame = gpd.GeoDataFrame(
        dict(
            OBJECTID=[3, 5], PARCEL_ID=['duplicate', 'duplicate'], PARCEL_ADD=['', '']
        ),
        geometry=[box(1, 1, 2, 2), Polygon([(1, 1), (2, 2), (1, 2), (2, 1), (1, 1)])],
        crs=26912,
    )
    frame.to_file(source, driver='GPKG')
    report = prepare_spatial(
        tmp_path,
        tmp_path,
        tmp_path / 'out',
        'fixture',
        source,
        [3, 5],
        '49057',
        'basic',
        box(0, 0, 10, 10),
        None,
        'unknown',
    )
    assert (
        report['counts']['features'] == 2 and report['counts']['invalid_geometry'] == 1
    )
    assert report['duplicate_business_identifiers'] == 1
    result = gpd.read_file(tmp_path / report['path'])
    assert not result.ns_property_eligible.any()
    assert not result.geometry.iloc[1].is_valid
    assert set(result.ns_source_oid) == {'3', '5'}


def test_native_curve_driver_loss_is_rejected(tmp_path, monkeypatch):
    pytest.importorskip('geopandas')
    import geopandas as gpd
    import northstar_data.preparation.spatial as module

    folder = tmp_path / 'native'
    folder.mkdir()
    write_json(
        folder / 'features_000.json',
        {'features': [{'geometry': {'curveRings': [[1, 2]]}}]},
    )
    monkeypatch.setattr(
        module.pyogrio,
        'read_dataframe',
        lambda *a, **kw: gpd.GeoDataFrame(geometry=[None], crs=3857),
    )
    with pytest.raises(ExportError, match='dropped source geometry'):
        list(module.batches(folder))


def test_crosswalk_directions_use_distinct_native_keys_and_preserve_ratios(tmp_path):
    raw = tmp_path / 'raw'
    output = tmp_path / 'out'
    folder = raw / '01_downloads/rental_benchmarks/hud_api'
    forward = dict(
        zip='84001', geoid='49013', res_ratio=1, bus_ratio=0, oth_ratio=0, tot_ratio=1
    )
    reverse = dict(
        county='49013',
        geoid='84001',
        res_ratio=1,
        bus_ratio=0,
        oth_ratio=0,
        tot_ratio=1,
    )
    for name, row in [
        ('hud_zip_county_utah_latest', forward),
        ('hud_county_zip_utah_latest', reverse),
    ]:
        write_json(
            folder / (name + '.json'),
            dict(data=dict(year='2026', quarter='2', results=[row])),
        )
    reports = crosswalks(tmp_path, raw, output)
    assert [item['rows'] for item in reports] == [1, 1]
    with (tmp_path / reports[1]['path']).open(newline='') as stream:
        row = next(csv.DictReader(stream))
    assert row['postal_zip'] == '84001' and row['county_fips'] == '49013'
    assert row['ratio_origin_geography'] == '49013'
    reverse['tot_ratio'] = Decimal('0.25')
    # Source JSON is intentionally malformed for this separate negative case.
    reverse['tot_ratio'] = '0.25'
    write_json(
        folder / 'hud_county_zip_utah_latest.json',
        dict(data=dict(year='2026', quarter='2', results=[reverse])),
    )
    with pytest.raises(ExportError, match='directional total'):
        crosswalks(tmp_path, raw, output)
