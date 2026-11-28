"""Independent file/contract/reconciliation checks. No Django or database access."""

import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker

from .common import ExportError, contained_path, number_kind, read_rows, sha256


def verify_checksum(root, relative, expected):
    path = contained_path(root, relative)
    if not path.is_file() or sha256(path) != expected:
        raise ExportError(f'Checksum mismatch or missing bundle file: {relative}')
    return path


def verify_research_inventory(bundle_root, source_root, inventory):
    for relative, expected in inventory['inputs'].items():
        path = contained_path(source_root, relative)
        if not path.is_file() or sha256(path) != expected:
            raise ExportError(
                'Original research/contract archive no longer matches the export'
            )
    for relative, artifact in inventory['retained_files'].items():
        if artifact['sha256'] != inventory['inputs'][relative]:
            raise ExportError('Retained input differs from its original research bytes')
        verify_checksum(bundle_root, artifact['relative_path'], artifact['sha256'])


def verify_rental_reports(root, prefix):
    reports = json.loads(
        contained_path(root, f'{prefix}/quality/rental_availability.json').read_text()
    )
    for source, series in reports.items():
        research = read_rows(
            contained_path(root, f'{prefix}/inputs/research/{source}.csv')
        )
        month = (
            lambda text: date.fromisoformat(text).year * 12
            + date.fromisoformat(text).month
            - 1
        )
        latest = max(month(row['date']) for row in research)
        geographies = {row['geo_id'] for row in research}
        if {row['geography_code'] for row in series} != geographies:
            raise ExportError('Rental availability omits a source series')
        for report in series:
            records = [
                row for row in research if row['geo_id'] == report['geography_code']
            ]
            valid = {
                month(row['date'])
                for row in records
                if number_kind(row['value'])[0] == 'finite'
            }
            if report['total_valid_months'] != len(valid) or report[
                'latest_rent_observation_available'
            ] != (latest in valid):
                raise ExportError('Rental availability does not match actual dates')
            for lag, pair_key, window_key in (
                (
                    12,
                    'year_over_year_pair_available',
                    'complete_one_year_window_13_months',
                ),
                (24, 'two_year_pair_available', 'complete_two_year_window_25_months'),
                (60, 'five_year_pair_available', 'complete_five_year_window_61_months'),
            ):
                if report[pair_key] != (latest in valid and latest - lag in valid):
                    raise ExportError('Rent history pair is not actually available')
                if report[window_key] != set(range(latest - lag, latest + 1)).issubset(
                    valid
                ):
                    raise ExportError('Rent history consecutive window is incomplete')


def scan_credentials(paths, source_root):
    forbidden = []
    env_path = Path(source_root) / '.env'
    if env_path.is_file():
        for line in env_path.read_text(encoding='utf-8').splitlines():
            if '=' in line and any(
                key in line.split('=', 1)[0].upper()
                for key in ('PASSWORD', 'SECRET', 'API_KEY', 'TOKEN')
            ):
                value = line.split('=', 1)[1].strip().strip('"\'')
                if len(value) >= 16 and not value.startswith('REPLACE_'):
                    forbidden.append(value.encode())
    pattern = re.compile(
        rb'(?:CENSUS_API_KEY|FRED_API_KEY|api_key|access_token|password)\s*[=:]\s*["\']?([a-zA-Z0-9_-]{32,})',
        re.I,
    )
    for path in paths:
        with path.open('rb') as stream:
            tail = b''
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                block = tail + chunk
                if any(value in block for value in forbidden):
                    raise ExportError(
                        'Local credential value found in bundle; refusing export'
                    )
                for match in pattern.finditer(block):
                    token = match.group(1).lower()
                    if not any(
                        marker in token
                        for marker in (
                            b'redacted',
                            b'example',
                            b'replace',
                            b'placeholder',
                        )
                    ):
                        raise ExportError(
                            f'Possible credential assignment in {path.name}; value withheld'
                        )
                tail = block[-1024:]


def validate_bundle(bundle_root, source_root):
    root = Path(bundle_root).resolve()
    source_root = Path(source_root).resolve()
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    schema = json.loads((source_root / 'contracts/v1/manifest.schema.json').read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(manifest)
    columns = (
        (source_root / 'contracts/v1/observations.columns.txt')
        .read_text()
        .strip()
        .split(',')
    )
    if len(columns) != 19:
        raise ExportError('Unexpected approved column contract')
    paths, prefixes = set(), set()
    keys, actual_sources = set(), {}
    validated = blocked = exported = precision = 0
    for entry in manifest['datasets']:
        key = (entry['source_code'], entry['dataset_code'])
        if key in keys:
            raise ExportError('Duplicate dataset identity in manifest')
        keys.add(key)
        for prefix in ('prepared', 'quality', 'geography_mapping'):
            file_key = {
                'prepared': 'prepared_file',
                'quality': 'quality_report',
                'geography_mapping': 'geography_mapping_file',
            }[prefix]
            hash_key = {
                'prepared': 'prepared_sha256',
                'quality': 'quality_sha256',
                'geography_mapping': 'geography_mapping_sha256',
            }[prefix]
            if file_key in entry:
                if hash_key not in entry:
                    raise ExportError('Manifest file lacks a checksum')
                paths.add(verify_checksum(root, entry[file_key], entry[hash_key]))
        for artifact in entry.get('input_artifacts', []):
            if 'relative_path' not in artifact:
                raise ExportError('This bundle requires retained input artifact bytes')
            paths.add(
                verify_checksum(root, artifact['relative_path'], artifact['sha256'])
            )
        quality = json.loads(contained_path(root, entry['quality_report']).read_text())
        if quality['status'] != entry['status']:
            raise ExportError('Quality status and manifest publishability disagree')
        relative = entry['quality_report'].split('/')
        if len(relative) < 4 or relative[0] != 'releases':
            raise ExportError('Quality report is not within a versioned release')
        prefix = '/'.join(relative[:2])
        prefixes.add(prefix)
        if entry['dataset_code'] == 'tax_area_2025':
            if (
                entry['status'] != 'blocked'
                or entry.get('prepared_file')
                or entry.get('expected_observations') != 0
            ):
                raise ExportError(
                    'Incomplete tax data must remain blocked without observations'
                )
            blocked += 1
            continue
        source = quality['source_id']
        geography_registry = {}
        if 'geography_mapping_file' in entry:
            geography_document = json.loads(
                contained_path(root, entry['geography_mapping_file']).read_text()
            )
            geography_registry = {
                (item['namespace'], item['code'], item['boundary_version']): item
                for item in geography_document['geographies']
            }
        actual_sources[source] = 0
        research = read_rows(
            contained_path(root, f'{prefix}/inputs/research/{source}.csv')
        )
        counts = quality['reconciliation']
        observed_kinds = {
            kind: sum(number_kind(row['value'])[0] == kind for row in research)
            for kind in ('finite', 'missing', 'invalid')
        }
        if (
            len(research) != counts['research_records']
            or observed_kinds['finite'] != counts['finite_nonmissing_records']
            or observed_kinds['missing'] != counts['missing_observations']
            or observed_kinds['invalid'] != counts['invalid_observations']
        ):
            raise ExportError('Research classification/count reconciliation failed')
        excluded = read_rows(
            verify_checksum(
                root, quality['exclusions_file'], quality['exclusions_sha256']
            )
        )
        consumed = set()
        for row in excluded:
            index = int(row['research_row_number'])
            if (
                index in consumed
                or not 2 <= index <= len(research) + 1
                or json.loads(row['research_metadata_json']) != research[index - 2]
            ):
                raise ExportError('Exclusion report does not preserve its source row')
            consumed.add(index)
        if 'prepared_file' in entry:
            with contained_path(root, entry['prepared_file']).open(
                encoding='utf-8', newline=''
            ) as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != columns:
                    raise ExportError(
                        'Observation columns/order differ from the 19-column contract'
                    )
                identities = set()
                for row in reader:
                    if None in row or any(
                        row[field] == ''
                        for field in columns
                        if field not in ('period_start', 'period_end')
                    ):
                        raise ExportError(
                            'Malformed or missing required observation fields'
                        )
                    if number_kind(row['value'])[0] != 'finite':
                        raise ExportError('Nonfinite or missing exported value')
                    if (row['source_code'], row['dataset_code']) != key:
                        raise ExportError('Observation belongs to a different dataset')
                    identity = (row['series_key'], row['reference_date'])
                    if identity in identities:
                        raise ExportError('Duplicate exported series/date')
                    identities.add(identity)
                    reference = date.fromisoformat(row['reference_date'])
                    if (
                        row['period_start']
                        and row['period_end']
                        and date.fromisoformat(row['period_start'])
                        > date.fromisoformat(row['period_end'])
                    ):
                        raise ExportError('Reversed observation period')
                    metadata = json.loads(row['observation_metadata_json'])
                    if (
                        not isinstance(metadata, dict)
                        or len(row['observation_metadata_json'].encode()) > 16384
                    ):
                        raise ExportError('Invalid observation metadata object/size')
                    index = metadata['research_row_number']
                    if index in consumed or not 2 <= index <= len(research) + 1:
                        raise ExportError('Source row exported/excluded twice')
                    original = research[index - 2]
                    consumed.add(index)
                    if (
                        Decimal(original['value']) != Decimal(row['value'])
                        or row['reference_date'] != original['date']
                    ):
                        raise ExportError('Source date/value changed during export')
                    if (
                        row['geography_code'] != original['geo_id']
                        or row['geography_name'] != original['geo_name']
                        or row['unit'] != original['unit']
                    ):
                        raise ExportError('Source geography identity or unit changed')
                    if (
                        row['segment_code'] != original['housing_category']
                        or row['seasonal_adjustment'] != original['seasonal_adjustment']
                    ):
                        raise ExportError('Source segment/adjustment changed')
                    if row['frequency'] != {'five_year_survey': 'multi_year'}.get(
                        original['time_frequency'], original['time_frequency']
                    ):
                        raise ExportError('Source frequency changed')
                    if metadata['geography']['property_address_eligible'] is not False:
                        raise ExportError(
                            'Display selection cannot certify property addresses'
                        )
                    geography_key = (
                        row['geography_namespace'],
                        row['geography_code'],
                        row['boundary_version'],
                    )
                    if geography_registry.get(geography_key) != metadata['geography']:
                        raise ExportError(
                            'Observation geography disagrees with the versioned mapping'
                        )
                    if source.startswith('acs_') and (
                        row['period_start'],
                        row['period_end'],
                    ) != ('2020-01-01', '2024-12-31'):
                        raise ExportError('ACS survey period lost')
                    if source.startswith('acs_'):
                        moe = metadata['acs']['margin_of_error_90pct']
                        original_moe = original['margin_of_error_90pct']
                        if (moe is None) != (
                            number_kind(original_moe)[0] != 'finite'
                        ) or (
                            moe is not None and Decimal(moe) != Decimal(original_moe)
                        ):
                            raise ExportError('ACS margin of error changed')
                    actual_sources[source] += 1
                    precision += int(
                        metadata['b1_numeric_24_8_requires_explicit_precision_policy']
                    )
        if (
            len(consumed) != len(research)
            or len(excluded) != counts['excluded_records']
        ):
            raise ExportError('Research rows are not fully accounted for')
        if (
            actual_sources[source] != counts['exported_records']
            or actual_sources[source] != entry['expected_observations']
        ):
            raise ExportError('Export observation count mismatch')
        exported += actual_sources[source]
        if entry['status'] == 'validated':
            validated += 1
        else:
            blocked += 1
    if len(prefixes) != 1:
        raise ExportError('A bundle must reference one complete bridge release')
    prefix = next(iter(prefixes))
    verify_research_inventory(
        root,
        source_root,
        json.loads(
            contained_path(root, f'{prefix}/metadata/input_inventory.json').read_text()
        ),
    )
    verify_rental_reports(root, prefix)
    inventory_path = contained_path(root, f'{prefix}/SHA256SUMS.json')
    inventory = json.loads(inventory_path.read_text())
    for relative, digest in inventory.items():
        paths.add(verify_checksum(root, relative, digest))
    actual_files = {
        p.resolve()
        for p in contained_path(root, prefix).rglob('*')
        if p.is_file() and p != inventory_path
    }
    if actual_files != {contained_path(root, path).resolve() for path in inventory}:
        raise ExportError('Checksum inventory does not cover all release files')
    reconciliation = json.loads(
        contained_path(root, f'{prefix}/quality/reconciliation.json').read_text()
    )
    if reconciliation['exported_observations'] != exported:
        raise ExportError('Global exported count mismatch')
    raw_audit = json.loads(
        contained_path(
            root,
            f'{prefix}/quality/independent_raw_audit/independent_live_validation.json',
        ).read_text()
    )
    if (
        raw_audit.get('errors')
        or raw_audit.get('status') != 'PASSED_WITH_DOCUMENTED_LIMITATIONS'
    ):
        raise ExportError('Independent raw/prepared audit did not pass')
    scan_credentials(paths | {root / 'manifest.json', inventory_path}, source_root)
    return {
        'contract': 'northstar-prepared-data/v1',
        'validated_datasets': validated,
        'blocked_datasets': blocked,
        'exported_observations': exported,
        'database_precision_policy_required_records': precision,
        'checksummed_files': len(inventory),
        'source_counts': actual_sources,
        'original_statistical_records': reconciliation['statistical_research_records'],
        'missing_observations': reconciliation['missing_observations'],
        'invalid_observations': reconciliation['invalid_observations'],
        'excluded_finite_records': reconciliation['excluded_finite_records'],
    }
