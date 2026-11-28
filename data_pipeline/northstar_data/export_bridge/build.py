"""Build a versioned local bundle from preserved research derivatives, offline."""

from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

from northstar_data.layout import resolve_legacy_path
from . import PREPARATION_VERSION
from .availability import rental_availability
from .common import (
    ExportError,
    exceeds_database_scale,
    json_text,
    number_kind,
    read_rows,
    sha256,
    write_json,
    write_rows,
)
from .geography import GeographyReferences
from .mappings import DATASETS, METRICS, metric_for, periods


def input_snapshot(root):
    paths = [p for p in (root / 'data').rglob('*') if p.is_file()]
    paths += list((root / 'contracts/v1').glob('*'))
    paths += [
        root / f'docs/data_pipeline/research/{name}'
        for name in (
            'data_dictionary.md',
            'SOURCE_SCHEMA_CONTRACTS.md',
            'FINAL_SOURCE_REPORT.md',
        )
    ]
    return {
        p.relative_to(root).as_posix(): sha256(p) for p in sorted(paths) if p.is_file()
    }


def code_fingerprint():
    paths = sorted(Path(__file__).parent.glob('*.py'))
    paths.append(Path(__file__).parents[2] / 'audit_live_data.py')
    return hashlib.sha256(
        ''.join(f'{p.name}:{sha256(p)}\n' for p in paths).encode()
    ).hexdigest()


def observation(source, row, index, geography):
    spec = DATASETS[source]
    frequency, start, end = periods(row)
    metric = metric_for(source, row)
    kind, value = number_kind(row['value'])
    if kind != 'finite':
        raise ExportError('Only finite observations can be serialized')
    geo = geography.identify(source, row)
    metadata = {
        'research_row_number': index,
        'research_value_text': row['value'],
        'source_metadata': {
            key: val for key, val in row.items() if key not in ('date', 'value')
        },
        'geography': geo,
        'b1_numeric_24_8_requires_explicit_precision_policy': exceeds_database_scale(
            value
        ),
    }
    if source.startswith('acs_'):
        _, moe = number_kind(row['margin_of_error_90pct'])
        metadata['acs'] = {
            'survey_vintage': row['survey_vintage'],
            'estimate_period_start': start,
            'estimate_period_end': end,
            'reference_date_is_vintage_label_not_point_measurement': True,
            'margin_of_error_90pct': format(moe, 'f') if moe is not None else None,
            'estimate_raw': row['value_raw'],
            'margin_of_error_raw': row['margin_of_error_90pct_raw'],
            'margin_of_error_suppressed_or_unavailable': moe is None,
        }
    if source == 'fhfa_metro':
        _, error = number_kind(row.get('index_standard_error', ''))
        metadata['fhfa'] = {
            'base_period': '1995Q1=100',
            'index_standard_error': format(error, 'f') if error is not None else None,
            'index_standard_error_raw': row.get('index_standard_error_raw'),
            'index_value_raw': row.get('value_raw'),
        }
    record = {
        'source_code': spec['source_code'],
        'dataset_code': spec['dataset_code'],
        'series_key': f'{source}:{row["metric"]}:{row["geo_id"]}',
        'metric_code': metric,
        'geography_namespace': geo['namespace'],
        'geography_code': geo['code'],
        'geography_name': geo['name'],
        'geography_level': geo['level'],
        'boundary_version': geo['boundary_version'],
        'reference_date': row['date'],
        'period_start': start,
        'period_end': end,
        'value': format(value, 'f'),
        'unit': row['unit'],
        'frequency': frequency,
        'segment_code': row['housing_category'],
        'seasonal_adjustment': row['seasonal_adjustment'],
        'methodology_code': spec['methodology_code'],
        'observation_metadata_json': json_text(metadata),
    }
    if len(record['observation_metadata_json'].encode('utf-8')) > 16384:
        raise ExportError('Observation metadata exceeds B1 bound')
    return record


def export_dataset(source, rows, geography):
    spec = DATASETS[source]
    counts = Counter(
        research_records=len(rows),
        finite_nonmissing_records=0,
        missing_observations=0,
        invalid_observations=0,
        exported_records=0,
        excluded_finite_records=0,
    )
    output, exclusions, identities = [], [], set()
    precision = 0
    for index, row in enumerate(rows, start=2):
        kind, value = number_kind(row.get('value', ''))
        counts[
            {
                'finite': 'finite_nonmissing_records',
                'missing': 'missing_observations',
                'invalid': 'invalid_observations',
            }[kind]
        ] += 1
        reason = {
            'missing': 'original_missing_observation',
            'invalid': 'invalid_or_nonfinite_observation',
        }.get(kind)
        if row.get('source_id') != source:
            raise ExportError('Unexpected research source identity')
        metric_for(source, row)
        periods(row)
        geo = geography.identify(source, row)
        if kind == 'finite':
            if spec.get('blocker'):
                reason = 'blocked_scope_no_state_benchmark_contract'
            elif (
                source == 'acs_2024_counties'
                and not geo['market_data_display_eligible']
            ):
                reason = 'full_utah_county_not_partial_northstar_scope'
            elif abs(value) >= Decimal('10000000000000000'):
                reason = 'outside_b1_numeric_integral_range'
            else:
                record = observation(source, row, index, geography)
                key = (record['series_key'], record['reference_date'])
                if key in identities:
                    raise ExportError('Duplicate source series/date')
                identities.add(key)
                output.append(record)
                counts['exported_records'] += 1
                precision += int(exceeds_database_scale(value))
        if reason:
            if kind == 'finite':
                counts['excluded_finite_records'] += 1
            exclusions.append(
                {
                    'research_row_number': index,
                    'series_key': f'{source}:{row.get("metric", "")}:{row.get("geo_id", "")}',
                    'reference_date': row.get('date', ''),
                    'classification': kind,
                    'reason': reason,
                    'research_metadata_json': json_text(row),
                }
            )
    counts['excluded_records'] = len(exclusions)
    assert (
        counts['research_records']
        == counts['finite_nonmissing_records']
        + counts['missing_observations']
        + counts['invalid_observations']
    )
    assert (
        counts['research_records']
        == counts['exported_records'] + counts['excluded_records']
    )
    assert (
        counts['finite_nonmissing_records']
        == counts['exported_records'] + counts['excluded_finite_records']
    )
    return output, exclusions, dict(counts), precision


def build_bundle(root, output=None, generated_at=None):
    from .validation import validate_bundle

    root = Path(root).resolve()
    output = Path(output or root / 'market_import_drop').resolve()
    if (
        not output.is_relative_to(root)
        or any(
            output.is_relative_to(root / name)
            for name in (
                'data',
                'docs',
                'data_pipeline',
                'contracts',
                'backend',
                'frontend',
            )
        )
        or output == root
    ):
        raise ExportError(
            'Export output must be a separate directory within this workspace'
        )
    snapshot = input_snapshot(root)
    code_hash = code_fingerprint()
    fingerprint = hashlib.sha256(
        json_text(
            {'inputs': snapshot, 'code': code_hash, 'version': PREPARATION_VERSION}
        ).encode()
    ).hexdigest()
    release_id = 'v1-' + fingerprint[:24]
    prefix = f'releases/{release_id}'
    if (output / 'manifest.json').exists():
        existing = json.loads((output / 'manifest.json').read_text())
        files = [entry.get('quality_report', '') for entry in existing['datasets']]
        if files and all(path.startswith(prefix + '/') for path in files):
            result = validate_bundle(output, root)
            return result | {'result': 'REUSED', 'release_id': release_id}
    output.mkdir(parents=True, exist_ok=True)
    if (output / prefix).exists():
        raise ExportError(
            'An immutable release directory already exists without a matching active manifest'
        )
    staging = output / f'.staging-{uuid.uuid4().hex}'
    release = staging / prefix
    release.mkdir(parents=True)
    ref = lambda relative: f'{prefix}/{relative}'
    columns = (
        (root / 'contracts/v1/observations.columns.txt').read_text().strip().split(',')
    )
    original_provenance = json.loads(
        (root / 'data/reports/source_provenance.json').read_text()
    )
    copied = {}

    def retain(path, relative, role, **metadata):
        destination = release / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        item = {
            'relative_path': ref(relative),
            'sha256': sha256(destination),
            'role': role,
            **metadata,
        }
        copied[path.relative_to(root).as_posix()] = item
        return item

    raw_artifacts = {}
    for source, provenance in sorted(original_provenance.items()):
        path = resolve_legacy_path(root, provenance['raw_path'])
        if sha256(path) != provenance['sha256']:
            raise ExportError('Original source checksum mismatch')
        raw_artifacts[source] = retain(
            path,
            'inputs/raw/' + path.name,
            'source_input',
            source_url=provenance['source_url'],
            retrieved_at=provenance['source_retrieved_at_utc'],
            original_publisher={
                'fred_mortgage30us': 'Freddie Mac',
                'fred_cpiaucsl': 'US Bureau of Labor Statistics',
            }.get(
                source,
                (
                    'US Census Bureau'
                    if source.startswith('acs_')
                    else (
                        'Utah UGRC'
                        if source.startswith('gis_')
                        else (
                            'Zillow Research'
                            if source.startswith(('zhvi_', 'zori_'))
                            else 'Federal Housing Finance Agency'
                        )
                    )
                ),
            ),
            notes=provenance.get(
                'original_representation', 'Original source representation'
            ),
        )
    for name in (
        'approved_municipalities.csv',
        'approved_zip_candidates.csv',
        'customer_coverage.geojson',
    ):
        retain(
            root / 'data/prepared' / name,
            'inputs/geography/' + name,
            'geographic_reference',
        )
    for name in (
        'source_provenance.json',
        'verified_geographic_scope_quality.json',
        'municipal_boundary_review.csv',
        'http_response_provenance.json',
    ):
        retain(
            root / 'data/reports' / name,
            'inputs/research_reports/' + name,
            'quality_report',
        )
    for path in sorted((root / 'data/raw/source_documentation').glob('*')):
        if path.is_file():
            retain(path, 'inputs/source_documentation/' + path.name, 'source_input')
    for name in (
        'data_dictionary.md',
        'SOURCE_SCHEMA_CONTRACTS.md',
        'FINAL_SOURCE_REPORT.md',
    ):
        retain(
            root / 'docs/data_pipeline/research' / name,
            'inputs/dictionary/' + name,
            'quality_report',
        )
    for name in ('manifest.schema.json', 'observations.columns.txt'):
        retain(
            root / 'contracts/v1' / name, 'inputs/contracts/' + name, 'quality_report'
        )
    write_json(
        release / 'metadata/input_inventory.json',
        {
            'inputs': snapshot,
            'retained_files': copied,
            'preparation_version': PREPARATION_VERSION,
            'preparation_code_sha256': code_hash,
        },
    )
    write_json(release / 'metadata/source_registry.json', original_provenance)
    write_json(
        release / 'metadata/field_mappings.json',
        {
            'datasets': DATASETS,
            'metrics': METRICS,
            'decimal_policy': 'Exact research Decimal strings are retained without rounding or floats. B2 must decide and disclose NUMERIC(24,8) quantization; database importing is not tested here.',
            'source_boundary_policy': 'Unknown historical source polygon versions are explicitly labelled unknown_source_boundary_version; no invented historical GIS vintage.',
            'source_published_at_policy': 'Null unless an actual source release timestamp is verified; retrieval/HTTP Last-Modified are not substituted.',
        },
    )
    geography = GeographyReferences(root)
    entries, reconciliation, rentals = [], [], {}
    for source, spec in sorted(DATASETS.items()):
        research_path = root / f'data/prepared/{source}.csv'
        rows = read_rows(research_path)
        original_quality = json.loads(
            (root / f'data/reports/{source}_quality.json').read_text()
        )
        if original_quality.get('observations') != len(rows) or original_quality.get(
            'errors'
        ):
            raise ExportError('Research quality/count gate failed')
        observations, exclusions, counts, precision = export_dataset(
            source, rows, geography
        )
        research_input = retain(
            research_path,
            f'inputs/research/{source}.csv',
            'source_input',
            notes='Preserved research derivative; not the v1 observations file',
        )
        qa_input = retain(
            root / f'data/reports/{source}_quality.json',
            f'inputs/research_reports/{source}_quality.json',
            'quality_report',
        )
        excluded_path = f'quality/excluded/{source}.csv'
        write_rows(
            release / excluded_path,
            [
                'research_row_number',
                'series_key',
                'reference_date',
                'classification',
                'reason',
                'research_metadata_json',
            ],
            exclusions,
        )
        if source.startswith('zori_'):
            rentals[source] = rental_availability(rows)
        status = (
            'blocked'
            if spec.get('blocker') or counts['invalid_observations']
            else 'validated'
        )
        quality = {
            'source_id': source,
            'dataset': spec,
            'status': status,
            'publishable_contract_candidate': status == 'validated',
            'reconciliation': counts,
            'excluded_reasons': dict(Counter(row['reason'] for row in exclusions)),
            'exclusions_file': ref(excluded_path),
            'exclusions_sha256': sha256(release / excluded_path),
            'research_sha256': sha256(research_path),
            'preparation_code_sha256': code_hash,
            'database_precision_policy_required_records': precision,
            'historical_source_boundaries_not_certified': source.startswith(
                ('zhvi_', 'zori_', 'fhfa_')
            ),
            'measurement': {
                'source_units': sorted({row['unit'] for row in rows}),
                'source_metrics': sorted({row['metric'] for row in rows}),
                'source_housing_segments': sorted(
                    {row['housing_category'] for row in rows}
                ),
                'source_adjustments': sorted(
                    {row['seasonal_adjustment'] for row in rows}
                ),
            },
            'notes': [spec['blocker']] if spec.get('blocker') else [],
        }
        quality_path = f'quality/{source}.json'
        write_json(release / quality_path, quality)
        provenance = original_provenance[source]
        entry = {key: spec[key] for key in ('source_code', 'dataset_code', 'scope_id')}
        entry.update(
            status=status,
            snapshot_type='complete',
            preparation_version=PREPARATION_VERSION,
            contract_schema='market-observations/v1',
            expected_observations=len(observations),
            quality_report=ref(quality_path),
            quality_sha256=sha256(release / quality_path),
            retrieved_at=provenance['source_retrieved_at_utc'],
            source_published_at=None,
            input_artifacts=[raw_artifacts[source], research_input, qa_input],
            geography_mapping_file=ref('metadata/geography.json'),
            notes=spec.get(
                'blocker',
                'Complete configured-scope snapshot; exact research decimals; historical source geometry may be unversioned. Full database publication/precision validation remains B2.',
            ),
        )
        if observations:
            csv_path = f'observations/{source}.csv'
            write_rows(release / csv_path, columns, observations)
            entry.update(
                prepared_file=ref(csv_path), prepared_sha256=sha256(release / csv_path)
            )
        elif status == 'validated':
            raise ExportError('Validated dataset has no observations')
        entries.append(entry)
        reconciliation.append(
            {
                'source_id': source,
                'dataset_code': spec['dataset_code'],
                'status': status,
                **counts,
                'precision_policy_required_records': precision,
            }
        )
    tax_path = root / 'data/prepared/tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv'
    tax_rows = read_rows(tax_path)
    tax_input = retain(
        tax_path,
        'inputs/research/' + tax_path.name,
        'source_input',
        notes='Four-row inherited Morgan browser excerpt, not the missing statewide PDF',
    )
    tax_quality = {
        'status': 'blocked',
        'publishable_contract_candidate': False,
        'research_records': len(tax_rows),
        'exported_records': 0,
        'cause': 'Original 2025 Utah tax-area PDF absent; partial Morgan browser excerpt and no parcel/tax-area crosswalk.',
        'excerpt_rows': tax_rows,
    }
    write_json(release / 'quality/tax_area_2025.json', tax_quality)
    entries.append(
        {
            'source_code': 'utah_property_tax',
            'dataset_code': 'tax_area_2025',
            'scope_id': 'northstar_local_v2',
            'status': 'blocked',
            'snapshot_type': 'partial',
            'expected_observations': 0,
            'quality_report': ref('quality/tax_area_2025.json'),
            'quality_sha256': sha256(release / 'quality/tax_area_2025.json'),
            'source_published_at': None,
            'retrieved_at': None,
            'input_artifacts': [tax_input],
            'notes': tax_quality['cause'],
        }
    )
    write_json(release / 'metadata/geography.json', geography.report())
    write_json(
        release / 'metadata/input_inventory.json',
        {
            'inputs': snapshot,
            'retained_files': copied,
            'preparation_version': PREPARATION_VERSION,
            'preparation_code_sha256': code_hash,
        },
    )
    for entry in entries:
        if 'geography_mapping_file' in entry:
            entry['geography_mapping_sha256'] = sha256(
                release / 'metadata/geography.json'
            )
    write_json(release / 'quality/rental_availability.json', rentals)
    write_json(
        release / 'quality/reconciliation.json',
        {
            'datasets': reconciliation,
            'statistical_research_records': sum(
                row['research_records'] for row in reconciliation
            ),
            'exported_observations': sum(
                row['exported_records'] for row in reconciliation
            ),
            'missing_observations': sum(
                row['missing_observations'] for row in reconciliation
            ),
            'invalid_observations': sum(
                row['invalid_observations'] for row in reconciliation
            ),
            'excluded_finite_records': sum(
                row['excluded_finite_records'] for row in reconciliation
            ),
            'tax_excerpt_records_separate_from_statistical_total': len(tax_rows),
        },
    )
    audit_dir = release / 'quality/independent_raw_audit'
    command = [
        sys.executable,
        str(root / 'data_pipeline/audit_live_data.py'),
        '--root',
        str(root),
        '--report-dir',
        str(audit_dir),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ExportError(
            'Independent raw/research audit failed; original files were not modified'
        )
    (release / 'quality/independent_raw_audit/stdout.txt').write_text(
        result.stdout, encoding='utf-8'
    )
    support_paths = (
        'metadata/input_inventory.json',
        'metadata/field_mappings.json',
        'metadata/source_registry.json',
        'quality/reconciliation.json',
        'quality/rental_availability.json',
        'quality/independent_raw_audit/independent_live_validation.json',
    )
    for entry in entries:
        entry['input_artifacts'].extend(
            {
                'relative_path': ref(path),
                'sha256': sha256(release / path),
                'role': 'quality_report',
                'notes': 'Executed offline export metadata/QA; no database import claimed',
            }
            for path in support_paths
        )
    if input_snapshot(root) != snapshot:
        raise ExportError(
            'Original source/research/contract files changed during export'
        )
    timestamp = generated_at or datetime.now(timezone.utc).isoformat()
    manifest = {
        'contract_version': 'northstar-prepared-data/v1',
        'generated_at': timestamp,
        'datasets': entries,
    }
    readme = f'''# Northstar offline v1 export\n\nPreparation: {PREPARATION_VERSION}\nRelease: {release_id}\n\nExact research decimal strings are retained; no imputation or source-value rounding.\nSee quality/reconciliation.json, rental_availability.json, metadata/geography.json and field_mappings.json.\nFHFA statewide scope and the partial tax excerpt remain blocked.\nAddress/parcel eligibility is never certified by display approval.\nHistorical Zillow/FHFA polygon vintages are explicitly unknown, not invented.\nB2 must approve NUMERIC(24,8) handling for higher-precision decimals.\nThis is a private local research handoff; no database import/publication or public redistribution is certified.\nOriginal sources, research CSVs, QA and provenance are retained under inputs/.\n'''
    (release / 'README.md').write_text(readme, encoding='utf-8')
    inventory = {
        ref(path.relative_to(release).as_posix()): sha256(path)
        for path in sorted(release.rglob('*'))
        if path.is_file()
    }
    write_json(release / 'SHA256SUMS.json', inventory)
    write_json(staging / 'manifest.json', manifest)
    validation = validate_bundle(staging, root)
    (output / 'releases').mkdir(exist_ok=True)
    release.rename(output / prefix)
    os.replace(staging / 'manifest.json', output / 'manifest.json')
    (staging / 'releases').rmdir()
    staging.rmdir()
    (output / 'README.md').write_text(
        readme.replace('See quality/', f'See {prefix}/quality/'), encoding='utf-8'
    )
    return validation | {'result': 'GENERATED', 'release_id': release_id}
