from northstar_data.layout import data_dir
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box, mapping
from northstar_data.acquire import safe_url, fetch_acs, AcquisitionError
from northstar_data.normalize import zillow, fred, census, fhfa, SchemaError
from northstar_data.quality import inspect_observations, inspect_tax
from northstar_data.geography import build_coverage
from northstar_data.tax_rates import normalize_tax_excerpt
from northstar_data.config import ACS_VARIABLES


def test_redact_secret_but_preserve_public_query():
    assert (
        safe_url('https://example.org/data?id=CPIAUCSL&key=SECRET')
        == 'https://example.org/data?id=CPIAUCSL'
    )


def test_metro_zhvi_and_quality(tmp_path):
    p = tmp_path / 'zhvi_metro.csv'
    pd.DataFrame(
        {
            'RegionID': ['1', '2', '3'],
            'RegionName': ['Ogden, UT', 'Logan, UT', 'Spokane, WA'],
            '2026-07-31': [100, 200, 333],
            '2026-08-31': [120, np.nan, 333],
            '2026-09-30': [170, 210, 333],
        }
    ).to_csv(p, index=False)
    out = zillow(p)
    assert len(out) == 6
    assert out['geo_name'].unique().tolist() == ['Ogden, UT', 'Logan, UT']
    assert out.loc[out['geo_name'].eq('Logan, UT'), 'research_only'].all()
    assert (out['geographic_precision'] == 'metro_proxy_not_exact_city').all()
    rep = inspect_observations(out, 'zhvi_metro', [3, 5])
    assert rep['missing_by_column']['value'] == 1
    assert rep['suspicious_monthly_growth_gt_30_pct'] == 1
    assert rep['duplicates'] == 0


def test_city_and_zip_fail_closed(tmp_path):
    p = tmp_path / 'zori_city.csv'
    pd.DataFrame(
        {
            'RegionID': ['1', '2'],
            'RegionName': ['Lehi', 'Springville'],
            'State': ['UT', 'UT'],
            '2026-09-30': [2100, 1800],
        }
    ).to_csv(p, index=False)
    with pytest.raises(SchemaError):
        zillow(p)
    out = zillow(p, {'city_names': {'lehi'}, 'zip_codes': set()})
    assert len(out) == 1 and out.iloc[0].geo_name == 'Lehi'
    q = tmp_path / 'zori_zip.csv'
    pd.DataFrame(
        {
            'RegionID': ['12', '13'],
            'RegionName': ['84043', '84663'],
            '2026-09-30': [1800, 2000],
        }
    ).to_csv(q, index=False)
    with pytest.raises(SchemaError):
        zillow(q)
    assert len(zillow(q, {'zip_codes': {'84043'}, 'city_names': {'lehi'}})) == 1


def test_fred_percent_vs_fraction(tmp_path):
    p = tmp_path / 'fred_mortgage30us.csv'
    p.write_text('observation_date,MORTGAGE30US\n2026-10-29,6.35\n2026-11-05,6.50\n')
    out = fred(p)
    assert out['unit'].unique().tolist() == ['percent_not_fraction']
    assert out['value'].iloc[0] == 6.35
    assert inspect_observations(out, 'fred_mortgage30us')['invalid_nonpositive'] == 0


def test_fred_cpi_missing_periods(tmp_path):
    p = tmp_path / 'fred_cpiaucsl.csv'
    p.write_text('observation_date,CPIAUCSL\n2026-01-01,326.1\n2026-03-01,329.0\n')
    rep = inspect_observations(fred(p), 'fred_cpiaucsl')
    assert rep['temporal_gaps'] == 1
    assert rep['zillow_non_month_end_dates'] == 0


def test_acs_moe_vintage_and_partial_county(tmp_path):
    cols = (
        ['NAME']
        + [key + suf for key in ACS_VARIABLES for suf in ('E', 'M')]
        + ['state', 'county']
    )

    def row(name, c):
        data = {'NAME': name, 'state': '49', 'county': c}
        for key in ACS_VARIABLES:
            data[key + 'E'] = '1234'
            data[key + 'M'] = '56'
        return [data[k] for k in cols]

    p = tmp_path / 'acs_2024_counties.json'
    p.write_text(
        json.dumps(
            [
                cols,
                row('Weber County, Utah', '057'),
                row('Utah County, Utah', '049'),
                row('Cache County, Utah', '005'),
            ]
        )
    )
    out = census(p)
    assert len(out) == 12
    assert set(out.geo_name) == {'Weber County, Utah', 'Utah County, Utah'}
    assert out['margin_of_error_90pct'].eq(56).all()
    assert (
        out.loc[out.geo_name.eq('Utah County, Utah'), 'customer_coverage']
        .eq(False)
        .all()
    )
    assert out['survey_reference_year'].eq(2024).all()


def test_fhfa_index_quarterly(tmp_path):
    p = tmp_path / 'fhfa_state.csv'
    p.write_text('state,yr,period,index_nsa\nUT,2024,1,345.2\nCA,2024,1,777.7\n')
    out = fhfa(p)
    assert len(out) == 1 and out.iloc[0].value == 345.2
    assert 'index' in out.iloc[0].unit and out.iloc[0].time_frequency == 'quarterly'
    assert out.iloc[0].date.month == 3


def test_geo_counties_and_provo_cutoff(tmp_path):
    def feature(name, rect, i):
        return {
            'type': 'Feature',
            'id': i,
            'properties': {'NAME': name},
            'geometry': mapping(box(*rect)),
        }

    countries = [
        feature('Weber', (0, 42, 1, 43), 1),
        feature('Davis', (0, 41.5, 1, 42), 2),
        feature('Salt Lake', (0, 41, 1, 41.5), 3),
        feature('Morgan', (1, 41.5, 2, 42), 4),
        feature('Utah', (0, 39.5, 1, 41), 5),
    ]
    cities = [feature('Provo', (0.2, 40.1, 0.4, 40.3), 6)]
    for i, name in enumerate(
        ['Lehi', 'American Fork', 'Pleasant Grove', 'Lindon', 'Orem'], 7
    ):
        cities.append(feature(name, (0.1, 40.35, 0.2, 40.4), i))
    cities.append(feature('Springville', (0.2, 39.7, 0.35, 40.0), 12))
    c = tmp_path / 'counties.geojson'
    m = tmp_path / 'cities.geojson'
    c.write_text(json.dumps({'type': 'FeatureCollection', 'features': countries}))
    m.write_text(json.dumps({'type': 'FeatureCollection', 'features': cities}))
    scope = build_coverage(c, m)
    assert abs(scope['cutoff_latitude'] - 40.1) < 1e-8
    assert 'provo' in scope['city_names']
    assert 'springville' not in scope['city_names']
    assert len(scope['cities']) == 6


def test_official_morgan_tax_excerpt():
    root = Path(__file__).resolve().parents[2]
    df = normalize_tax_excerpt(
        data_dir(root, '01_raw_data') / 'browser_transcribed_Morgan_excerpt_2025.txt'
    )
    assert len(df) == 4
    assert (
        df.loc[df.tax_area_code.eq('007 - 0000'), 'rate_final_adopted'].iloc[0]
        == 0.008298
    )
    assert (
        df.loc[df.tax_area_code.eq('009 - 0000'), 'rate_final_adopted'].iloc[0]
        == 0.014745
    )
    r = inspect_tax(df)
    assert r['duplicates'] == 0 and r['invalid_rates'] == 0


def test_missing_census_key(tmp_path, monkeypatch):
    monkeypatch.delenv('CENSUS_API_KEY', raising=False)
    with pytest.raises(AcquisitionError, match='CENSUS_API_KEY'):
        fetch_acs('acs_2024_counties', tmp_path)
