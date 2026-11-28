"""Verify source/prepared files; produce a non-self-referential SHA-256 manifest."""

from northstar_data.layout import data_dir, resolve_legacy_path
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

IGNORE_DIRS = {'__pycache__', '.pytest_cache', '.git', '.venv', '.mypy_cache'}
SUSPICIOUS_ASSIGNMENT = re.compile(
    r'(?:CENSUS_API_KEY|FRED_API_KEY|api_key|access_token|password|secret)\s*[=:]\s*["\']?([a-f0-9]{32,})',
    re.I,
)
# Census keys are 40 hexadecimal characters; do not scan checksum fields as keys.
BARE_40_HEX = re.compile(r'(?<![a-f0-9])[a-f0-9]{40}(?![a-f0-9])', re.I)


def iter_files(root):
    root = Path(root)
    for f in sorted(root.rglob('*')):
        if (
            not f.is_file()
            or any(x in IGNORE_DIRS for x in f.relative_to(root).parts)
            or f.suffix == '.partial'
            or f.name == 'manifest.json'
        ):
            continue
        yield f


def checks(root):
    csv_results = []
    json_results = []
    secret_warnings = []
    for f in iter_files(root):
        rel = str(f.relative_to(root))
        if f.suffix.lower() == '.csv':
            try:
                df = pd.read_csv(f, dtype=str, keep_default_na=False, low_memory=False)
                csv_results.append(
                    {
                        'path': rel,
                        'rows': int(len(df)),
                        'columns': len(df.columns),
                        'readable': True,
                    }
                )
            except Exception as exc:
                csv_results.append(
                    {'path': rel, 'readable': False, 'error': type(exc).__name__}
                )
        elif f.suffix.lower() in ('.json', '.geojson'):
            try:
                json.loads(f.read_text(encoding='utf-8'))
                json_results.append({'path': rel, 'readable': True})
            except Exception as exc:
                json_results.append(
                    {'path': rel, 'readable': False, 'error': type(exc).__name__}
                )
        if f.suffix.lower() in (
            '.txt',
            '.md',
            '.py',
            '.json',
            '.csv',
            '.example',
            '.sh',
            '.ps1',
        ):
            content = f.read_text(encoding='utf-8', errors='replace')
            if SUSPICIOUS_ASSIGNMENT.search(content) or BARE_40_HEX.search(content):
                secret_warnings.append(
                    {
                        'path': rel,
                        'reason': 'possible credential; review before packaging',
                    }
                )
    return {
        'csv_readability': csv_results,
        'json_readability': json_results,
        'possible_secrets': secret_warnings,
        'all_readable': all(x['readable'] for x in csv_results + json_results),
        'secret_scan_passed': not secret_warnings,
    }


def _source_counts(root):
    from northstar_data.config import SOURCES

    root = Path(root)
    raw = data_dir(root, '01_raw_data')
    prepared_dir = data_dir(root, '02_prepared_data')
    reports_dir = data_dir(root, '03_quality_reports')
    provenance_file = reports_dir / 'source_provenance.json'
    provenance = (
        json.loads(provenance_file.read_text(encoding='utf-8'))
        if provenance_file.exists()
        else {}
    )
    raw_named, verified, prepared = 0, 0, 0
    for name, src in SOURCES.items():
        suffix = {
            'zillow': '.csv',
            'fred': '.csv',
            'fhfa': '.csv',
            'tax': '.pdf',
            'arcgis': '.geojson',
            'acs': '.json',
        }[src.kind]
        path = raw / f'{name}{suffix}'
        if not path.is_file():
            continue
        raw_named += 1
        verified_hash = provenance.get(name, {}).get('sha256')
        if (
            not verified_hash
            or hashlib.sha256(path.read_bytes()).hexdigest() != verified_hash
        ):
            continue
        verified += 1
        dest = prepared_dir / f'{name}.csv'
        report = reports_dir / f'{name}_quality.json'
        if dest.exists() and report.exists():
            status = json.loads(report.read_text(encoding='utf-8')).get('status')
            if status in ('PREPARED_AND_TESTED', 'PREPARED_WITH_WARNINGS'):
                prepared += 1
    excerpt = prepared_dir / 'tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv'
    sample_count = int(len(pd.read_csv(excerpt))) if excerpt.exists() else 0
    return raw_named, verified, prepared, sample_count


def manifest(root):
    root = Path(root)
    files = []
    for f in iter_files(root):
        data = f.read_bytes()
        files.append(
            {
                'path': f.relative_to(root).as_posix(),
                'sha256': hashlib.sha256(data).hexdigest(),
                'bytes': len(data),
            }
        )
    raw_named, originals, prepared, sample_count = _source_counts(root)
    return {
        'project': 'Northstar market data phases 1 and 2',
        'package_stage': (
            'INTERMEDIATE_DATA_PREPARATION'
            if prepared == 0
            else 'PARTIAL_REAL_DATA_PREPARED_REVIEW_REQUIRED'
        ),
        'manifest_created_utc': datetime.now(timezone.utc).isoformat(),
        'files': files,
        'file_count': len(files),
        'source_named_raw_files_present': raw_named,
        'official_original_files_present': originals,
        'live_source_datasets_prepared': prepared,
        'partial_tax_excerpt_observations': sample_count,
        'source_of_truth_for_status': (
            'data/reports/run_status.json'
            if (root / 'data').is_dir()
            else '03_quality_reports/run_status.json'
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    c = checks(args.root)
    if not c['all_readable'] or not c['secret_scan_passed']:
        raise SystemExit('Package validation failed: ' + json.dumps(c, indent=2))
    (
        args.root
        / (
            'docs/data_pipeline/research_manifest_generated.json'
            if (args.root / 'data').is_dir()
            else 'manifest.json'
        )
    ).write_text(json.dumps(manifest(args.root), indent=2), encoding='utf-8')
    print(
        json.dumps(
            {
                'status': 'PASSED',
                'files': len(list(iter_files(args.root))),
                'csv_files': len(c['csv_readability']),
                'json_files': len(c['json_readability']),
                'suspicious_credential_files': len(c['possible_secrets']),
            },
            indent=2,
        )
    )


if __name__ == '__main__':
    main()
