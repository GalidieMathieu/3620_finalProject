"""Reproducibly package checked Northstar intermediate data for ChatGPT Work.

Usage: python create_archive.py --root .. --output /path/to/final.zip
"""

from northstar_data.layout import data_dir, resolve_legacy_path
import argparse
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from verify_package import checks, iter_files, manifest

PACKAGE_DIR_NAME = 'Northstar_Market_Data'


def create(root, output):
    root = Path(root).resolve()
    output = Path(output).resolve()
    if root == output.parent or root in output.parents:
        raise ValueError('ZIP output must be placed outside package source tree')
    validation = checks(root)
    if not validation['all_readable'] or not validation['secret_scan_passed']:
        raise ValueError(
            'Unreadable CSV/JSON or possible credentials; see verifier for details'
        )
    (data_dir(root, '03_quality_reports')).mkdir(exist_ok=True)
    report = {
        'checked_utc': datetime.now(timezone.utc).isoformat(),
        'csv_files_checked': len(validation['csv_readability']),
        'json_files_checked': len(validation['json_readability']),
        'all_readable': validation['all_readable'],
        'credential_scan_passed': validation['secret_scan_passed'],
        'note': 'ZIP member CRC and hashes are checked after archive creation; cannot be placed in self-referential manifest',
    }
    (data_dir(root, '03_quality_reports') / 'prepackage_validation.json').write_text(
        json.dumps(report, indent=2), encoding='utf-8'
    )
    m = manifest(root)
    (
        root
        / (
            'docs/data_pipeline/research_manifest_generated.json'
            if (root / 'data').is_dir()
            else 'manifest.json'
        )
    ).write_text(json.dumps(m, indent=2), encoding='utf-8')
    output.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(
        output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=8
    ) as z:
        for p in list(iter_files(root)) + [root / 'manifest.json']:
            z.write(
                p, arcname=(Path(PACKAGE_DIR_NAME) / p.relative_to(root)).as_posix()
            )
    with zipfile.ZipFile(output) as z:
        corrupt = z.testzip()
        if corrupt:
            raise ValueError(f'ZIP CRC failed for {corrupt}')
        stored = json.loads(z.read(f'{PACKAGE_DIR_NAME}/manifest.json'))
        if len(z.namelist()) != len(stored['files']) + 1:
            raise ValueError('Archive member count mismatch')
        for f in stored['files']:
            b = z.read(f'{PACKAGE_DIR_NAME}/{f["path"]}')
            if len(b) != f['bytes'] or hashlib.sha256(b).hexdigest() != f['sha256']:
                raise ValueError(f'Archive member integrity check failed: {f["path"]}')
    return {
        'output': str(output),
        'bytes': output.stat().st_size,
        'member_count': len(stored['files']) + 1,
        'official_original_files_present': stored['official_original_files_present'],
        'live_source_datasets_prepared': stored['live_source_datasets_prepared'],
        'crc_passed': True,
        'sha256_member_hashes_passed': True,
        'zip_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(create(args.root, args.output), indent=2))


if __name__ == '__main__':
    main()
