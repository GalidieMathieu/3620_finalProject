"""Verified county/city/ZIP polygons. ZIP approximations are NOT Census ZCTAs."""

from .layout import data_dir
import json
from pathlib import Path
from shapely.geometry import shape, box, mapping
from shapely.ops import unary_union
from .config import FULL_COUNTIES, PARTIAL_COUNTY


def _features(path):
    with Path(path).open(encoding='utf-8') as f:
        doc = json.load(f)
    if doc.get('type') != 'FeatureCollection':
        raise ValueError('Invalid GeoJSON')
    return doc['features']


def _name(feat):
    name = str(feat.get('properties', {}).get('NAME', '')).strip()
    # Verified live publisher label difference; retain original name in output.
    return 'Magna' if name == 'Magna City' else name


def _county_code(f):
    props = f.get('properties', {})
    # County feature service has a five-digit FIPS_STR field.
    s = str(props.get('FIPS_STR') or '').strip()
    if s.startswith('49') and len(s) == 5:
        return s[2:]
    return None


def build_coverage(counties_path, cities_path, zips_path=None):
    counties = _features(counties_path)
    cities = _features(cities_path)
    by_name = {_name(f).casefold().removesuffix(' county'): f for f in counties}
    # Live UGRC municipalities are split at county boundaries (Draper, Bluffdale).
    # Dissolve by the published municipal FIPS before selecting or approving them.
    grouped = {}
    for f in cities:
        props = f.get('properties', {})
        key = str(props.get('FIPS') or _name(f).casefold())
        grouped.setdefault(key, []).append(f)
    cities = [
        {
            'type': 'Feature',
            'id': ';'.join(
                str(f.get('id', f['properties'].get('OBJECTID'))) for f in parts
            ),
            'properties': {
                **parts[0]['properties'],
                'source_feature_count': len(parts),
            },
            'geometry': mapping(unary_union([shape(f['geometry']) for f in parts])),
        }
        for parts in grouped.values()
    ]
    targets = list(FULL_COUNTIES) + list(PARTIAL_COUNTY)
    missing = [n for n in targets if n.casefold() not in by_name]
    if missing:
        raise ValueError(f'Official county GIS missing {missing}')
    # Official county features expose FIPS_STR; reject contradictions rather than silently
    # joining geographic entities by their text labels alone.
    expected_codes = {**FULL_COUNTIES, **PARTIAL_COUNTY}
    for name, county_fips in expected_codes.items():
        observed = _county_code(by_name[name.casefold()])
        if observed is not None and observed != county_fips:
            raise ValueError(
                f'County name/FIPS contradiction for {name}: {observed} != {county_fips}'
            )
    county_geoms = {n: shape(by_name[n.casefold()]['geometry']) for n in targets}
    if any(g.is_empty or not g.is_valid for g in county_geoms.values()):
        raise ValueError(
            'Invalid official county polygons; do not filter with invalid geometry'
        )
    provos = [f for f in cities if _name(f).casefold() in ('provo', 'provo city')]
    if len(provos) != 1:
        raise ValueError('Need exactly one official Provo municipality')
    # Southernmost city extent is a reproducible APPROXIMATION of Provo's southern boundary.
    south = float(shape(provos[0]['geometry']).bounds[1])
    partial = county_geoms['Utah'].intersection(box(-180, south, 180, 90))
    coverage = unary_union([county_geoms[n] for n in FULL_COUNTIES] + [partial])
    city_rows = []
    city_names = set()
    for f in cities:
        name = _name(f)
        geom = shape(f['geometry'])
        if not name or geom.is_empty:
            continue
        pt = geom.representative_point()
        included = bool(coverage.covers(pt) or coverage.contains(pt))
        if included:
            crosses = not coverage.covers(geom)
            city_names.add(name.casefold())
            city_rows.append(
                {
                    'city_name': name,
                    'source_municipal_name': f['properties']['NAME'],
                    'source_object_id': f.get(
                        'id', f.get('properties', {}).get('OBJECTID')
                    ),
                    'municipal_fips': str(f['properties'].get('FIPS', '')),
                    'source_feature_count': f['properties'].get(
                        'source_feature_count', 1
                    ),
                    'representative_lon': pt.x,
                    'representative_lat': pt.y,
                    'customer_allowed': not crosses,
                    'requires_boundary_review': crosses,
                    'geometry_crosses_scope_boundary': crosses,
                }
            )
    if not any(c['city_name'].casefold() == 'provo' for c in city_rows):
        raise ValueError('Provo unexpectedly outside coverage')
    for expected in (
        'Lehi',
        'American Fork',
        'Pleasant Grove',
        'Lindon',
        'Orem',
        'Provo',
    ):
        if expected.casefold() not in city_names:
            raise ValueError(
                f'Expected municipality {expected} missing: inspect GIS source'
            )
    zip_rows = []
    zip_allowlist = set()
    if zips_path and Path(zips_path).exists():
        for f in _features(zips_path):
            props = f.get('properties', {})
            # ZIP field name can change; require unambiguous exact five digits.
            candidates = [
                str(v).strip()
                for k, v in props.items()
                if k.upper() in {'ZIP', 'ZIPCODE', 'ZIP_CODE', 'ZIP5', 'ZIP5CODE'}
                and v is not None
            ]
            codes = [x for x in candidates if len(x) == 5 and x.isdigit()]
            if len(set(codes)) != 1:
                continue
            geom = shape(f['geometry'])
            if geom.is_empty or geom.area <= 0:
                continue
            overlap = geom.intersection(coverage).area / geom.area
            # ZIPs spanning boundary are included but MUST be marked approximate.
            if overlap > 0:
                code = codes[0]
                zip_allowlist.add(code)
                zip_rows.append(
                    {
                        'zip': code,
                        'approved_overlap_fraction_degrees_area': overlap,
                        'boundary_type': 'UGRC_approximate_USPS_ZIP_not_Census_ZCTA',
                        'boundary_spans_coverage': not coverage.covers(geom),
                        'customer_allowed_without_manual_review': coverage.covers(geom),
                        'boundary_review_required': not coverage.covers(geom),
                    }
                )
    return {
        'cutoff_latitude': south,
        'covered_counties': list(FULL_COUNTIES),
        'utah_county_partial': True,
        'city_names': city_names,
        'cities': city_rows,
        'zip_codes': zip_allowlist,
        'zip_overlaps': zip_rows,
        'geometry': coverage,
    }


def save_coverage(g, root):
    import pandas as pd

    root = Path(root)
    out = data_dir(root, '02_prepared_data')
    pd.DataFrame(g['cities']).to_csv(out / 'approved_municipalities.csv', index=False)
    if g['zip_overlaps']:
        pd.DataFrame(g['zip_overlaps']).to_csv(
            out / 'approved_zip_candidates.csv', index=False
        )
    region = {
        'type': 'Feature',
        'properties': {
            'name': 'Northstar approved customer region',
            'provo_southern_latitude_approx': g['cutoff_latitude'],
            'description': 'Four full Utah counties + portion of Utah County north of Provo southern bounding latitude',
        },
        'geometry': mapping(g['geometry']),
    }
    (out / 'customer_coverage.geojson').write_text(json.dumps(region), encoding='utf-8')
    return len(g['cities']), len(g['zip_codes'])
