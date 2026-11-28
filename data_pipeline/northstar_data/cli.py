"""Collect official Northstar data and prepare it with fail-closed quality gates.

Usage:
    python -m northstar_data.cli --root .. --collect
    python -m northstar_data.cli --root ..               # local originals only
    python -m northstar_data.cli --root .. --collect --only fred_mortgage30us
"""

from .layout import data_dir, resolve_existing_path
import argparse
import csv
import hashlib
import json
import os
import socket
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from .config import SOURCES
from .acquire import client, fetch_file, fetch_acs, fetch_geojson, AcquisitionError
from .geography import build_coverage, save_coverage
from .normalize import zillow, fred, census, fhfa, SchemaError
from .tax_rates import tax_rates_2025_pdf, normalize_tax_excerpt
from .quality import inspect_observations, inspect_tax, save_report


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _raw_for(root, name):
    src = SOURCES[name]
    suffix = {
        "zillow": ".csv",
        "fred": ".csv",
        "fhfa": ".csv",
        "tax": ".pdf",
        "arcgis": ".geojson",
        "acs": ".json",
    }[src.kind]
    path = resolve_existing_path(data_dir(root, '01_raw_data') / f'{name}{suffix}')
    return path if path.is_file() else None


def _dns_probe(hosts):
    results = {}
    for host in sorted(hosts):
        try:
            socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            results[host] = {'status': 'dns_resolved'}
        except OSError as exc:
            results[host] = {
                'status': 'dns_unavailable',
                'error_type': type(exc).__name__,
            }
    return results


def _raw_shape(path):
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            header = next(reader)
            nrows = sum(1 for _ in reader)
            if (
                path.stem in ('fhfa_state', 'fhfa_metro')
                and header
                and header[1 if path.stem == 'fhfa_state' else 2].isdigit()
            ):
                names = (
                    ['state', 'year', 'quarter', 'index_nsa']
                    if path.stem == 'fhfa_state'
                    else [
                        'place_name',
                        'cbsa',
                        'year',
                        'quarter',
                        'index_nsa',
                        'index_standard_error',
                    ]
                )
                return {
                    'rows': nrows + 1,
                    'columns': len(header),
                    'column_names': names,
                    'header_present': False,
                }
            return {'rows': nrows, 'columns': len(header), 'column_names': header[:30]}
    if path.suffix.lower() == '.json':
        raw = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(raw, list) and raw and isinstance(raw[0], list):
            return {
                'rows': len(raw) - 1,
                'columns': len(raw[0]),
                'column_names': raw[0][:30],
            }
        return {'format': 'json', 'bytes': path.stat().st_size}
    if path.suffix.lower() == '.pdf':
        return {
            'format': 'pdf',
            'bytes': path.stat().st_size,
            'page_count': 'not_measured',
        }
    return {'format': path.suffix.lstrip('.'), 'bytes': path.stat().st_size}


def _atomic_csv(df, path):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    temp = path.with_suffix(path.suffix + '.partial')
    try:
        df.to_csv(temp, index=False)
        # Actual independent CSV readback, not just successful serialization.
        readback = pd.read_csv(temp, dtype=str, low_memory=False)
        if len(readback) != len(df) or list(readback.columns) != list(df.columns):
            raise ValueError('CSV readback differs from prepared DataFrame')
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()


def _tax_quality(df):
    duplicated = int(df.duplicated(['county_name', 'tax_year', 'tax_area_code']).sum())
    missing = int(
        df[['county_name', 'tax_year', 'tax_area_code', 'rate_final_adopted']]
        .isna()
        .any(axis=1)
        .sum()
    )
    invalid = int((~df['rate_final_adopted'].between(0, 0.2)).sum())
    status = (
        'FAILED_QUALITY_GATE'
        if duplicated or missing or invalid or df.empty
        else 'REQUIRES_PDF_COMPLETENESS_REVIEW'
    )
    return {
        'source_id': 'tax_area_2025',
        'status': status,
        'observations': len(df),
        'counties': sorted(df.county_name.unique().tolist()),
        'tax_year': 2025,
        'duplicate_tax_areas': duplicated,
        'missing_required_rows': missing,
        'invalid_rates': invalid,
        'pages_parsed': sorted(df.source_pdf_page.unique().tolist()),
        'limitations': [
            'Extraction must be audited against original PDF pages; passing row checks does not prove completeness',
            'A property-to-tax-area crosswalk is required before use in a user calculation',
        ],
    }


def run(root, collect=False, only=None, refresh=False):
    root = Path(root).resolve()
    if (root / 'data/relocation_index.json').is_file():
        raise AcquisitionError(
            'This legacy full-preparation/collection entry point is retired for consolidated repositories. Use consolidate.py to validate/reuse the canonical handoff; source files are immutable.'
        )
    for folder in (
        '01_raw_data',
        '02_prepared_data',
        '03_quality_reports',
        '06_work_handoff',
    ):
        data_dir(root, folder).mkdir(parents=True, exist_ok=True)
    selected = set(only) if only else set(SOURCES)
    unknown = selected - set(SOURCES)
    if unknown:
        raise ValueError(f'Unknown source IDs: {sorted(unknown)}')
    order = ['gis_counties', 'gis_municipal', 'gis_zips'] + [
        k for k in SOURCES if not k.startswith('gis_')
    ]
    hosts = {urlsplit(s.url).hostname for s in SOURCES.values() if s.id in selected}
    dns = _dns_probe(hosts) if collect else {}
    session = client()
    records = []
    downloads = {}
    provenance_file = data_dir(root, '03_quality_reports') / 'source_provenance.json'
    prior_provenance = (
        json.loads(provenance_file.read_text(encoding='utf-8'))
        if provenance_file.exists()
        else {}
    )
    provenance = dict(prior_provenance)
    for name in order:
        src = SOURCES[name]
        entry = {
            'source_id': name,
            'official_url': src.url,
            'status': (
                'not_selected' if name not in selected else 'not_attempted_offline'
            ),
            'detail': '',
        }
        raw = _raw_for(root, name)
        if name not in selected:
            if raw:
                entry['local_raw_exists'] = True
                entry['sha256'] = hashlib.sha256(raw.read_bytes()).hexdigest()
                stored = provenance.get(name, {})
                entry['provenance_verified_against_current_hash'] = (
                    bool(stored.get('sha256')) and stored['sha256'] == entry['sha256']
                )
                prepared_path = data_dir(root, '02_prepared_data') / f'{name}.csv'
                entry['existing_prepared_file'] = bool(prepared_path.exists())
            records.append(entry)
            continue
        if raw and not (collect and refresh):
            entry['status'] = 'local_raw_present'
        elif collect:
            host = urlsplit(src.url).hostname
            # Configured HTTPS proxies resolve upstream DNS themselves.
            # DNS is diagnostic, never a veto on real HTTP acquisition.
            if src.kind == 'acs' and not os.getenv('CENSUS_API_KEY'):
                entry['status'] = 'blocked_credentials'
                entry['detail'] = (
                    'Set CENSUS_API_KEY securely in process environment; never include it in package'
                )
            else:
                try:
                    if src.kind == 'arcgis':
                        acquired = fetch_geojson(name, root, session)
                    elif src.kind == 'acs':
                        acquired = fetch_acs(name, root, session)
                    else:
                        acquired = fetch_file(name, root, session)
                    raw = Path(acquired['file'])
                    downloads[name] = acquired
                    entry.update(
                        {
                            'status': 'downloaded',
                            'retrieved_at_utc': acquired['retrieved_at_utc'],
                        }
                    )
                    if (
                        acquired.get('sha256')
                        and hashlib.sha256(raw.read_bytes()).hexdigest()
                        == acquired['sha256']
                    ):
                        provenance[name] = {
                            'source_url': src.url,
                            'source_retrieved_at_utc': acquired['retrieved_at_utc'],
                            'sha256': acquired['sha256'],
                            'content_type': acquired.get('content_type'),
                            'etag': acquired.get('etag'),
                            'last_modified': acquired.get('last_modified'),
                            'raw_path': str(raw.relative_to(root)),
                        }
                    else:
                        entry['status'] = 'download_integrity_unverified'
                        entry['detail'] = (
                            'Collector omitted a matching SHA-256; original is not verified'
                        )
                except Exception as exc:
                    # Do not serialize request URL/exception messages; they might contain credentials.
                    entry['status'] = 'download_failed'
                    entry['detail'] = (
                        f'{type(exc).__name__}; investigate official source response or connectivity'
                    )
        if raw:
            entry['raw_path'] = str(raw.relative_to(root))
            entry['sha256'] = hashlib.sha256(raw.read_bytes()).hexdigest()
            entry['raw_bytes'] = raw.stat().st_size
            old_prov = prior_provenance.get(name, {})
            if (
                name in downloads
                and provenance.get(name, {}).get('sha256') == entry['sha256']
            ):
                entry['source_retrieved_at_utc'] = downloads[name]['retrieved_at_utc']
                entry['provenance_verified_against_current_hash'] = True
            elif old_prov.get('sha256') == entry['sha256'] and old_prov.get(
                'source_retrieved_at_utc'
            ):
                entry['source_retrieved_at_utc'] = old_prov['source_retrieved_at_utc']
                entry['provenance_verified_against_current_hash'] = True
            else:
                entry['source_retrieved_at_utc'] = 'unknown_local_file; not fabricated'
                if name in provenance:
                    # Local file is not the same content as the previously collected source.
                    provenance.pop(name, None)
        records.append(entry)
        print(f'{name}: {entry["status"]}', flush=True)

    provenance_file.write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    county = _raw_for(root, 'gis_counties')
    city = _raw_for(root, 'gis_municipal')
    zips = _raw_for(root, 'gis_zips')
    geography = None

    def _verified_geo_original(source_id):
        existing = _raw_for(root, source_id)
        stored = provenance.get(source_id, {})
        return (
            bool(existing)
            and bool(stored.get('sha256'))
            and hashlib.sha256(existing.read_bytes()).hexdigest() == stored['sha256']
        )

    official_geo_verified = all(
        _verified_geo_original(g) for g in ('gis_counties', 'gis_municipal')
    )
    if county and city:
        try:
            geography = build_coverage(county, city, zips)
            official_geo_verified = official_geo_verified and (
                not zips or _verified_geo_original('gis_zips')
            )
            geography['source_provenance_verified'] = official_geo_verified
            n_cities, n_zips = save_coverage(geography, root)
            save_report(
                {
                    'source_id': 'verified_geographic_scope',
                    'status': 'PREPARED_WITH_WARNINGS',
                    'original_gis_sha256_provenance_verified': official_geo_verified,
                    'cities_in_scope': n_cities,
                    'zip_candidates_in_scope': n_zips,
                    'provo_southern_cutoff_approx_lat': geography['cutoff_latitude'],
                    'notes': [
                        'Official polygons acquired and intersected',
                        'Provo southern bounding latitude is an approximate limit, not a municipal clipping boundary',
                        'ZIP polygon overlays are approximations, not Census ZCTAs',
                        'Municipal cross-boundary features need manual review',
                    ],
                },
                root,
            )
        except (ValueError, KeyError, TypeError, OSError) as exc:
            records.append(
                {
                    'source_id': 'derived_geographic_coverage',
                    'status': 'preparation_failed',
                    'detail': str(exc),
                }
            )
    else:
        records.append(
            {
                'source_id': 'derived_geographic_coverage',
                'status': 'blocked_missing_official_boundaries',
                'detail': 'Both official county and municipal GeoJSON are required; fail closed',
            }
        )

    for entry in records:
        name = entry['source_id']
        if name not in SOURCES or name not in selected:
            continue
        src = SOURCES[name]
        if src.kind == 'arcgis':
            continue
        raw = _raw_for(root, name)
        if not raw:
            continue
        try:
            if src.kind == 'zillow':
                data = zillow(raw, geography)
            elif src.kind == 'fred':
                data = fred(raw)
            elif src.kind == 'fhfa':
                data = fhfa(raw)
            elif src.kind == 'acs':
                data = census(raw, geography)
            elif src.kind == 'tax':
                data = tax_rates_2025_pdf(raw)
            else:
                continue
            quality = (
                _tax_quality(data)
                if src.kind == 'tax'
                else inspect_observations(data, name, _raw_shape(raw))
            )
            save_report(quality, root)
            entry['quality_path'] = str(
                (
                    data_dir(root, '03_quality_reports') / f'{name}_quality.json'
                ).relative_to(root)
            )
            if quality['status'].startswith('FAILED'):
                entry['status'] = 'quality_gate_failed_no_export'
                entry['detail'] = 'See source quality report; original file preserved'
                continue
            prepared = data_dir(root, '02_prepared_data') / f'{name}.csv'
            _atomic_csv(data, prepared)
            entry['prepared_path'] = str(prepared.relative_to(root))
            entry['prepared_sha256'] = hashlib.sha256(prepared.read_bytes()).hexdigest()
            entry['observation_count'] = len(data)
            if not entry.get('provenance_verified_against_current_hash'):
                entry['status'] = 'prepared_from_unverified_local_original'
                entry['detail'] = (
                    'Transformation tested but source retrieval/hash provenance unverified; not counted as official live dataset'
                )
            elif collect and refresh and name not in downloads:
                entry['status'] = 'prepared_from_cached_original_refresh_failed'
                entry['detail'] = (
                    'Official cached source is hash-verified, but a requested refresh did not succeed'
                )
            else:
                entry['status'] = (
                    'prepared_requires_manual_pdf_completeness_review'
                    if src.kind == 'tax'
                    else (
                        'prepared_with_warnings'
                        if quality['status'] == 'PREPARED_WITH_WARNINGS'
                        else 'prepared_and_tested'
                    )
                )
        except Exception as exc:
            entry['status'] = 'preparation_failed'
            entry['detail'] = (
                f'{type(exc).__name__}: {str(exc) if isinstance(exc, (SchemaError, ValueError, KeyError)) else "inspect source locally"}'
            )
            print(f'{name} preparation failed: {entry["detail"]}', flush=True)

    transcribed = resolve_existing_path(
        data_dir(root, '01_raw_data') / 'browser_transcribed_Morgan_excerpt_2025.txt'
    )
    if transcribed.exists():
        excerpt = normalize_tax_excerpt(transcribed)
        _atomic_csv(
            excerpt,
            data_dir(root, '02_prepared_data')
            / 'tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv',
        )
        save_report(inspect_tax(excerpt), root)

    result = {
        'run_utc': _utc_now(),
        'collection_requested': collect,
        'network_probe_by_official_host': dns,
        'records': records,
        'credential_handling': 'CENSUS_API_KEY read only from process environment; never written to files',
        'complete_original_downloads_this_run': len(downloads),
        'complete_live_datasets_prepared_this_run': sum(
            x['status'] in ('prepared_and_tested', 'prepared_with_warnings')
            for x in records
        ),
    }
    (data_dir(root, '03_quality_reports') / 'run_status.json').write_text(
        json.dumps(result, indent=2), encoding='utf-8'
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[2]
    )
    parser.add_argument('--collect', action='store_true')
    parser.add_argument(
        '--refresh',
        action='store_true',
        help='Fetch new original files even if local raw exists (requires --collect)',
    )
    parser.add_argument(
        '--only',
        nargs='+',
        metavar='SOURCE_ID',
        help='Only collect/prepare these IDs (useful for incremental retries)',
    )
    args = parser.parse_args()
    if args.refresh and not args.collect:
        parser.error('--refresh requires --collect')
    report = run(args.root, args.collect, args.only, args.refresh)
    print(
        f'Live source datasets prepared: {report["complete_live_datasets_prepared_this_run"]}'
    )


if __name__ == '__main__':
    main()
