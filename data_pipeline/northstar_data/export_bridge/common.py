import csv
from decimal import Decimal, InvalidOperation, localcontext
import hashlib
import json
from pathlib import Path
from northstar_data.layout import resolve_existing_path


class ExportError(ValueError):
    pass


def sha256(path):
    with resolve_existing_path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def json_text(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
        separators=(',', ':'),
    )


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        + '\n',
        encoding='utf-8',
        newline='\n',
    )


def read_rows(path):
    with resolve_existing_path(path).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write_rows(path, columns, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def number_kind(text):
    if not isinstance(text, str):
        return 'invalid', None
    if text.strip().lower() in ('', '.', 'null', 'na', 'n/a'):
        return 'missing', None
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        return 'invalid', None
    if not value.is_finite():
        return 'invalid', None
    return 'finite', value


def exceeds_database_scale(value):
    with localcontext() as context:
        context.prec = max(64, len(value.as_tuple().digits) + 16)
        return value != value.quantize(Decimal('0.00000001'))


def contained_path(root, relative):
    root = Path(root).resolve()
    if (
        not isinstance(relative, str)
        or not relative
        or '\\' in relative
        or ':' in relative
    ):
        raise ExportError('Invalid bundle path')
    if any(part in ('', '.', '..') for part in relative.split('/')):
        raise ExportError('Noncanonical bundle path')
    path = root / relative
    for parent in [path, *path.parents]:
        if parent == root:
            break
        if parent.is_symlink():
            raise ExportError('Bundle symlinks are not permitted')
    if not path.resolve().is_relative_to(root):
        raise ExportError('Path escapes bundle root')
    return resolve_existing_path(path)
