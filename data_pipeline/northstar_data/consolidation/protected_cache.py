"""Retire inventoried protected test fixtures only after byte-preserving archival."""

import csv
import json
from pathlib import Path
import shutil

from .storage import dump, sha, write_csv


def archive(root):
    root = root.resolve()
    cache_root = root / '_data_acquisition_staging/.cache'
    inventory = json.loads(
        (root / 'docs/data/PROTECTED_CACHE_INVENTORY.json').read_text()
    )
    plan = []
    for row in inventory['files']:
        old = (root / row['original_path']).resolve()
        if not old.is_relative_to(cache_root.resolve()):
            raise ValueError('Protected-cache path escaped named workspace')
        target = (
            root
            / 'data/archive/generated_caches/protected_tests'
            / old.relative_to(cache_root)
        )
        if not target.resolve().is_relative_to(root / 'data/archive/generated_caches'):
            raise ValueError('Cache archive escaped workspace')
        plan.append(
            dict(
                row,
                final_destination=target.relative_to(root).as_posix(),
                classification='OLD_PYTEST_SYNTHETIC_FIXTURE_OR_CACHE_NOT_SOURCE_DATA',
            )
        )
    write_csv(root / 'docs/data/PROTECTED_CACHE_RELOCATION.csv', plan)
    for row in plan:
        old, new = root / row['original_path'], root / row['final_destination']
        if sha(old) != row['sha256']:
            raise ValueError('Protected-cache file changed after inventory')
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old, new)
        if sha(new) != row['sha256'] or new.stat().st_size != row['bytes']:
            raise ValueError('Protected-cache archival failed')
    # Complete verified copies exist before retiring any original cache file.
    parents = set()
    for row in plan:
        old = root / row['original_path']
        if sha(old) != row['sha256']:
            raise ValueError('Refusing retirement of changed cache file')
        for parent in old.parents:
            if not parent.is_relative_to(cache_root):
                break
            parents.add(parent)
        old.unlink()
    for parent in sorted(parents, key=lambda p: len(p.parts), reverse=True):
        try:
            parent.rmdir()
        except OSError:
            pass
    result = {
        'status': 'PASS',
        'files_inventoried_and_archived': len(plan),
        'bytes_preserved': sum(x['bytes'] for x in plan),
        'unique_bytes_lost': 0,
        'source_dataset_count_change': 0,
        'protected_cache_left': cache_root.exists(),
        'method': 'Separate pre-move inventory; complete copy2/SHA256 verification; individually verified file retirement; empty-directory rmdir only; no ACL changes.',
    }
    dump(root / 'docs/data/PROTECTED_CACHE_RECONCILIATION.json', result)
    previous = json.loads(
        (root / 'docs/data/INACCESSIBLE_GENERATED_LOCATIONS.json').read_text()
    )
    previous.update(
        status='RESOLVED_BY_VERIFIED_ARCHIVAL',
        resolution='PROTECTED_CACHE_RECONCILIATION.json',
    )
    dump(root / 'docs/data/INACCESSIBLE_GENERATED_LOCATIONS.json', previous)
    return result
