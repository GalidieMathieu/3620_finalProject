"""Independent raw-to-prepared reconciliation and geographic review of live files."""

from northstar_data.layout import data_dir, resolve_legacy_path, resolve_existing_path
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from shapely.geometry import shape
from shapely.ops import unary_union
from northstar_data.config import ACS_VARIABLES, FULL_COUNTIES, SOURCES


def audit(root, report_dir=None):
    root = Path(root).resolve()
    raw = data_dir(root, '01_raw_data')
    prep = data_dir(root, '02_prepared_data')
    source_reports = data_dir(root, '03_quality_reports')
    reports = Path(report_dir).resolve() if report_dir is not None else source_reports
    reports.mkdir(parents=True, exist_ok=True)
    results = {}
    errors = []
    summary = []
    prov = json.loads((source_reports / 'source_provenance.json').read_text())
    for source, record in prov.items():
        p = resolve_legacy_path(root, record['raw_path'])
        assert hashlib.sha256(p.read_bytes()).hexdigest() == record['sha256'], source
        record['bytes'] = p.stat().st_size
        record['original_representation'] = (
            'assembled_GeoJSON_from_preserved_HTTP_pages'
            if source.startswith('gis')
            else (
                'reformatted_JSON_from_preserved_HTTP_body'
                if source.startswith('acs')
                else 'original_HTTP_response_bytes'
            )
        )
    (reports / 'source_provenance.json').write_text(json.dumps(prov, indent=2))
    for p in sorted(prep.glob('*.csv')):
        if p.stem not in SOURCES:
            continue
        d = pd.read_csv(p, dtype={'geo_id': str}, keep_default_na=True)
        if 'value' not in d:
            continue
        key = ['source_id', 'metric', 'geo_id', 'date']
        assert not d.duplicated(key).any(), p.name
        v = pd.to_numeric(d.value, errors='coerce')
        assert np.isfinite(v.dropna()).all(), p.name
        assert pd.to_datetime(d.date, errors='coerce').notna().all(), p.name
        quality = json.loads((source_reports / (p.stem + '_quality.json')).read_text())
        summary.append(
            {
                'source_id': p.stem,
                'rows': len(d),
                'geographies': d.geo_id.nunique(),
                'date_min': d.date.min(),
                'date_max': d.date.max(),
                'missing_values': int(v.isna().sum()),
                'duplicate_keys': int(d.duplicated(key).sum()),
                'outliers_flagged': quality.get(
                    'suspicious_monthly_growth_gt_30_pct', 0
                ),
                'prepared_sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
            }
        )
        actual = d.set_index(['geo_id', 'date']).value
        if p.stem.startswith(('zhvi', 'zori')):
            x = pd.read_csv(
                resolve_existing_path(raw / p.name),
                dtype={'RegionID': str, 'RegionName': str},
                low_memory=False,
            )
            x = x[x.RegionID.isin(d.geo_id)]
            dates = [c for c in x if len(c) == 10 and c[4] == '-' and c[7] == '-']
            expected = x.set_index('RegionID')[dates].stack(future_stack=True)
            expected.index.names = ['geo_id', 'date']
            expected = expected.sort_index()
            a = actual.sort_index()
            assert a.index.equals(expected.index) and np.allclose(
                a, expected, equal_nan=True
            ), p.name
            for c in [
                'SizeRank',
                'RegionType',
                'StateName',
                'State',
                'Metro',
                'CountyName',
            ]:
                if c in x:
                    assert c in d, p.name + ' metadata dropped: ' + c
            results[p.stem] = {
                'all_selected_raw_cells_reconciled': True,
                'raw_regions': len(
                    pd.read_csv(
                        resolve_existing_path(raw / p.name), usecols=['RegionID']
                    )
                ),
                'selected_regions': len(x),
                'monthly_columns': len(dates),
            }
        elif p.stem.startswith('fred'):
            x = pd.read_csv(resolve_existing_path(raw / p.name))
            exp = pd.to_numeric(x.iloc[:, 1], errors='coerce')
            assert len(d) == len(x) and np.allclose(d.value, exp, equal_nan=True)
            results[p.stem] = {
                'all_raw_values_reconciled': True,
                'missing_dates': x.loc[exp.isna(), x.columns[0]].tolist(),
            }
        elif p.stem.startswith('fhfa'):
            names = (
                ['geo_name', 'year', 'quarter', 'value']
                if p.stem.endswith('state')
                else [
                    'geo_name',
                    'geo_id',
                    'year',
                    'quarter',
                    'value',
                    'standard_error',
                ]
            )
            x = pd.read_csv(
                resolve_existing_path(raw / p.name),
                header=None,
                names=names,
                dtype=str,
                keep_default_na=False,
            )
            x = x[x.geo_name.isin(d.geo_name)].copy()
            x['date'] = (
                pd.PeriodIndex.from_fields(
                    year=x.year.astype(int), quarter=x.quarter.astype(int), freq='Q'
                )
                .to_timestamp(how='end')
                .normalize()
                .strftime('%Y-%m-%d')
            )
            if 'geo_id' not in x:
                x['geo_id'] = x.geo_name
            expected = (
                pd.to_numeric(x.value.replace('-', np.nan))
                .set_axis(pd.MultiIndex.from_frame(x[['geo_id', 'date']]))
                .sort_index()
            )
            a = actual.sort_index()
            assert a.index.equals(expected.index) and np.allclose(
                a, expected, equal_nan=True
            )
            if 'standard_error' in x:
                sd = (
                    pd.to_numeric(
                        x.standard_error.str.strip()
                        .str.strip('()')
                        .str.strip()
                        .replace('-', np.nan)
                    )
                    .set_axis(pd.MultiIndex.from_frame(x[['geo_id', 'date']]))
                    .sort_index()
                )
                assert np.allclose(
                    d.set_index(['geo_id', 'date']).index_standard_error.sort_index(),
                    sd,
                    equal_nan=True,
                )
            results[p.stem] = {
                'all_selected_values_and_available_standard_errors_reconciled': True
            }
        elif p.stem.startswith('acs'):
            payload = json.loads(
                resolve_existing_path(raw / (p.stem + '.json')).read_text()
            )
            x = pd.DataFrame(payload[1:], columns=payload[0])
            assert set(x.state) == {'49'}
            idfield = 'county' if p.stem.endswith('counties') else 'place'
            x['geo_id'] = (
                ('0500000US' if idfield == 'county' else '1600000US')
                + x.state
                + x[idfield]
            )
            assert x.geo_id.nunique() == len(x)
            if idfield == 'county':
                assert set(x.county) == {f'{n:03}' for n in range(1, 58, 2)}
            x = x.set_index('geo_id')
            matched = 0
            for variable, (metric, unit) in ACS_VARIABLES.items():
                t = d[d.metric == metric].set_index('geo_id')
                base = x.loc[t.index]
                for col, suffix in [('value', 'E'), ('margin_of_error_90pct', 'M')]:
                    expect = pd.to_numeric(base[variable + suffix], errors='raise')
                    expect = expect.mask(expect < 0)
                    assert np.allclose(t[col], expect, equal_nan=True)
                    assert np.allclose(
                        pd.to_numeric(t[col + '_raw'], errors='coerce'),
                        pd.to_numeric(base[variable + suffix], errors='coerce'),
                        equal_nan=True,
                    )
                matched += len(t)
            results[p.stem] = {
                'statewide_raw_geographies': len(x),
                'all_selected_estimates_and_MOEs_reconciled': True,
                'selected_metric_rows': matched,
                'source_sentinel_counts': {
                    str(k): int(v)
                    for k, v in pd.Series(
                        [
                            v
                            for row in payload[1:]
                            for v in row[1:-2]
                            if v is not None and str(v).startswith('-')
                        ]
                    )
                    .value_counts()
                    .items()
                },
            }
    # Preserve response bodies and prove their relationship to assembled API originals.
    http = json.loads((source_reports / 'http_response_provenance.json').read_text())
    for r in http:
        assert (
            hashlib.sha256(
                resolve_legacy_path(root, r['raw_path']).read_bytes()
            ).hexdigest()
            == r['sha256']
        )
    for name in ['gis_counties', 'gis_municipal', 'gis_zips']:
        records = [
            r for r in http if r['source_url'].startswith(SOURCES[name].url + '/query?')
        ]
        documents = [
            json.loads(resolve_legacy_path(root, r['raw_path']).read_bytes())
            for r in records
        ]
        ids = [v for v in documents if 'objectIds' in v][-1]['objectIds']
        pages = [v for v in documents if v.get('type') == 'FeatureCollection']
        features = [f for page in pages for f in page['features']]
        assembly = json.loads(
            resolve_existing_path(raw / (name + '.geojson')).read_text()
        )['features']
        assert len(features) == len(assembly) == len(ids)
        assert {
            str(f.get('id', f['properties'].get('OBJECTID'))) for f in features
        } == set(map(str, ids))
        assert features == assembly
        results[name] = {
            'original_response_pages': len(records),
            'features': len(features),
            'unique_requested_ids_matched': True,
            'assembled_features_exactly_match_original_pages': True,
        }
    for name in ['acs_2024_counties', 'acs_2024_places']:
        token = 'for=county' if name.endswith('counties') else 'for=place'
        rec = [r for r in http if token in r['source_url']][-1]
        assert json.loads(
            resolve_legacy_path(root, rec['raw_path']).read_bytes()
        ) == json.loads(resolve_existing_path(raw / (name + '.json')).read_text())
    # Geography: exact full counties, excluded Cache, partially clipped Utah County.
    coverage = shape(
        json.loads((prep / 'customer_coverage.geojson').read_text())['geometry']
    )
    counties = json.loads(
        resolve_existing_path(raw / 'gis_counties.geojson').read_text()
    )['features']
    geography = {}
    for f in counties:
        n = f['properties']['NAME'].title()
        g = shape(f['geometry'])
        if n in [*FULL_COUNTIES, 'Utah', 'Cache']:
            fraction = g.intersection(coverage).area / g.area
            geography[n] = {
                'fips': f['properties']['FIPS_STR'],
                'overlap_fraction_degrees_area': fraction,
                'valid_geometry': g.is_valid,
            }
            if n in FULL_COUNTIES:
                assert abs(fraction - 1) < 1e-10, n
            if n == 'Cache':
                geography[n][
                    'official_boundary_seam_overlap_not_customer_eligibility'
                ] = (fraction > 0)
            if n == 'Utah':
                assert 0 < fraction < 1
    municipals = json.loads(
        resolve_existing_path(raw / 'gis_municipal.geojson').read_text()
    )['features']
    groups = {}
    for f in municipals:
        groups.setdefault(f['properties']['NAME'], []).append(f)
    selected = set(pd.read_csv(prep / 'approved_municipalities.csv').city_name)
    reviews = []
    for name, features in groups.items():
        g = unary_union([shape(f['geometry']) for f in features])
        overlap = g.intersection(coverage).area / g.area
        if overlap > 0 or name in ['Springville']:
            reviews.append(
                {
                    'city_name': name,
                    'fips': features[0]['properties']['FIPS'],
                    'source_features': len(features),
                    'selected': ('Magna' if name == 'Magna City' else name) in selected,
                    'overlap_fraction_degrees_area': overlap,
                    'fully_covered': coverage.covers(g),
                    'boundary_review_required': not coverage.covers(g),
                    'southern_latitude': g.bounds[1],
                }
            )
    pd.DataFrame(reviews).to_csv(reports / 'municipal_boundary_review.csv', index=False)
    assert (
        not pd.read_csv(prep / 'approved_municipalities.csv')
        .city_name.duplicated()
        .any()
    )
    zipdata = pd.read_csv(prep / 'approved_zip_candidates.csv', dtype={'zip': str})
    assert not zipdata.zip.duplicated().any()
    results['geographic_coverage'] = {
        'counties': geography,
        'unique_selected_municipalities': len(selected),
        'ZIP_candidates': len(zipdata),
        'ZIP_boundary_review_required': int(zipdata.boundary_review_required.sum()),
        'scope_definition': 'Four full counties plus Utah County north of Provo southern bounding latitude; approximate corridor, not cadastral eligibility boundary',
    }
    pd.DataFrame(summary).to_csv(reports / 'live_data_summary.csv', index=False)
    (reports / 'independent_live_validation.json').write_text(
        json.dumps(
            {
                'status': 'PASSED_WITH_DOCUMENTED_LIMITATIONS',
                'source_reconciliations': results,
                'errors': errors,
                'tax_pdf_original_available': (raw / 'tax_area_2025.pdf').exists(),
            },
            indent=2,
        )
    )
    print(
        pd.DataFrame(summary).drop(columns=['prepared_sha256']).to_string(index=False)
    )
    print('Independent raw/prepared reconciliation and API body integrity passed')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        '--report-dir',
        type=Path,
        help='Write audit evidence here instead of the original reports directory',
    )
    args = parser.parse_args()
    audit(args.root, args.report_dir)
