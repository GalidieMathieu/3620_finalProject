"""Inventory first, preserve bytes, and retire only verified copies."""

import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

EXCLUDED = {
    '.venv',
    'venv',
    'node_modules',
    '__pycache__',
    '.pytest_cache',
    '.cache',
    '.git',
}
SOURCES = {
    'zillow': ('Zillow Research', 'https://www.zillow.com/research/data/'),
    'fred': (
        'Federal Reserve Bank of St. Louis / underlying series publishers',
        'https://fred.stlouisfed.org/',
    ),
    'census': ('US Census Bureau', 'https://www.census.gov/'),
    'hud': (
        'US Department of Housing and Urban Development',
        'https://www.huduser.gov/',
    ),
    'utah-gis': (
        'Utah Geospatial Resource Center / identified county services',
        'https://gis.utah.gov/',
    ),
    'utah-tax': ('Utah State Tax Commission', 'https://tax.utah.gov/'),
    'redfin': ('Redfin Data Center', 'https://www.redfin.com/news/data-center/'),
    'fhfa': ('Federal Housing Finance Agency', 'https://www.fhfa.gov/'),
    'treasury': ('US Department of the Treasury', 'https://home.treasury.gov/'),
    'kenneth-french': (
        'Kenneth R. French Data Library',
        'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html',
    ),
    'budget-leases': ('Budget Leases', 'https://budgetleases.com/data'),
    'alpha-vantage': ('Alpha Vantage', 'https://www.alphavantage.co/'),
    'bls': ('US Bureau of Labor Statistics', 'https://www.bls.gov/'),
    'sba': ('US Small Business Administration', 'https://www.sba.gov/'),
    'fema': ('Federal Emergency Management Agency', 'https://www.fema.gov/'),
    'damodaran': (
        'Aswath Damodaran, NYU Stern',
        'https://pages.stern.nyu.edu/~adamodar/',
    ),
    'blackrock': ('BlackRock', 'https://www.blackrock.com/'),
    'manual-37-city-package': (
        'User-supplied/manual transcription package; NOT original publisher downloads',
        '',
    ),
    'manual-morgan-excerpt': (
        'Historical manually transcribed Morgan tax excerpt; NOT full official PDF',
        '',
    ),
    'research-package': (
        'Locally supplied research/instruction package; NOT publisher observations',
        '',
    ),
    'unknown-origin': ('Unknown; provenance not established locally', ''),
}


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=True) + '\n', encoding='utf-8'
    )


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def safe_url(value):
    if not isinstance(value, str) or not value.startswith(('http://', 'https://')):
        return ''
    u = urlsplit(value)
    query = [
        (
            k,
            (
                '[REDACTED]'
                if any(
                    t in k.lower()
                    for t in ('key', 'token', 'secret', 'password', 'signature')
                )
                else v
            ),
        )
        for k, v in parse_qsl(u.query, keep_blank_values=True)
    ]
    return urlunsplit((u.scheme, u.hostname or '', u.path, urlencode(query), ''))


def source_for(path, url=''):
    v = (path + ' ' + url).lower()
    if 'manual_incoming' in v or '37_city' in v or '37-city' in v:
        return 'manual-37-city-package'
    if 'browser_transcribed' in v or 'browser_excerpt' in v:
        return 'manual-morgan-excerpt'
    rules = [
        ('zillow', ('zillow', 'zhvi', 'zori')),
        ('fred', ('fred', 'stlouisfed')),
        ('kenneth-french', ('french', 'f-f_', 'ff_research', 'developed_ex_us')),
        (
            'alpha-vantage',
            ('alphavantage', 'alpha_', 'av01_', 'av02_', 'av03_', 'av04_'),
        ),
        ('budget-leases', ('budgetleases', 'budget_leases')),
        ('treasury', ('treasury',)),
        ('fhfa', ('fhfa', 'uad_', 'enterprise_puf')),
        ('census', ('census', 'acs_', 'pums', 'pumsh', 'bds', 'permits', 'psam')),
        ('hud', ('hud', 'fmr', 'safmr', 'income_limit')),
        (
            'utah-tax',
            (
                'tax.utah',
                'property_taxes',
                'taxarearates',
                'tax_rate',
                'tax_rates',
                'lodging',
            ),
        ),
        ('redfin', ('redfin',)),
        ('bls', ('bls', 'qcew', 'laus')),
        ('sba', ('sba', 'foia_')),
        ('fema', ('fema', 'nri_')),
        ('damodaran', ('damodaran', 'histretsp')),
        ('blackrock', ('blackrock',)),
        (
            'utah-gis',
            ('arcgis', 'gis_', 'parcels_', 'address_points', 'tax_areas', 'sgid'),
        ),
    ]
    for name, terms in rules:
        if any(t in v for t in terms):
            return name
    for name, terms in {
        'rentalsource': ('rentalsource',),
        'wolfnest': ('wolfnest',),
        'maxx-property-management': ('rental_maxx', 'maxxproperty'),
        'utah-property-solutions': ('rental_ups',),
        'vision-real-estate': ('rental_vision',),
        'vesta-property-management': ('rental_vesta',),
        'equity-real-estate': ('rental_equity',),
        'homeriver': ('homeriver',),
    }.items():
        if any(t in v for t in terms):
            return name
    if 'insurance' in v:
        return 'utah-insurance'
    return 'unknown-origin'


def is_raw(p):
    s = p.lower()
    if s.endswith(('.receipt.json', '.py', '.pyc', '.md', '.lock', '.txt')) and not any(
        t in s for t in ('excerpt', 'manual_incoming')
    ):
        return False
    if any(t in s for t in ('/synthetic', '/fixtures/', '/failed_downloads/')):
        return False
    if '/manual_incoming/' in s:
        return not s.endswith(('.md', '.py'))
    if '/01_raw_downloads/' in s or '/01_downloads/' in s or '/inputs/raw/' in s:
        return True
    return s.startswith('data/raw/') and '/acquired/' not in s


def metadata(root):
    """Only known provenance structures; never load environment/credential files."""
    result = {}

    def add(path, item):
        if not path:
            return
        path = str(path).replace('\\', '/')
        if path.startswith('01_raw_data/'):
            path = 'data/raw/' + path.split('/', 1)[1]
        m = result.setdefault(path, {})
        for key in (
            'source_url',
            'url',
            'retrieved_at',
            'retrieved_at_utc',
            'source_retrieved_at_utc',
            'status',
            'source_id',
            'limitation',
        ):
            if item.get(key) is not None:
                m[key] = (
                    safe_url(item[key]) if key in ('source_url', 'url') else item[key]
                )

    for name in (
        'source_provenance',
        'http_response_provenance',
        'documentation_provenance',
    ):
        p = root / f'data/reports/{name}.json'
        if p.exists():
            d = json.loads(p.read_text(encoding='utf-8-sig'))
            for x in d.values() if isinstance(d, dict) else d:
                if isinstance(x, dict):
                    add(x.get('raw_path') or x.get('path') or x.get('local_path'), x)
    p = root / '_data_acquisition_staging/manifest.json'
    if p.exists():
        d = json.loads(p.read_text())
        for x in d['sources']:
            path = x.get('source_path')
            if path:
                add(
                    (
                        path
                        if x.get('external_to_staging')
                        else '_data_acquisition_staging/' + path
                    ),
                    x,
                )
    for base in ('_data_acquisition_staging', 'data/reports/acquired'):
        for p in (root / base).rglob('*.jsonl'):
            if any(t in p.parts for t in EXCLUDED):
                continue
            try:
                for line in p.read_text(encoding='utf-8-sig').splitlines():
                    x = json.loads(line)
                    if not isinstance(x, dict):
                        continue
                    path = x.get('path')
                    if path:
                        prefix = (
                            '_data_acquisition_staging/northstar_expansion_pilot_2026_11/'
                            if 'northstar_expansion_pilot' in p.as_posix()
                            else '_data_acquisition_staging/northstar_full_acquisition_2026_11/'
                        )
                        add(prefix + path, x)
            except (ValueError, UnicodeError):
                continue
    # Exact SHA association propagates receipts to promoted copies during planning.
    return result


def inventory(root):
    out = root / 'docs/data'
    out.mkdir(parents=True, exist_ok=True)
    ledger_path = out / 'CONSOLIDATION_INVENTORY_BEFORE.csv'
    if ledger_path.exists():
        with ledger_path.open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))
    meta = metadata(root)
    paths = []
    skipped = []
    for base in (
        'data',
        '_data_acquisition_staging',
        'market_import_drop',
        'audit_outputs',
        '.f0',
    ):
        for directory, dirs, files in os.walk(root / base):
            for d in list(dirs):
                if d in EXCLUDED:
                    skipped.append(
                        {
                            'path': (Path(directory) / d).relative_to(root).as_posix(),
                            'classification': 'ENVIRONMENT_OR_GENERATED_CACHE',
                            'disposition': 'LEAVE_UNTIL_DEPENDENCIES_VERIFIED; not source data',
                        }
                    )
                    dirs.remove(d)
            for name in files:
                p = Path(directory) / name
                if name == '.env' or name.endswith(('.key', '.pem')) or '.env.' in name:
                    skipped.append(
                        {
                            'path': p.relative_to(root).as_posix(),
                            'classification': 'SENSITIVE_EXCLUDED',
                            'disposition': 'LEAVE_PRIVATE_IN_PLACE; contents not read',
                        }
                    )
                else:
                    paths.append(p)
    paths += list(root.glob('*.zip'))
    rows = []
    for p in sorted(paths):
        rel = p.relative_to(root).as_posix()
        st = p.stat()
        m = meta.get(rel, {})
        rows.append(
            {
                'original_path': rel,
                'bytes': st.st_size,
                'mtime_ns': st.st_mtime_ns,
                'sha256': sha(p),
                'original_filename': p.name,
                'format': ''.join(p.suffixes),
                'classification': (
                    'RAW_CANDIDATE'
                    if is_raw(rel)
                    else (
                        'PREPARED'
                        if '/prepared/' in rel or '/06_prepared_candidates/' in rel
                        else (
                            'SCRIPT'
                            if p.suffix == '.py'
                            else 'EVIDENCE_OR_HISTORICAL_ARTIFACT'
                        )
                    )
                ),
                'source_name': source_for(rel, m.get('source_url', m.get('url', ''))),
                'source_url': m.get('source_url', m.get('url', '')),
                'acquired_at': m.get(
                    'retrieved_at_utc',
                    m.get('retrieved_at', m.get('source_retrieved_at_utc', '')),
                ),
                'source_status': m.get('status', 'UNKNOWN_NOT_REVALIDATED'),
                'dataset_name': m.get('source_id', p.stem),
                'target_table': '',
                'final_destination': '',
                'disposition': '',
            }
        )
    # A receipt attached to one copy is evidence for identical bytes, not a new download date for every alias.
    by_hash = {}
    for r in rows:
        if r['source_url']:
            by_hash.setdefault(r['sha256'], r)
    for r in rows:
        evidence = by_hash.get(r['sha256'])
        if evidence and not r['source_url']:
            r['source_url'] = evidence['source_url']
            r['source_name'] = source_for(r['original_path'], r['source_url'])
    write_csv(ledger_path, rows)
    write_csv(out / 'NON_DATA_EXCLUSIONS.csv', skipped)
    return rows


def plan(root, rows):
    canonical = {}
    # Prefer original permanent files over staged aliases; manual origin never renamed as publisher.
    for r in sorted(
        rows,
        key=lambda x: (
            not x['original_path'].startswith('data/raw/'),
            x['original_path'],
        ),
    ):
        if r['classification'] == 'RAW_CANDIDATE':
            canonical.setdefault(r['sha256'], r)
    for r in rows:
        rel = r['original_path']
        if r['sha256'] in canonical and (
            r['classification'] == 'RAW_CANDIDATE'
            or rel.startswith(('data/raw/', '_data_acquisition_staging/'))
        ):
            c = canonical[r['sha256']]
            dest = f"data/raw/{c['source_name']}/{r['sha256'][:16]}/{c['original_filename']}"
            disposition = (
                'CANONICAL_RAW_EXACT_BYTES'
                if r is c
                else 'EXACT_DUPLICATE_RECONCILED_TO_RAW'
            )
        elif rel.startswith('data/raw/'):
            dest = 'data/archive/legacy_raw_evidence/' + rel[len('data/raw/') :]
            disposition = 'HISTORICAL_EVIDENCE_NOT_A_RAW_DATASET'
        elif rel.startswith('_data_acquisition_staging/'):
            dest = 'data/archive/workspaces/' + rel[len('_data_acquisition_staging/') :]
            disposition = 'ARCHIVE_WORKSPACE_FILE'
        elif rel.startswith('.f0/'):
            dest = 'data/archive/foundation_checks/' + rel[len('.f0/') :]
            disposition = 'ARCHIVE_FOUNDATION_EVIDENCE'
        elif '/' not in rel and rel.endswith('.zip'):
            dest = 'data/archive/research_packages/' + rel
            disposition = 'ARCHIVE_REQUEST_PACKAGE_NOT_OBSERVATIONS'
        else:
            dest = rel
            disposition = 'PRESERVE_HISTORICAL_RELEASE_OR_COMPATIBILITY_BUNDLE'
        # The live B2 compatibility drop is intentionally byte-for-byte frozen.
        if rel.startswith('market_import_drop/'):
            dest, disposition = rel, 'FROZEN_B2_COMPATIBILITY_BUNDLE'
        r.update(final_destination=dest, disposition=disposition)
    write_csv(root / 'docs/data/DATA_RELOCATION_MANIFEST.csv', rows)
    dump(
        root / 'data/relocation_index.json',
        {
            'version': 1,
            'paths': {r['original_path']: r['final_destination'] for r in rows},
            'sha256_to_raw': {
                h: next(
                    r['final_destination']
                    for r in rows
                    if r['sha256'] == h
                    and r['final_destination'].startswith('data/raw/')
                )
                for h in canonical
            },
        },
    )
    return rows


def copy_verify(root, rows):
    checked = set()
    for r in rows:
        dest = root / r['final_destination']
        if dest in checked:
            continue
        original = root / r['original_path']
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, dest)
        if sha(dest) != r['sha256'] or dest.stat().st_size != int(r['bytes']):
            raise ValueError(f'Preservation failed: {dest}')
        checked.add(dest)
    dump(
        root / 'docs/data/COPY_VERIFICATION.json',
        {
            'status': 'PASS',
            'original_files_accounted': len(rows),
            'distinct_destinations_verified': len(checked),
            'deletions_executed': False,
        },
    )


def source_docs(root, rows):
    groups = {}
    for r in rows:
        if r['final_destination'].startswith('data/raw/'):
            groups.setdefault(r['final_destination'].split('/')[2], {}).setdefault(
                r['sha256'], []
            ).append(r)
    for name, entries in groups.items():
        folder = root / 'data/raw' / name
        if (folder / 'source_manifest.json').is_file() and (
            folder / 'README.md'
        ).is_file():
            continue  # Preserve reviewed source-specific provenance enrichment.
        publisher, home = SOURCES.get(
            name,
            (
                name.replace('-', ' ').title() + ' (origin label from local receipts)',
                '',
            ),
        )
        objects = []
        for h, aliases in sorted(entries.items()):
            r = aliases[0]
            objects.append(
                {
                    'sha256': h,
                    'path': r['final_destination'],
                    'bytes': int(r['bytes']),
                    'original_filename': Path(r['final_destination']).name,
                    'format': r['format'],
                    'dataset_labels': sorted({a['dataset_name'] for a in aliases}),
                    'source_urls': sorted(
                        {a['source_url'] for a in aliases if a['source_url']}
                    ),
                    'acquisition_dates_from_receipts': sorted(
                        {a['acquired_at'] for a in aliases if a['acquired_at']}
                    ),
                    'original_locations': [
                        {
                            'path': a['original_path'],
                            'mtime_ns': int(a['mtime_ns']),
                            'status': a['source_status'],
                        }
                        for a in aliases
                    ],
                    'usage_status': 'PRIVATE_LOCAL_RETENTION; publisher/source-specific terms apply; public redistribution not approved',
                    'processing_status': 'ORIGINAL_BYTES_PRESERVED; presence does not establish valid response or import eligibility',
                }
            )
        dump(
            folder / 'source_manifest.json',
            {
                'source': name,
                'publisher_or_origin': publisher,
                'website': home or None,
                'urls_live_verified': False,
                'immutable_bytes': True,
                'files': objects,
            },
        )
        listing = '\n'.join(
            f"| `{Path(x['path']).relative_to(folder.relative_to(root)).as_posix()}` | {x['bytes']} | {', '.join(x['dataset_labels'])[:180]} |"
            for x in objects
        )
        urls = sorted({u for x in objects for u in x['source_urls']})
        (folder / 'README.md').write_text(
            f'''# {publisher}

Publisher / actual origin: **{publisher}**. Website: {home or 'UNKNOWN'}.
All listed URLs are LOCALLY_DOCUMENTED_NOT_LIVE_VERIFIED. No acquisition occurred during consolidation.

## Purpose, coverage and definitions

Retained Northstar source inputs and publisher-response evidence. Dataset labels and original filenames are listed below. Geographic scope and historical periods are dataset-specific, not inferred from download date; where no dictionary/receipt establishes them they are **UNKNOWN**. Exact field names and measurement definitions remain in native files and preserved dictionaries/descriptors under `data/reports/` and `data/archive/`; see `docs/data/POSTGRES_TABLE_MAPPING.md` for used measures. No native value, geometry, null or source code was normalized in raw storage.

Acquisition dates, original URLs and original filesystem timestamps for each content object are in `source_manifest.json`; absent dates are **UNKNOWN**. Formats are preserved verbatim (including archives and error/empty responses). The immutable identity is SHA256; filenames alone do not identify duplicates. Different acquired versions with different hashes remain distinct.

## Files

| Original filename in content directory | Bytes | Local dataset labels |
|---|---:|---|
{listing}

## Quality, access and redistribution

Retention is not import approval. Failed/incomplete/restricted responses may be retained as evidence and must not become observations. Preserve missing cells and sentinels; asking rent, policy rent, survey rent and index values are distinct. Manual origins remain manual. Damodaran discrepancies remain quarantined; native GIS identifier/vintage/eligibility limits remain. Financial/listing material is restricted private research unless specifically cleared. Publisher terms/attribution in local receipts take precedence; unknown license is **UNKNOWN**, never permission. Budget Leases locally documents CC BY 4.0 attribution. No public release is approved here.

## Relationships and processing

Potential existing targets: `public.market_data_datasource`, `market_data_dataartifact`, `market_data_releaseartifact`, `market_data_marketdataset`, `market_data_marketseries`, `market_data_marketobservation`; spatial/reference/relation targets only where listed in the canonical mapping. Unsupported native fact grains stay research artifacts. No fake user/application records are generated.

Maintained offline processing: `data_pipeline/consolidate.py` and `northstar_data/consolidation/`; reused legacy preparation: `northstar_data/export_bridge/`, `northstar_data/preparation/`. Historical acquisition scripts and transformation evidence are archived with their workspaces. SQL lineage pins exact source/prepared SHA256 and physical rows. Source-specific use decisions are in `docs/data/DATASET_DISPOSITIONS.csv`.

SHA256 and alias/timestamp manifest: **source_manifest.json**. Complete original-to-final mapping: `docs/data/DATA_RELOCATION_MANIFEST.csv`. Raw bytes must never be edited in place; record a new source version instead.

## Locally recorded URLs

'''
            + (
                '\n'.join('- ' + u for u in urls)
                if urls
                else 'UNKNOWN: no original URL established locally.'
            )
            + '\n',
            encoding='utf-8',
        )
    return len(groups), sum(len(x) for x in groups.values())


def retire(root, rows):
    """Only individual files with verified destination; never recursively remove a tree."""
    root = root.resolve()
    count = 0
    for r in rows:
        if r['original_path'] == r['final_destination']:
            continue
        old, new = root / r['original_path'], root / r['final_destination']
        if not old.resolve().is_relative_to(root) or not new.resolve().is_relative_to(
            root
        ):
            raise ValueError('Relocation escaped workspace')
        if not old.exists():
            continue
        if sha(new) != r['sha256'] or sha(old) != r['sha256']:
            raise ValueError('Refusing to retire unverified or changed bytes')
        old.unlink()
        count += 1
    redundant = 0
    initial = root / 'docs/data/INITIAL_COPY_DESTINATIONS.csv'
    if initial.exists():
        targets = {r['final_destination'] for r in rows}
        final = {r['original_path']: r for r in rows}
        checked = set()
        for r in csv.DictReader(initial.open(encoding='utf-8')):
            former = r['final_destination']
            if (
                former in checked
                or former in targets
                or not former.startswith('data/archive/')
            ):
                continue
            checked.add(former)
            duplicate = root / former
            canonical = root / final[r['original_path']]['final_destination']
            if duplicate.exists():
                if (
                    not duplicate.resolve().is_relative_to(root / 'data/archive')
                    or sha(duplicate) != r['sha256']
                    or sha(canonical) != r['sha256']
                ):
                    raise ValueError(
                        'Refusing to remove an unverified redundant archive copy'
                    )
                duplicate.unlink()
                redundant += 1
    # rmdir only empties; environment/cache trees are deliberately left intact.
    for base in (
        'data/raw/acquired',
        'data/raw/http_responses',
        'data/raw/source_documentation',
        '_data_acquisition_staging',
        '.f0',
    ):
        p = root / base
        if p.exists():
            for d, dirs, files in os.walk(p, topdown=False):
                try:
                    Path(d).rmdir()
                except OSError:
                    pass
    dump(
        root / 'docs/data/RETIREMENT_RESULT.json',
        {
            'status': 'PASS',
            'verified_old_file_locations_retired': count,
            'redundant_verified_archive_copies_removed': redundant,
            'unique_originals_deleted': 0,
            'environment_and_cache_directories': 'retained pending explicit reproducibility review',
        },
    )
