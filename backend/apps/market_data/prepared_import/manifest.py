import hashlib
import json
from pathlib import Path

from django.conf import settings
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from .artifacts import safe_open, strict_json
from .errors import ImportRejected


def load_manifest(root):
    root = Path(root)
    if not root.exists():
        return None
    if (
        not root.is_dir()
        or root.is_symlink()
        or (hasattr(root, 'is_junction') and root.is_junction())
    ):
        raise ImportRejected(
            'INPUT_FORMAT',
            'Use an unpacked directory; archive ingestion is not supported',
        )
    if (
        not (root / 'manifest.json').exists()
        and not (root / 'manifest.json').is_symlink()
    ):
        return None
    with safe_open(root, 'manifest.json', settings.MARKET_MAX_JSON_BYTES) as stream:
        data = stream.read(settings.MARKET_MAX_JSON_BYTES + 1)
    if len(data) > settings.MARKET_MAX_JSON_BYTES:
        raise ImportRejected('FILE_LIMIT', 'Manifest exceeds its byte limit')
    manifest = strict_json(data)
    schema = strict_json(
        (Path(settings.MARKET_CONTRACT_ROOT) / 'manifest.schema.json').read_bytes()
    )
    try:
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(manifest)
    except ValidationError as error:
        raise ImportRejected(
            'MANIFEST_SCHEMA', 'Manifest does not satisfy northstar-prepared-data/v1'
        ) from error
    if len(manifest['datasets']) > settings.MARKET_MAX_DATASETS:
        raise ImportRejected('DATASET_LIMIT', 'Manifest contains too many datasets')
    identities = [
        (entry['source_code'], entry['dataset_code']) for entry in manifest['datasets']
    ]
    if len(identities) != len(set(identities)):
        raise ImportRejected('DATASET_DUPLICATE', 'Manifest repeats a dataset identity')
    return manifest, data


def fingerprint(entry):
    # Paths and bundle generation time are transport, not release identity.
    descriptor = {
        key: entry.get(key)
        for key in (
            'source_code',
            'dataset_code',
            'scope_id',
            'snapshot_type',
            'contract_schema',
            'preparation_version',
            'prepared_sha256',
            'quality_sha256',
            'expected_observations',
            'retrieved_at',
            'source_published_at',
            'geography_mapping_sha256',
        )
    }
    descriptor['contract_version'] = 'northstar-prepared-data/v1'
    descriptor['precision_policy'] = 'exact_numeric_34_18/v1'
    descriptor['artifacts'] = sorted(
        [
            {
                key: item.get(key)
                for key in (
                    'sha256',
                    'role',
                    'source_url',
                    'retrieved_at',
                    'original_publisher',
                    'notes',
                )
            }
            for item in entry.get('input_artifacts', [])
        ],
        key=lambda item: json.dumps(item, sort_keys=True),
    )
    canonical = json.dumps(
        descriptor, sort_keys=True, separators=(',', ':'), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()
