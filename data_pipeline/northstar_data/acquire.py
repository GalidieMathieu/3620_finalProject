"""Safely acquire official public files and record content checksums; no secrets in metadata."""

from .layout import data_dir
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .config import SOURCES, ACS_VARIABLES

MAX_BYTES = 750_000_000


class AcquisitionError(Exception):
    pass


def safe_url(url):
    # URL queries may contain Census access keys; store only endpoint URL.
    u = urlsplit(url)
    allowed = [
        (k, v)
        for k, v in parse_qsl(u.query, keep_blank_values=True)
        if k.lower()
        not in {
            'key',
            'api_key',
            'apikey',
            'token',
            'access_token',
            'password',
            'secret',
        }
    ]
    return urlunsplit((u.scheme, u.netloc, u.path, urlencode(allowed), ''))


def client():
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": "NorthstarEducationalResearch/0.1 (Utah aggregated housing data; low frequency)"
        }
    )
    retries = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods={"GET"},
    )
    s.mount("https://", HTTPAdapter(max_retries=retries))
    return s


def _stream_to_path(session, url, path, params=None, expectation=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".partial")
    digest = hashlib.sha256()
    total = 0
    try:
        with session.get(url, params=params, timeout=(12, 120), stream=True) as r:
            r.raise_for_status()
            ct = r.headers.get('Content-Type', '').lower()
            if expectation in {'csv', 'pdf'} and (
                'text/html' in ct or 'application/json' in ct
            ):
                raise AcquisitionError(
                    'Unexpected response content type; no file saved'
                )
            with temp.open('wb') as f:
                for chunk in r.iter_content(chunk_size=2**17):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise AcquisitionError('Max download size exceeded')
                    digest.update(chunk)
                    f.write(chunk)
            if total == 0:
                raise AcquisitionError('Empty file')
            sig = temp.open('rb').read(128)
            if expectation == 'pdf' and not sig.startswith(b'%PDF-'):
                raise AcquisitionError('Not a PDF')
            if expectation == 'csv' and (
                sig.lstrip().startswith(b'<') or b'Error' in sig[:15]
            ):
                raise AcquisitionError('Not a CSV')
            temp.replace(path)
            return {
                "file": str(path),
                "source_url": safe_url(url),
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "sha256": digest.hexdigest(),
                "bytes": total,
                "content_type": ct,
                "etag": r.headers.get('ETag'),
                "last_modified": r.headers.get('Last-Modified'),
                "status": "downloaded",
            }
    finally:
        if temp.exists():
            temp.unlink()


def fetch_file(source_id, root, session=None):
    src = SOURCES[source_id]
    if src.kind in ('arcgis', 'acs'):
        raise ValueError('Use fetch_geojson/fetch_acs')
    ext = '.pdf' if src.kind == 'tax' else '.csv'
    folder = data_dir(root, '01_raw_data')
    return _stream_to_path(
        session or client(),
        src.url,
        folder / f'{source_id}{ext}',
        expectation=ext.lstrip('.'),
    )


def fetch_acs(source_id, root, session=None, api_key=None):
    if source_id not in ('acs_2024_counties', 'acs_2024_places'):
        raise ValueError(source_id)
    key = api_key or os.getenv('CENSUS_API_KEY')
    if not key:
        raise AcquisitionError('CENSUS_API_KEY not provided; no credential saved')
    columns = ['NAME'] + [
        f'{v}{suffix}' for v in ACS_VARIABLES for suffix in ('E', 'M')
    ]
    geography = 'county:*' if source_id.endswith('counties') else 'place:*'
    params = {'get': ','.join(columns), 'for': geography, 'in': 'state:49', 'key': key}
    # Requests passes secret in query only over TLS; never log the final request URL.
    s = session or client()
    try:
        r = s.get(SOURCES[source_id].url, params=params, timeout=(12, 120))
        r.raise_for_status()
        payload = r.json()
        if (
            not isinstance(payload, list)
            or len(payload) < 2
            or not isinstance(payload[0], list)
        ):
            raise AcquisitionError('Empty/invalid ACS table')
        header = payload[0]
        required = columns + [
            'state',
            'county' if source_id.endswith('counties') else 'place',
        ]
        if len(header) != len(set(header)) or any(
            name not in header for name in required
        ):
            raise AcquisitionError(
                'ACS API result lacks exact requested variables/geography'
            )
        if any(
            not isinstance(row, list) or len(row) != len(header) for row in payload[1:]
        ):
            raise AcquisitionError('ACS row/header column count mismatch')
        geocode = 'county' if source_id.endswith('counties') else 'place'
        state_idx, geo_idx = header.index('state'), header.index(geocode)
        if any(row[state_idx] != '49' for row in payload[1:]):
            raise AcquisitionError('ACS response contains geographies outside Utah')
        if len({row[geo_idx] for row in payload[1:]}) != len(payload) - 1:
            raise AcquisitionError('ACS returned duplicate geographic identifiers')
        minimum = 29 if geocode == 'county' else 100
        if len(payload) - 1 < minimum:
            raise AcquisitionError(
                f'ACS statewide geography list unexpectedly small (<{minimum}); reject possible truncation'
            )
        path = data_dir(root, '01_raw_data') / f'{source_id}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.json.partial')
        try:
            tmp.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8'
            )
            tmp.replace(path)
        finally:
            if tmp.exists():
                tmp.unlink()
        return {
            "file": str(path),
            "source_url": SOURCES[source_id].url,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
            "status": "downloaded",
            "rows": len(payload) - 1,
            "columns": len(header),
            "vintage": "2020-2024 ACS 5-year",
            "geography_query": geography,
        }
    except requests.RequestException as e:
        # Strip request URLs and exception repr to avoid disclosing the key.
        raise AcquisitionError(
            f'ACS HTTP/network request failed ({type(e).__name__}); verify network and credentials'
        ) from None


def fetch_geojson(source_id, root, session=None, chunk_size=100, minimum_features=None):
    if source_id not in ('gis_counties', 'gis_municipal', 'gis_zips'):
        raise ValueError(source_id)
    url = SOURCES[source_id].url + '/query'
    s = session or client()

    def query(params):
        try:
            r = s.get(url, params=params, timeout=(12, 120))
            r.raise_for_status()
            v = r.json()
        except requests.RequestException as e:
            raise AcquisitionError(f'GIS request failed ({type(e).__name__})') from None
        if 'error' in v:
            raise AcquisitionError(
                f'GIS service error code {v["error"].get("code","?")}'
            )
        return v

    ids = query({'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get(
        'objectIds', []
    )
    if not ids or len(ids) != len(set(ids)):
        raise AcquisitionError(
            'No GIS object IDs or duplicate IDs from official service'
        )
    minimum = (
        minimum_features
        if minimum_features is not None
        else (29 if source_id == 'gis_counties' else 100)
    )
    if len(ids) < minimum:
        raise AcquisitionError(
            f'Unexpectedly low official GIS feature count ({len(ids)} < {minimum}); reject possible partial service response'
        )
    features = []
    for j in range(0, len(ids), chunk_size):
        block = ids[j : j + chunk_size]
        result = query(
            {
                'objectIds': ','.join(map(str, block)),
                'outFields': '*',
                'returnGeometry': 'true',
                'outSR': 4326,
                'f': 'geojson',
            }
        )
        if result.get('type') != 'FeatureCollection':
            raise AcquisitionError('Unexpected ArcGIS geoJSON response')
        features.extend(result.get('features', []))
        time.sleep(0.08)
    unique = {}
    for feat in features:
        p = feat.get('properties') or {}
        object_id = feat.get('id', p.get('OBJECTID'))
        if object_id is None or not feat.get('geometry'):
            raise AcquisitionError(
                'GIS returned feature lacking an object ID or polygon geometry'
            )
        key = str(object_id)
        if key in unique:
            raise AcquisitionError('GIS returned duplicate feature IDs')
        unique[key] = feat
    if set(unique) != set(map(str, ids)):
        raise AcquisitionError(
            f'GIS feature ID coverage mismatch; requested {len(ids)}, received {len(unique)}'
        )
    payload = {'type': 'FeatureCollection', 'features': list(unique.values())}
    dest = data_dir(root, '01_raw_data') / f'{source_id}.geojson'
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix('.geojson.partial')
    try:
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(',', ':')),
            encoding='utf-8',
        )
        tmp.replace(dest)
    finally:
        if tmp.exists():
            tmp.unlink()
    return {
        "file": str(dest),
        "source_url": SOURCES[source_id].url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "bytes": dest.stat().st_size,
        "features": len(unique),
        "format": "GeoJSON",
        "status": "downloaded",
    }
