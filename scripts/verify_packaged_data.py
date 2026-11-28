#!/usr/bin/env python3
"""Offline SHA-256 check of relocated, UNMODIFIED original source files."""
from pathlib import Path
import hashlib, json, sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'data_pipeline'))
from northstar_data.layout import resolve_reference
ledger = json.loads((root/'docs/data_pipeline/original_file_path_mapping.json').read_text())
IMMUTABLE_PREFIXES = ('data/raw/','data/prepared/','data/reports/',
                      'docs/data_pipeline/research/','docs/data_pipeline/original_handoff/')
matched = 0
failures = []
for entry in ledger['entries']:
    rel = entry.get('new_path')
    if rel is None:
        continue
    if not rel.startswith(IMMUTABLE_PREFIXES):
        continue
    p = resolve_reference(root, rel)
    if not p.is_file():
        failures.append({'path':rel,'issue':'missing'})
        continue
    with p.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if digest != entry['original_sha256']:
        failures.append({'path':rel,'issue':'SHA256 mismatch'})
    else:
        matched += 1
for entry in ledger['excluded_incomplete_fragments']:
    assert entry['new_path'] is None
print(json.dumps({'verified_unmodified_files':matched,'excluded_incomplete_fragments':len(ledger['excluded_incomplete_fragments']), 'failures': failures},indent=2))
sys.exit(1 if failures else 0)
