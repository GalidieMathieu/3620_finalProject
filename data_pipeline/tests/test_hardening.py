"""Regression tests use synthetic fixtures ONLY; never count as live-source validation."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from northstar_data import cli
from northstar_data.acquire import AcquisitionError, fetch_acs, fetch_geojson
from northstar_data.config import ACS_VARIABLES
from northstar_data.normalize import SchemaError, census, fhfa, fred, zillow
from northstar_data.quality import inspect_observations


def _csv(tmp_path, name, content):
    p = tmp_path / name
    p.write_text(content, encoding='utf-8')
    return p


def test_fred_does_not_guess_wrong_series_column(tmp_path):
    p = _csv(tmp_path, 'fred_mortgage30us.csv', 'DATE,CPIAUCSL\n2026-10-01,300\n')
    with pytest.raises(SchemaError, match='exact MORTGAGE30US'):
        fred(p)


def test_fred_duplicate_week_rejected(tmp_path):
    p = _csv(
        tmp_path,
        'fred_mortgage30us.csv',
        'DATE,MORTGAGE30US\n2026-10-29,6.3\n2026-10-29,6.4\n',
    )
    with pytest.raises(SchemaError, match='duplicate'):
        fred(p)


def test_zillow_non_month_end_header_rejected(tmp_path):
    p = _csv(
        tmp_path,
        'zhvi_metro.csv',
        'RegionID,RegionName,2026-09-29\n1,"Ogden, UT",300000\n',
    )
    with pytest.raises(SchemaError, match='month-end'):
        zillow(p)


def test_zillow_out_of_scope_results_rejected(tmp_path):
    p = _csv(
        tmp_path,
        'zhvi_metro.csv',
        'RegionID,RegionName,2026-09-30\n1,"Spokane, WA",400000\n',
    )
    with pytest.raises(SchemaError, match='No in-scope'):
        zillow(p)


def test_zillow_duplicate_region_id_rejected(tmp_path):
    p = _csv(
        tmp_path,
        'zori_metro.csv',
        'RegionID,RegionName,2026-09-30\n1,"Ogden, UT",2000\n1,"Logan, UT",1200\n',
    )
    with pytest.raises(SchemaError, match='Duplicate Zillow RegionIDs'):
        zillow(p)


def test_city_state_filter_does_not_relabel_idaho_as_utah(tmp_path):
    p = _csv(
        tmp_path,
        'zhvi_city.csv',
        'RegionID,RegionName,State,2026-09-30\n1,Provo,UT,400000\n2,Provo,ID,300000\n',
    )
    out = zillow(p, {'city_names': {'provo'}, 'zip_codes': set()})
    assert len(out) == 1 and out.iloc[0]['geo_id'] == '1'


def test_fhfa_metro_rejects_identically_named_non_ut_places(tmp_path):
    p = _csv(
        tmp_path,
        'fhfa_metro.csv',
        'MSA,Year,Quarter,Index\n"Ogden, UT",2025,1,100\n"Logan, OH",2025,1,150\n"Logan, UT-ID",2025,1,200\n',
    )
    out = fhfa(p)
    assert set(out['geo_name']) == {'Ogden, UT', 'Logan, UT-ID'}
    assert set(out['value']) == {100, 200}


def test_fhfa_unrecognized_quarter_field_fails_not_rename(tmp_path):
    p = _csv(tmp_path, 'fhfa_state.csv', 'state,year,month,index\nUT,2025,4,100\n')
    with pytest.raises(SchemaError, match='year/quarter'):
        fhfa(p)


def test_quality_zero_vacant_units_is_valid(tmp_path):
    p = tmp_path / 'acs_2024_counties.json'
    cols = (
        ['NAME']
        + [v + suf for v in ACS_VARIABLES for suf in ('E', 'M')]
        + ['state', 'county']
    )
    data = {'NAME': 'Morgan County, Utah', 'state': '49', 'county': '029'}
    for var in ACS_VARIABLES:
        data[var + 'E'], data[var + 'M'] = ('0' if var == 'DP04_0003' else '1200'), '50'
    p.write_text(json.dumps([cols, [data[k] for k in cols]]))
    out = census(p)
    quality = inspect_observations(out, 'acs_2024_counties')
    assert quality['invalid_nonpositive'] == 0
    assert quality['invalid_negative_counts'] == 0
    assert quality['status'] == 'PREPARED_AND_TESTED'


def test_quality_negative_cpi_fails_gate(tmp_path):
    p = _csv(tmp_path, 'fred_cpiaucsl.csv', 'DATE,CPIAUCSL\n2026-09-01,-1\n')
    quality = inspect_observations(fred(p), 'fred_cpiaucsl')
    assert quality['invalid_nonpositive'] == 1
    assert quality['status'] == 'FAILED_QUALITY_GATE'


def test_quality_missing_zillow_value_preserved_as_warning(tmp_path):
    p = _csv(
        tmp_path,
        'zhvi_metro.csv',
        'RegionID,RegionName,2026-08-31,2026-09-30\n1,"Ogden, UT",,400000\n',
    )
    out = zillow(p)
    assert out['value'].isna().sum() == 1
    quality = inspect_observations(out, 'zhvi_metro')
    assert quality['status'] == 'PREPARED_WITH_WARNINGS'
    assert quality['missing_value_observations'] == 1


def test_quality_duplicate_row_fails_gate(tmp_path):
    p = _csv(tmp_path, 'fred_cpiaucsl.csv', 'DATE,CPIAUCSL\n2026-10-01,330\n')
    frame = fred(p)
    frame = pd.concat([frame, frame], ignore_index=True)
    quality = inspect_observations(frame, 'fred_cpiaucsl')
    assert quality['duplicates'] == 1
    assert quality['status'] == 'FAILED_QUALITY_GATE'


def test_offline_pipeline_end_to_end_valid_export(tmp_path):
    raw = tmp_path / '01_raw_data'
    raw.mkdir()
    _csv(
        raw,
        'fred_mortgage30us.csv',
        'observation_date,MORTGAGE30US\n2026-10-29,6.25\n2026-11-05,6.22\n',
    )
    result = cli.run(tmp_path, collect=False, only=['fred_mortgage30us'])
    record = next(r for r in result['records'] if r['source_id'] == 'fred_mortgage30us')
    assert record['status'] == 'prepared_from_unverified_local_original'
    output = tmp_path / record['prepared_path']
    assert len(pd.read_csv(output)) == 2
    assert hashlib.sha256(output.read_bytes()).hexdigest() == record['prepared_sha256']
    assert result['complete_live_datasets_prepared_this_run'] == 0
    assert (tmp_path / record['quality_path']).is_file()


def test_invalid_quality_gate_never_exports_csv(tmp_path):
    raw = tmp_path / '01_raw_data'
    raw.mkdir()
    _csv(raw, 'fred_cpiaucsl.csv', 'DATE,CPIAUCSL\n2026-01-01,-99\n')
    result = cli.run(tmp_path, collect=False, only=['fred_cpiaucsl'])
    record = next(r for r in result['records'] if r['source_id'] == 'fred_cpiaucsl')
    assert record['status'] == 'quality_gate_failed_no_export'
    assert not (tmp_path / '02_prepared_data/fred_cpiaucsl.csv').exists()
    quality = json.loads((tmp_path / record['quality_path']).read_text())
    assert quality['status'] == 'FAILED_QUALITY_GATE'


def test_unrecognized_zillow_source_does_not_export(tmp_path):
    raw = tmp_path / '01_raw_data'
    raw.mkdir()
    _csv(
        raw, 'zhvi_city.csv', 'RegionID,RegionName,State,2026-09-30\n1,Lehi,UT,400000\n'
    )
    result = cli.run(tmp_path, collect=False, only=['zhvi_city'])
    record = next(r for r in result['records'] if r['source_id'] == 'zhvi_city')
    assert record['status'] == 'preparation_failed'
    assert 'coverage required' in record['detail']
    assert not (tmp_path / '02_prepared_data/zhvi_city.csv').exists()


def test_only_unknown_source_is_rejected(tmp_path):
    with pytest.raises(ValueError, match='Unknown source'):
        cli.run(tmp_path, only=['not_a_source'])


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeCensusSession:
    def __init__(self, payload):
        self.payload = payload
        self.called_with = None

    def get(self, url, params=None, timeout=None):
        self.called_with = (url, params)
        return FakeResponse(self.payload)


def test_census_acquisition_validates_schema_no_secret_written(tmp_path):
    cols = (
        ['NAME']
        + [v + suf for v in ACS_VARIABLES for suf in ('E', 'M')]
        + ['state', 'county']
    )
    data = {'NAME': 'Weber County, Utah', 'state': '49', 'county': '057'}
    for v in ACS_VARIABLES:
        data[v + 'E'], data[v + 'M'] = '1000', '20'
    rows = []
    for i in range(29):
        item = dict(data)
        item['county'] = f'{i+1:03d}'
        rows.append([item[c] for c in cols])
    fake = FakeCensusSession([cols] + rows)
    key = 'not_real_credential_' + 'f' * 40
    result = fetch_acs('acs_2024_counties', tmp_path, session=fake, api_key=key)
    saved = Path(result['file']).read_text()
    assert 'Weber County, Utah' in saved
    assert key not in saved
    assert key not in json.dumps(result)
    assert (
        fake.called_with[1]['key'] == key
    )  # TLS-only request parameter, not persisted
    assert result['rows'] == 29


def test_census_acquisition_rejects_missing_moe_without_saving(tmp_path):
    cols = ['NAME', 'DP03_0062E', 'state', 'county']
    fake = FakeCensusSession([cols, ['Weber County, Utah', '80000', '49', '057']])
    with pytest.raises(AcquisitionError, match='exact requested variables'):
        fetch_acs('acs_2024_counties', tmp_path, session=fake, api_key='DUMMY')
    assert not (tmp_path / '01_raw_data/acs_2024_counties.json').exists()


class FakeGISSession:
    def __init__(self, duplicate=False):
        self.duplicate = duplicate
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append(dict(params))
        if params.get('returnIdsOnly') == 'true':
            return FakeResponse({'objectIds': [1, 2]})
        ids = [int(v) for v in params['objectIds'].split(',')]
        if self.duplicate:
            ids = [1, 1]
        return FakeResponse(
            {
                'type': 'FeatureCollection',
                'features': [
                    {
                        'type': 'Feature',
                        'id': i,
                        'properties': {'OBJECTID': i, 'NAME': 'UNIT'},
                        'geometry': {
                            'type': 'Polygon',
                            'coordinates': [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]],
                        },
                    }
                    for i in ids
                ],
            }
        )


def test_geojson_collector_checks_complete_id_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr('northstar_data.acquire.time.sleep', lambda _: None)
    fake = FakeGISSession()
    result = fetch_geojson(
        'gis_counties', tmp_path, session=fake, chunk_size=1, minimum_features=1
    )
    content = json.loads(Path(result['file']).read_text())
    assert result['features'] == 2 and len(content['features']) == 2
    assert len(fake.calls) == 3


def test_geojson_collector_rejects_duplicate_ids(tmp_path, monkeypatch):
    monkeypatch.setattr('northstar_data.acquire.time.sleep', lambda _: None)
    fake = FakeGISSession(duplicate=True)
    with pytest.raises(AcquisitionError):
        fetch_geojson(
            'gis_counties', tmp_path, session=fake, chunk_size=2, minimum_features=1
        )
    assert not (tmp_path / '01_raw_data/gis_counties.geojson').exists()


def test_per_source_dns_failure_does_not_block_other_source(tmp_path, monkeypatch):
    def probe(hosts):
        return {
            h: {
                'status': (
                    'dns_resolved' if h == 'fred.stlouisfed.org' else 'dns_unavailable'
                )
            }
            for h in hosts
        }

    def fetch(name, root, session):
        p = Path(root) / '01_raw_data' / f'{name}.csv'
        p.write_text('DATE,CPIAUCSL\n2026-09-01,330.0\n')
        return {
            'file': str(p),
            'retrieved_at_utc': '2026-11-08T20:00:00+00:00',
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        }

    monkeypatch.setattr(cli, '_dns_probe', probe)
    monkeypatch.setattr(cli, 'fetch_file', fetch)
    result = cli.run(tmp_path, collect=True, only=['fred_cpiaucsl', 'zhvi_metro'])
    states = {r['source_id']: r['status'] for r in result['records']}
    assert states['fred_cpiaucsl'] == 'prepared_and_tested'
    assert (
        states['zhvi_metro'] == 'preparation_failed'
    )  # download attempted despite local DNS failure
    assert result['complete_live_datasets_prepared_this_run'] == 1


def test_city_boundary_review_flag_prevents_automatic_customer_approval(tmp_path):
    path = _csv(
        tmp_path,
        'zhvi_city.csv',
        'RegionID,RegionName,State,2026-09-30\n1,Provo,UT,400000\n2,Lehi,UT,500000\n',
    )
    g = {
        'city_names': {'provo', 'lehi'},
        'zip_codes': set(),
        'source_provenance_verified': True,
        'cities': [
            {'city_name': 'Provo', 'customer_allowed': True},
            {'city_name': 'Lehi', 'customer_allowed': False},
        ],
    }
    out = zillow(path, g).set_index('geo_name')
    assert bool(out.loc['Provo', 'customer_coverage'])
    assert not bool(out.loc['Lehi', 'customer_coverage'])
    assert bool(out.loc['Lehi', 'boundary_review_required'])


def test_partial_zip_is_preserved_but_not_certified_for_customer_use(tmp_path):
    path = _csv(
        tmp_path,
        'zori_zip.csv',
        'RegionID,RegionName,2026-09-30\n1,84043,1999\n2,84601,1599\n',
    )
    geo = {
        'zip_codes': {'84043', '84601'},
        'city_names': set(),
        'source_provenance_verified': True,
        'zip_overlaps': [
            {'zip': '84043', 'customer_allowed_without_manual_review': True},
            {'zip': '84601', 'customer_allowed_without_manual_review': False},
        ],
    }
    out = zillow(path, geo).set_index('geo_name')
    assert bool(out.loc['84043', 'customer_coverage'])
    assert not bool(out.loc['84601', 'customer_coverage'])
    assert bool(out.loc['84601', 'boundary_review_required'])


def test_official_county_fips_name_mismatch_is_rejected(tmp_path):
    from shapely.geometry import box, mapping
    from northstar_data.geography import build_coverage

    names = ['Weber', 'Davis', 'Salt Lake', 'Morgan', 'Utah']
    fips = ['49057', '49011', '49035', '49029', '49049']
    counties = []
    for i, (name, code) in enumerate(zip(names, fips)):
        counties.append(
            {
                'type': 'Feature',
                'id': i,
                'properties': {'NAME': name, 'FIPS_STR': code},
                'geometry': mapping(box(i, 40, i + 1, 41)),
            }
        )
    counties[0]['properties']['FIPS_STR'] = '49999'
    c = tmp_path / 'c.geojson'
    m = tmp_path / 'm.geojson'
    c.write_text(json.dumps({'type': 'FeatureCollection', 'features': counties}))
    m.write_text(json.dumps({'type': 'FeatureCollection', 'features': []}))
    with pytest.raises(ValueError, match='FIPS contradiction'):
        build_coverage(c, m)


def test_gis_acquisition_rejects_truncated_list(tmp_path, monkeypatch):
    monkeypatch.setattr('northstar_data.acquire.time.sleep', lambda _: None)
    with pytest.raises(AcquisitionError, match='low official GIS feature count'):
        fetch_geojson('gis_counties', tmp_path, session=FakeGISSession())


def test_acs_acquisition_rejects_truncated_statewide_list(tmp_path):
    cols = (
        ['NAME']
        + [v + suf for v in ACS_VARIABLES for suf in ('E', 'M')]
        + ['state', 'county']
    )
    data = {'NAME': 'Weber County, Utah', 'state': '49', 'county': '057'}
    for v in ACS_VARIABLES:
        data[v + 'E'], data[v + 'M'] = '1000', '50'
    fake = FakeCensusSession([cols, [data[k] for k in cols]])
    with pytest.raises(
        AcquisitionError, match='statewide geography list unexpectedly small'
    ):
        fetch_acs('acs_2024_counties', tmp_path, session=fake, api_key='DUMMY')


def test_tax_pdf_parser_resets_county_at_outside_section(monkeypatch, tmp_path):
    from northstar_data.tax_rates import tax_rates_2025_pdf
    import pdfplumber

    class Page:
        def __init__(self, content):
            self.content = content

        def extract_text(self, x_tolerance=1):
            return self.content

    class PDF:
        pages = [
            Page(
                'MORGAN COUNTY\nTotal for Tax Area 007 - 0000 0.008310 0.008298 0.008298\n'
                'CACHE COUNTY\nTotal for Tax Area 008 - 0000 0.008000 0.008000 0.008000\n'
            ),
            Page(
                'SALT LAKE COUNTY\nTotal for Tax Area 010 - 0000 0.012000 0.012000 0.012000\n'
            ),
        ]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return None

    monkeypatch.setattr(pdfplumber, 'open', lambda _: PDF())
    result = tax_rates_2025_pdf(tmp_path / 'dummy.pdf')
    assert set(result['county_name']) == {'Morgan', 'Salt Lake'}
    assert set(result['tax_area_code']) == {'007 - 0000', '010 - 0000'}


def test_tax_pdf_parser_rejects_duplicate_area(monkeypatch, tmp_path):
    from northstar_data.tax_rates import tax_rates_2025_pdf
    import pdfplumber

    class Page:
        def extract_text(self, x_tolerance=1):
            return (
                'MORGAN COUNTY\nTotal for Tax Area 007 - 0000 0.008310 0.008298 0.008298\n'
                'Total for Tax Area 007 - 0000 0.008310 0.008298 0.008298\n'
            )

    class PDF:
        pages = [Page()]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return None

    monkeypatch.setattr(pdfplumber, 'open', lambda _: PDF())
    with pytest.raises(SchemaError, match='Duplicate tax areas'):
        tax_rates_2025_pdf(tmp_path / 'dummy.pdf')


def test_provenance_survives_offline_incremental_rerun(tmp_path, monkeypatch):
    def good_hosts(hosts):
        return {h: {'status': 'dns_resolved'} for h in hosts}

    def mock_fetch(name, root, session):
        p = Path(root) / '01_raw_data' / f'{name}.csv'
        p.write_text('DATE,CPIAUCSL\n2026-09-01,330.0\n')
        return {
            'file': str(p),
            'retrieved_at_utc': '2026-11-08T20:00:00+00:00',
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        }

    monkeypatch.setattr(cli, '_dns_probe', good_hosts)
    monkeypatch.setattr(cli, 'fetch_file', mock_fetch)
    first = cli.run(tmp_path, collect=True, only=['fred_cpiaucsl'])
    row = next(x for x in first['records'] if x['source_id'] == 'fred_cpiaucsl')
    assert row['provenance_verified_against_current_hash'] is True
    assert row['status'] == 'prepared_and_tested'
    second = cli.run(tmp_path, collect=False, only=['fred_cpiaucsl'])
    again = next(x for x in second['records'] if x['source_id'] == 'fred_cpiaucsl')
    assert again['provenance_verified_against_current_hash'] is True
    assert again['source_retrieved_at_utc'] == '2026-11-08T20:00:00+00:00'
    from verify_package import manifest

    m = manifest(tmp_path)
    assert m['official_original_files_present'] == 1
    assert m['live_source_datasets_prepared'] == 1


def test_unverified_synthetic_raw_not_marked_live(tmp_path):
    raw = tmp_path / '01_raw_data'
    raw.mkdir()
    _csv(raw, 'fred_cpiaucsl.csv', 'DATE,CPIAUCSL\n2026-09-01,330.0\n')
    report = cli.run(tmp_path, collect=False, only=['fred_cpiaucsl'])
    record = next(x for x in report['records'] if x['source_id'] == 'fred_cpiaucsl')
    assert record['status'] == 'prepared_from_unverified_local_original'
    from verify_package import manifest

    m = manifest(tmp_path)
    assert m['source_named_raw_files_present'] == 1
    assert m['official_original_files_present'] == 0
    assert m['live_source_datasets_prepared'] == 0


def test_zip_packager_verifies_crc_and_member_hashes(tmp_path):
    import zipfile
    from create_archive import create

    root = tmp_path / 'Northstar_Market_Data'
    root.mkdir()
    (root / '05_documentation').mkdir()
    (root / '05_documentation' / 'README.md').write_text(
        'Offline, fixture-only smoke package'
    )
    archive = tmp_path / 'result.zip'
    result = create(root, archive)
    assert result['crc_passed'] and result['sha256_member_hashes_passed']
    with zipfile.ZipFile(archive) as z:
        manifest_data = json.loads(z.read('Northstar_Market_Data/manifest.json'))
        assert manifest_data['official_original_files_present'] == 0
        assert manifest_data['live_source_datasets_prepared'] == 0
        assert manifest_data['file_count'] == 2  # README plus prepackage verification
        assert all(chr(92) not in item['path'] for item in manifest_data['files'])
        assert {item['path'] for item in manifest_data['files']} == {
            name.removeprefix('Northstar_Market_Data/')
            for name in z.namelist()
            if not name.endswith('/manifest.json')
        }


def test_zip_packager_rejects_credentials(tmp_path):
    from create_archive import create

    root = tmp_path / 'private'
    root.mkdir()
    (root / 'notes.txt').write_text('CENSUS_API_KEY=' + 'a' * 40)
    with pytest.raises(ValueError, match='possible credentials'):
        create(root, tmp_path / 'result.zip')
    assert not (tmp_path / 'result.zip').exists()


def test_impossible_fred_mortgage_rate_blocks_export(tmp_path):
    raw = tmp_path / '01_raw_data'
    raw.mkdir()
    _csv(raw, 'fred_mortgage30us.csv', 'DATE,MORTGAGE30US\n2026-10-01,-2\n')
    result = cli.run(tmp_path, collect=False, only=['fred_mortgage30us'])
    record = next(x for x in result['records'] if x['source_id'] == 'fred_mortgage30us')
    assert record['status'] == 'quality_gate_failed_no_export'
    assert not (tmp_path / '02_prepared_data/fred_mortgage30us.csv').exists()
    quality = json.loads((tmp_path / record['quality_path']).read_text())
    assert quality['invalid_mortgage_rate_values'] == 1
