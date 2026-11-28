from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError

from ..validators import validate_metadata

from .errors import ImportRejected
from .readers import read_rows


def preparation_version(value):
    if (
        not isinstance(value, str)
        or not 0 < len(value) <= 160
        or value != value.strip()
        or any(ord(char) < 32 for char in value)
    ):
        raise ImportRejected(
            'PREPARATION_VERSION',
            'Preparation version is missing, oversized or noncanonical',
        )
    return value


def source_url(url, policy):
    from .policies import SOURCES

    if url is None:
        return
    try:
        if len(url) > 2048:
            raise ValueError()
        parsed = urlsplit(url)
    except (ValueError, TypeError) as error:
        raise ImportRejected('SOURCE_URL', 'Invalid source provenance URL') from error
    if (
        parsed.scheme not in ('http', 'https')
        or parsed.hostname not in SOURCES[policy.source][2]
        or parsed.username
        or parsed.password
    ):
        raise ImportRejected(
            'SOURCE_URL',
            'Source provenance URL is not an approved credential-free provider URL',
        )
    if any(
        key.lower() in {'key', 'api_key', 'token', 'access_token', 'password', 'secret'}
        for key, _ in parse_qsl(parsed.query)
    ):
        raise ImportRejected('SOURCE_URL', 'Source URL contains a credential parameter')


def timestamps(entry):
    result = {}
    for key in ('retrieved_at', 'source_published_at'):
        text = entry.get(key)
        if text is None:
            result[key] = None
            continue
        try:
            value = datetime.fromisoformat(text.replace('Z', '+00:00'))
            if value.tzinfo is None or value > datetime.now(timezone.utc) + timedelta(
                minutes=5
            ):
                raise ValueError()
        except (ValueError, TypeError) as error:
            raise ImportRejected(
                'PROVENANCE_TIME',
                'Provenance timestamps must be timezone-aware and not in the future',
            ) from error
        result[key] = value
    if (
        result['retrieved_at']
        and result['source_published_at']
        and result['source_published_at'] > result['retrieved_at']
    ):
        raise ImportRejected(
            'PROVENANCE_TIME', 'Publication cannot follow the recorded retrieval'
        )
    return result


def geography_index(document):
    if (
        not isinstance(document, dict)
        or not isinstance(document.get('geographies'), list)
        or len(document['geographies']) > settings.MARKET_MAX_GEOGRAPHIES
    ):
        raise ImportRejected(
            'GEOGRAPHY_MAPPING', 'A bounded, explicit geography reference is required'
        )
    indexed = {}
    for item in document['geographies']:
        try:
            key = item['namespace'], item['code'], item['boundary_version']
            if (
                not all(isinstance(value, str) and value for value in key)
                or key in indexed
            ):
                raise ValueError()
            indexed[key] = item
        except (KeyError, TypeError, ValueError) as error:
            raise ImportRejected(
                'GEOGRAPHY_MAPPING', 'Ambiguous or invalid geography identities'
            ) from error
    return indexed


def validate_geography(row, policy, document, indexed):
    f = row.fields
    key = f['geography_namespace'], f['geography_code'], f['boundary_version']
    item = indexed.get(key)
    if item is None or (f['geography_namespace'], f['geography_level']) != (
        policy.namespace,
        policy.level,
    ):
        raise ImportRejected(
            'GEOGRAPHY_UNKNOWN',
            'Source geography is absent from the approved mapping or has an incompatible namespace/level',
            row.line,
        )
    if (
        item.get('name') != f['geography_name']
        or item.get('level') != f['geography_level']
    ):
        raise ImportRejected(
            'GEOGRAPHY_IDENTITY',
            'Geography identifier and definition disagree',
            row.line,
        )
    try:
        validate_metadata(item)
    except ValidationError as error:
        raise ImportRejected(
            'GEOGRAPHY_METADATA',
            'Geographic review metadata is invalid or oversized',
            row.line,
        ) from error
    if item.get('property_address_eligible') is not False:
        raise ImportRejected(
            'ADDRESS_ELIGIBILITY',
            'This statistical importer cannot certify parcel/address eligibility',
            row.line,
        )
    if 'geography' in row.metadata and row.metadata['geography'] != item:
        raise ImportRejected(
            'GEOGRAPHY_METADATA',
            'Observation review flags differ from the verified mapping',
            row.line,
        )
    if policy.scope == 'national_benchmarks_v1':
        if f['geography_code'] != 'US' or f['boundary_version'] != 'not_applicable':
            raise ImportRejected(
                'SCOPE_GEOGRAPHY',
                'National benchmarks must remain explicitly national',
                row.line,
            )
    elif policy.scope == 'northstar_local_v2':
        if item.get('market_data_display_eligible') is not True:
            raise ImportRejected(
                'DISPLAY_ELIGIBILITY',
                'Local statistical display requires explicit display approval',
                row.line,
            )
        if policy.level == 'county' and f['geography_code'] not in {
            f'0500000US49{code}' for code in ('011', '029', '035', '057')
        }:
            raise ImportRejected(
                'SCOPE_GEOGRAPHY',
                'A whole Utah County aggregate is not the northern corridor',
                row.line,
            )
        if policy.level == 'city':
            allowed = {
                entry.get('municipal_fips')
                for entry in document.get('municipal_display_allowlist', [])
                if entry.get('market_data_display_eligible') is True
                and entry.get('property_address_eligible') is False
            }
            municipal = item.get('municipal_fips_reference')
            if municipal not in allowed:
                raise ImportRejected(
                    'SCOPE_GEOGRAPHY',
                    'Municipal FIPS is not on the explicit display allowlist',
                    row.line,
                )
            if policy.namespace == 'census_place' and (
                not f['geography_code'].startswith('1600000US49')
                or f['geography_code'][-5:] != municipal
            ):
                raise ImportRejected(
                    'SCOPE_GEOGRAPHY',
                    'Census place identity cannot be replaced by a municipal name',
                    row.line,
                )
        elif policy.level == 'zip':
            candidates = {
                entry.get('postal_zip'): entry
                for entry in document.get('approximate_zip_candidates', [])
            }
            candidate = candidates.get(item.get('postal_zip'))
            if (
                not candidate
                or candidate.get('property_address_eligible') is not False
                or not item.get('zip_is_not_zcta')
            ):
                raise ImportRejected(
                    'SCOPE_GEOGRAPHY',
                    'An approximate postal ZIP reference is required',
                    row.line,
                )
            if candidate.get('boundary_review_required') and not item.get(
                'display_requires_scope_label'
            ):
                raise ImportRejected(
                    'ZIP_UNCERTAINTY',
                    'Cross-boundary ZIP display requires its scope warning',
                    row.line,
                )
    elif policy.scope == 'northstar_research_metros_v1':
        allowed = {
            'zillow_metro': {'394800', '394931', '395006', '395053'},
            'fhfa_cbsa': {'30860', '36260', '39340', '41620'},
        }
        if f['geography_code'] not in allowed.get(policy.namespace, set()):
            raise ImportRejected(
                'SCOPE_GEOGRAPHY',
                'Metropolitan identity is outside the approved research scope',
                row.line,
            )
        if (
            f['geography_code'] in {'394800', '30860'}
            and item.get('research_only') is not True
        ):
            raise ImportRejected(
                'RESEARCH_GEOGRAPHY',
                'Logan must retain its research-only designation',
                row.line,
            )
        if item.get('research_only') and item.get('market_data_display_eligible'):
            raise ImportRejected(
                'RESEARCH_GEOGRAPHY',
                'Research-only geography cannot become a local display approval',
                row.line,
            )
    return item


@dataclass
class PreparedDataset:
    file: object
    quality: dict
    geographies: dict
    series: dict
    count: int
    keys: set
    first_date: object
    last_date: object
    times: dict
    artifacts: list


def validate_dataset(entry, policy, store):
    if entry['scope_id'] != policy.scope or entry['source_code'] != policy.source:
        raise ImportRejected(
            'DATASET_SCOPE',
            'Dataset identity and scope differ from the approved product',
        )
    if (
        entry['status'] != 'validated'
        or entry['snapshot_type'] != 'complete'
        or entry.get('contract_schema') != 'market-observations/v1'
    ):
        raise ImportRejected(
            'NOT_PUBLISHABLE', 'Only validated, complete v1 snapshots are eligible'
        )
    preparation_version(entry.get('preparation_version'))
    if not entry['prepared_file'].endswith('.csv'):
        raise ImportRejected(
            'FILE_FORMAT',
            'Only unpacked prepared CSV is supported; archives/Parquet are not accepted',
        )
    times = timestamps(entry)
    prepared = store.verify(
        entry['prepared_file'],
        entry['prepared_sha256'],
        'prepared',
        settings.MARKET_MAX_PREPARED_BYTES,
    )
    quality_file, quality = store.json(
        entry['quality_report'], entry['quality_sha256'], 'quality_report'
    )
    if (
        not isinstance(quality, dict)
        or quality.get('status') != 'validated'
        or quality.get('publishable_contract_candidate') is not True
    ):
        raise ImportRejected(
            'QUALITY_GATE', 'Dataset quality report is not an eligible executed report'
        )
    reconciliation = quality.get('reconciliation', {})
    expected = entry['expected_observations']
    if (
        not isinstance(reconciliation, dict)
        or any(
            type(reconciliation.get(key)) is not int or reconciliation[key] < 0
            for key in (
                'research_records',
                'exported_records',
                'excluded_records',
                'invalid_observations',
                'missing_observations',
            )
        )
        or expected > settings.MARKET_MAX_ROWS
        or reconciliation.get('exported_records') != expected
        or reconciliation.get('invalid_observations') != 0
        or expected < 1
        or reconciliation.get('research_records')
        != expected + reconciliation.get('excluded_records', -1)
    ):
        raise ImportRejected(
            'QUALITY_COUNTS',
            'Quality reconciliation and declared complete snapshot disagree',
        )
    if 'geography_mapping_file' not in entry or 'geography_mapping_sha256' not in entry:
        raise ImportRejected(
            'GEOGRAPHY_MAPPING',
            'An explicit checksummed geography reference is required',
        )
    geo_file, document = store.json(
        entry['geography_mapping_file'],
        entry['geography_mapping_sha256'],
        'geography_reference',
    )
    indexed = geography_index(document)
    artifacts = [
        (prepared, 'prepared_observations', {}),
        (quality_file, 'quality_report', {}),
        (geo_file, 'geographic_reference', {}),
    ]
    if not any(
        item['role'] == 'source_input' for item in entry.get('input_artifacts', [])
    ):
        raise ImportRejected(
            'SOURCE_PROVENANCE',
            'At least one source artifact/provenance reference is required',
        )
    if len(entry.get('input_artifacts', [])) > settings.MARKET_MAX_ARTIFACTS:
        raise ImportRejected('ARTIFACT_LIMIT', 'Too many dataset artifacts')
    for item in entry['input_artifacts']:
        source_url(item.get('source_url'), policy)
        if item.get('retrieved_at'):
            timestamps({'retrieved_at': item['retrieved_at']})
        if 'relative_path' not in item:
            if (
                item['role'] != 'source_input'
                or not item.get('notes')
                or not item.get('source_url')
            ):
                raise ImportRejected(
                    'SOURCE_PROVENANCE',
                    'Missing source bytes require explicit external-retention provenance',
                )
            continue
        kind = {
            'source_input': 'raw_source',
            'prepared_observations': 'prepared',
            'manifest': 'manifest',
            'quality_report': 'quality_report',
            'geographic_reference': 'geography_reference',
        }[item['role']]
        artifacts.append(
            (
                store.verify(item['relative_path'], item['sha256'], kind),
                item['role'],
                item,
            )
        )
    series, geographies, keys = {}, {}, set()
    first = last = None
    for row in read_rows(prepared.path, policy):
        f = row.fields
        if (f['source_code'], f['dataset_code']) != (
            entry['source_code'],
            entry['dataset_code'],
        ):
            raise ImportRejected(
                'DATASET_IDENTITY',
                'Observation belongs to a different dataset',
                row.line,
            )
        geo = validate_geography(row, policy, document, indexed)
        geo_key = (f['geography_namespace'], f['geography_code'], f['boundary_version'])
        geographies[geo_key] = geo
        identity = (
            f['metric_code'],
            geo_key,
            f['frequency'],
            f['segment_code'],
            f['seasonal_adjustment'],
            f['methodology_code'],
        )
        if f['series_key'] in series and series[f['series_key']] != identity:
            raise ImportRejected(
                'SERIES_IDENTITY',
                'Source series key changes definition within a snapshot',
                row.line,
            )
        series[f['series_key']] = identity
        key = f['series_key'], row.reference_date
        if key in keys:
            raise ImportRejected(
                'OBSERVATION_DUPLICATE', 'Duplicate source series/date', row.line
            )
        keys.add(key)
        first = (
            min(first, row.reference_date) if first is not None else row.reference_date
        )
        last = max(last, row.reference_date) if last is not None else row.reference_date
    if len(keys) != expected:
        raise ImportRejected(
            'ROW_COUNT',
            'Actual observation count differs from the complete manifest snapshot',
        )
    if len(set(series.values())) != len(series):
        raise ImportRejected(
            'SERIES_DUPLICATE', 'Multiple source keys identify the same semantic series'
        )
    return PreparedDataset(
        prepared,
        quality,
        geographies,
        series,
        len(keys),
        keys,
        first,
        last,
        times,
        artifacts,
    )
