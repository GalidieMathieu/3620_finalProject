"""Path adapter: active monorepo layout and backward-compatible original test fixtures.

The original downloaded bytes are now at data/raw, data/prepared, data/reports.
Fixture roots (without a data/ folder) still support the original numbered paths.
"""

from pathlib import Path
from functools import lru_cache
import json


@lru_cache(maxsize=8)
def _relocations(root):
    path = Path(root) / 'data/relocation_index.json'
    return (
        json.loads(path.read_text(encoding='utf-8'))['paths'] if path.is_file() else {}
    )


def resolve_reference(root, relative):
    """Resolve an inventoried historical alias without changing sealed manifests.

    Only exact registered paths can redirect; traversal and external destinations
    are rejected. Existing paths (including isolated test fixtures) take priority.
    This helper is for local pipeline evidence, not the Django bundle importer.
    """
    root = Path(root).resolve()
    relative = str(relative).replace('\\', '/')
    if (
        relative.startswith('/')
        or ':' in relative
        or any(p in ('', '.', '..') for p in relative.split('/'))
    ):
        raise ValueError('Noncanonical repository reference')
    original = root / relative
    if original.exists():
        return original
    target = root / _relocations(str(root)).get(relative, relative)
    if not target.resolve().is_relative_to(root):
        raise ValueError('Relocation escaped repository')
    return target


def resolve_existing_path(path):
    """Read adapter for old absolute references from immutable release evidence."""
    path = Path(path)
    if path.exists():
        return path
    absolute = path.absolute()
    for parent in absolute.parents:
        if (parent / 'data/relocation_index.json').is_file():
            return resolve_reference(parent, absolute.relative_to(parent).as_posix())
    return path


_DIRS = {
    '01_raw_data': 'raw',
    '02_prepared_data': 'prepared',
    '03_quality_reports': 'reports',
    '06_work_handoff': None,
    '05_documentation': None,
}


def data_dir(root, legacy_name):
    root = Path(root)
    if (root / 'data').is_dir():
        part = _DIRS.get(legacy_name)
        if part is not None:
            return root / 'data' / part
        if legacy_name == '06_work_handoff':
            return root / 'docs' / 'data_pipeline' / 'original_handoff'
        if legacy_name == '05_documentation':
            return root / 'docs' / 'data_pipeline' / 'research'
    return root / legacy_name


def resolve_legacy_path(root, rel):
    root = Path(root)
    p = resolve_existing_path(root / rel)
    if p.exists():
        return p
    rel = Path(rel)
    if rel.parts and rel.parts[0] in _DIRS:
        return resolve_existing_path(
            data_dir(root, rel.parts[0]).joinpath(*rel.parts[1:])
        )
    return p
