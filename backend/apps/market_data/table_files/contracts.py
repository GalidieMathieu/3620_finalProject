"""Pure contract helpers shared by offline gate and runtime importer."""
import copy
import hashlib
import json
import os
import shutil


def require_import_space(root, *, runtime=False):
    """Check workspace and configured Docker-volume filesystem headroom.

    This cannot measure the Windows backing drive from a Linux container;
    the host preflight is required as well. Neither check predicts total growth.
    """
    variable = 'NORTHSTAR_RUNTIME_FREE_GIB' if runtime else 'NORTHSTAR_MIN_FREE_GIB'
    minimum=int(os.environ.get(variable, '8' if runtime else '40'))
    if minimum<0:raise ValueError(variable + ' must be nonnegative')
    paths = [root] + [p for p in os.environ.get('NORTHSTAR_STORAGE_PATHS', '').split(os.pathsep) if p]
    for path in paths:
        available=shutil.disk_usage(path).free
        if available<minimum*1024**3:
            raise ValueError('Insufficient free storage for canonical import at %s: %.2f GiB available; %s GiB required. Free space on the workspace and Docker backing drive before retry.' % (path,available/1024**3,minimum))


def import_limits():
    """Bound operator overrides so accidental values cannot remove safeguards."""
    batch = int(os.environ.get('NORTHSTAR_IMPORT_BATCH_ROWS', '5000'))
    work = int(os.environ.get('NORTHSTAR_IMPORT_WORK_MEM_MB', '8'))
    if not 1 <= batch <= 20000:
        raise ValueError('NORTHSTAR_IMPORT_BATCH_ROWS must be between 1 and 20000')
    if not 1 <= work <= 16:
        raise ValueError('NORTHSTAR_IMPORT_WORK_MEM_MB must be between 1 and 16')
    return batch, work


def raw_copy_batches(stream, batch_rows, max_bytes=8 * 1024 * 1024):
    """Bound COPY statements while retaining exact CSV bytes and quoted NULLs.

    A CSV record can span physical lines. Escaped double quotes occur in pairs,
    so quote parity identifies record ends without parsing/re-encoding values.
    One original header is repeated for each server-side COPY HEADER statement.
    Memory is bounded by the byte budget plus one complete input record.
    """
    header = stream.readline()
    if not header:
        raise ValueError('Missing canonical CSV header')
    pending = bytearray(header)
    count = 0
    quoted = False
    for line in stream:
        pending.extend(line)
        quoted ^= bool(line.count(b'"') % 2)
        if not quoted:
            count += 1
            if count >= batch_rows or len(pending) >= max_bytes:
                yield bytes(pending), count
                pending = bytearray(header)
                count = 0
    if quoted:
        raise ValueError('Unterminated quoted canonical CSV record')
    if count:
        yield bytes(pending), count


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def amendment(root):
    return json.loads((root / 'contracts/sql_ready/v1_1/schema_amendment.json').read_text())


def effective_catalog(root):
    base = root / 'docs/architecture/postgre/SCHEMA_CATALOG.json'
    delta = amendment(root)
    if sha(base) != delta['baseline_catalog_sha256']:
        raise ValueError('Unexpected baseline schema checksum')
    catalog = copy.deepcopy(json.loads(base.read_text()))
    framework = json.loads((root / 'contracts/sql_ready/v1_1/framework_schema_alignment.json').read_text())
    if framework['baseline_catalog_sha256'] != delta['baseline_catalog_sha256']:
        raise ValueError('Unexpected framework alignment baseline')
    for table in catalog['tables']:
        for column in table['columns']:
            key = table['name'] + '.' + column['name']
            if key in framework['column_types']:
                column['type'] = framework['column_types'][key]
    instrument = next(t for t in catalog['tables'] if t['name'] == 'market_data_instrument')
    instrument['columns'].extend(delta['instrument_columns'])
    instrument['checks'][0] = 'asset_class IN(' + ','.join(repr(x) for x in delta['asset_classes']) + ')'
    instrument['checks'].extend([
        'identity_kind IN(' + ','.join(repr(x) for x in delta['identity_kinds']) + ')',
        "usage_restriction IN('research_only','product_reference')",
        "identity_kind='research_universe' implies source_tradable=false and usage_restriction='research_only'",
    ])
    return catalog


def classify_instrument(row, delta):
    if row['asset_class'] not in delta['asset_classes']:
        raise ValueError('Unsupported original asset classification')
    definition = json.loads(row['definition']) if isinstance(row['definition'], str) else row['definition']
    flag = definition.get('tradable_source_flag')
    if flag not in (None, 'True', 'False', True, False):
        raise ValueError('Unknown source tradability representation')
    tradable = None if flag is None else flag in ('True', True)
    kind = 'unspecified'
    if row['namespace'] == 'french_research_universe':
        if tradable is not False:
            raise ValueError('A French research universe cannot be tradable')
        kind = 'research_universe'
    elif row['namespace'] == 'vendor_us_symbol' and tradable is True:
        kind = 'tradable_instrument_reference'
    return {'identity_kind': kind, 'source_tradable': tradable, 'usage_restriction': 'research_only'}
