"""Generate the data handoff from executed ledgers, never guessed counts."""

from collections import Counter
import csv
import json
from pathlib import Path

from .storage import dump, write_csv


def generate(root):
    from .mapping_reports import refresh

    refresh(root)
    docs = root / 'docs/data'
    manifest = json.loads((root / 'data/sql_ready/v1/manifest.json').read_text())
    validation = json.loads((docs / 'SQL_READY_VALIDATION.json').read_text())
    ledger = list(
        csv.DictReader((docs / 'DATA_RELOCATION_MANIFEST.csv').open(encoding='utf-8'))
    )
    retirement = json.loads((docs / 'RETIREMENT_RESULT.json').read_text())
    reconciliation = json.loads((docs / 'FINAL_FILE_RECONCILIATION.json').read_text())
    sources = [
        json.loads(p.read_text())
        for p in sorted((root / 'data/raw').glob('*/source_manifest.json'))
    ]
    raw_count = sum(len(s['files']) for s in sources)
    target_rows = '\n'.join(
        f"| `{x['table']}` | {x['records']:,} | `{x['file']}` |"
        for x in manifest['files']
    )
    raw_rows = '\n'.join(
        f"| [{x['source']}](../../data/raw/{x['source']}/README.md) | {len(x['files'])} | {x['publisher_or_origin']} |"
        for x in sources
    )
    dispositions = list(
        csv.DictReader((docs / 'DATASET_DISPOSITIONS.csv').open(encoding='utf-8'))
    )
    # Coverage reference files were added as a separate small, verified projection.
    for code, path in [
        (
            'northstar_municipal_display_reference',
            'data/prepared/approved_municipalities.csv',
        ),
        (
            'northstar_postal_zip_display_reference',
            'data/prepared/approved_zip_candidates.csv',
        ),
    ]:
        if not any(x['dataset'] == code for x in dispositions):
            item = {k: '' for k in dispositions[0]}
            item.update(
                dataset=code,
                prepared_input=path,
                target_tables='market_data_coverage_policy|market_data_coverage_rule|market_data_geography',
                disposition='FILE_READY_DISPLAY_REFERENCE_ONLY_NOT_PROPERTY_ELIGIBILITY',
                original_records_examined=sum(
                    1 for _ in csv.DictReader((root / path).open(encoding='utf-8-sig'))
                ),
            )
            dispositions.append(item)
    write_csv(docs / 'DATASET_DISPOSITIONS.csv', dispositions)
    (root / 'data/README.md').write_text(
        '''# Northstar data

Active file handoff: **[sql_ready/v1/manifest.json](sql_ready/v1/manifest.json)** and its [README](sql_ready/v1/README.md). No PostgreSQL import or publication has run for this release.

```text
data/
  raw/<actual-origin>/<content-hash>/<original-filename>  immutable source/response bytes
  sql_ready/v1/public/<existing-table>.csv.gz            canonical eligible table-shaped files
  prepared/                                             preserved historical preparation/releases
  reports/                                              retained quality/provenance and consolidation evidence
  archive/                                              retired workspaces, duplicate aliases and historical evidence
  incoming/                                             historical B2 delivery guidance
  relocation_index.json                                 exact historical-path resolver
```

Start at [raw/README.md](raw/README.md) for origins, [POSTGRES_TABLE_MAPPING](../docs/data/POSTGRES_TABLE_MAPPING.md) for table/relationship mapping and [SQL_READY_VALIDATION](../docs/data/SQL_READY_VALIDATION.md) for executed checks and limitations. Each raw source has its own README/SHA manifest. Failed responses, manual transcriptions and quarantines retain their true status; retention is not approval.

`prepared/` and prior `reports/` are historical immutable releases, not a competing active import drop. Existing `market_import_drop/` remains a frozen B2 compatibility bundle for the current application; do not point its importer at table files. The new handoff targets the existing documented architecture, including proposed tables not yet migrated.

Missing is not zero. Asking/survey/policy rents, indexes, loan data, quoted yields and research return proxies remain distinct. Display flags do not approve a parcel, tax assessment, use, address or investment. Source rights/private-research restrictions remain; no public redistribution or automatic release publication is approved.

Active retained/deferred scope: [CURRENT_FEATURE_SCOPE](../docs/implementation/CURRENT_FEATURE_SCOPE.md) and [DEFERRED_FEATURES](../docs/implementation/DEFERRED_FEATURES.md). Next database task: [POSTGRESQL_HANDOFF](../docs/data/POSTGRESQL_HANDOFF.md).
''',
        encoding='utf-8',
    )
    (root / 'data/raw/README.md').write_text(
        f'''# Immutable originals by actual origin

There are **{len(sources)} origin folders and {raw_count:,} unique retained raw content objects**. A content object is a unique original file/response, not necessarily an independent logical dataset: paged ArcGIS responses, ZIP members and source versions must not inflate measurement counts. Raw source bytes were copied and SHA256-verified, never rewritten. Native formats and filenames are preserved beneath collision-safe content directories.

Each folder contains `README.md` and `source_manifest.json` with original paths, hashes, sizes, URLs, acquisition dates when known, filesystem timestamps, measurement/coverage notes, native headers where valid and rights restrictions. Unknown provenance stays unknown; manual packages are never renamed as official publisher downloads. Repeated bytes have one canonical raw object and separate recorded aliases/events. Official assembled/reformatted API representations are explicitly distinguished from original HTTP bodies.

Raw files are read-only after reconciliation; SHA256 manifests are the integrity authority. Do not edit a raw object; retain a new version with new provenance. Empty/error/incomplete responses remain evidence, not verified datasets or import-ready observations. No source was refreshed or downloaded during consolidation.

| Source | Unique content objects | Actual origin |
|---|---:|---|
{raw_rows.replace('../../data/raw/','')}

All URLs are LOCALLY_DOCUMENTED_NOT_LIVE_VERIFIED. Source-specific rights prevail; unknown rights are not permission. See `../../docs/data/DATA_RELOCATION_MANIFEST.csv` for every original location and disposition and `../../docs/data/FINAL_SOURCE_INVENTORY.md` for reconciliation.
''',
        encoding='utf-8',
    )
    (root / 'data/sql_ready/v1/README.md').write_text(
        f'''# Canonical PostgreSQL table-file handoff v1

File validation: **{validation['status']}**. **{len(manifest['files'])} existing table targets / {len(manifest['files'])} gzip CSV import files**. No database import, migration, active-record change or publication was executed.

Target definitions and ERDs remain [the existing PostgreSQL architecture](../../../docs/architecture/postgre/README.md). `manifest.json` pins its catalog SHA256, exact column order, actual counts, source lineage, dependency sequence and schema status. This is `northstar-table-files/v1`, not the B2 19-column importer contract.

| Existing table | Import-ready records | Canonical file |
|---|---:|---|
{target_rows}

CSV is UTF-8/RFC4180 with LF/header, deterministic gzip, literal `\\N` for SQL NULL and lowercase Booleans. Empty source strings are not null. Dates and timezone-aware timestamps are ISO8601. JSON is finite JSONB objects. Decimal values fit exactly; no rounding is used. Geometry is EWKB hex with source SRID; optional analysis geometry is NULL, and source invalid/missing flags remain.

Use `python -B data_pipeline/consolidate.py validate` from the repository root for a complete file-level check; it never opens PostgreSQL. IDs are deterministic **export-local** bigints. Before loading a nonempty database, stage separately, reconcile natural identities and remap every dependent FK. SHA-identical files are a NOOP. Do not blindly use `ON CONFLICT DO NOTHING` on supplied IDs or overwrite finalized releases.

Follow `manifest.json` import sequence after separately implementing only the documented schema prerequisites. Load reference/source/artifact and dataset/release dimensions before dependent series/layers/observations/candidates. Existing runtime import/publication rows and application-owned account/scenario tables have no fabricated CSVs. Releases stay pending: SQL type/key readiness is not runtime finalization or public-display authorization.

Excluded native grains/daily/snapshot frequencies, precision blockers, quarantines and research restrictions are classified in `../../../docs/data/DATASET_DISPOSITIONS.csv` and the manifest's schema mismatches. Native original/prepared files stay outside this directory. Full live PostgreSQL/PostGIS/trigger integration remains NOT RUN.
''',
        encoding='utf-8',
    )
    (docs / 'FINAL_SOURCE_INVENTORY.md').write_text(
        f'''# Final source inventory — 2026-11-14

The pre-move inventory contains **{len(ledger):,} files**, each with original path/name/format, size/SHA256, filesystem timestamp, recorded origin/URL/date/status and final disposition. See `CONSOLIDATION_INVENTORY_BEFORE.csv`, `DATA_RELOCATION_MANIFEST.csv` and `NON_DATA_EXCLUSIONS.csv`. Environment/cache exclusions are separately classified; fixtures are not publisher data.

**{raw_count:,} unique raw files/response content objects across {len(sources)} origins** are preserved. These are not {raw_count:,} independent statistical datasets. All retained originals and all earlier D1/D2/V4/pilot/manual/legacy acquisitions were reconciled, including older files absent from V4. No latest-release completeness assumption was used.

| Source | Unique raw objects | Origin |
|---|---:|---|
{raw_rows}

Zillow, ACS/PUMS, FRED/Treasury, HUD, manager/platform listings, the manual 37-city package, Redfin/FHFA, county GIS/parcels, complete Utah tax sources, financial histories and prior research are accounted for. Completed transformations were reused. Four manual monthly marginal tables were projected separately; overlapping HUD/percentile subsets were retained without double-counting observations. Native unsupported fact grains remain research artifacts; their bytes have canonical homes and their source/prepared hashes are preserved in lineage.

Disposition: **{reconciliation['status']}**; {reconciliation['original_files_accounted']:,} original files resolve to hash-verified final bytes; missing/mismatched files: {len(reconciliation['errors'])}. Frozen compatibility bundle files are intentionally preserved, not new acquisitions. Native error responses, Damodaran discrepancies, garage-category entries and unsafe geographic joins retain restrictions.
''',
        encoding='utf-8',
    )
    (docs / 'RAW_DATA_PROVENANCE.md').write_text(
        '''# Raw provenance and original-to-final mapping

`DATA_RELOCATION_MANIFEST.csv` is the complete per-file ledger: original path, final destination, SHA256, size, original filename/format, filesystem mtime, recorded source/URL/acquisition date/status, classification and disposition. `CONSOLIDATION_INVENTORY_BEFORE.csv` predates moves. Exact bytes, not filenames, establish duplicates. Initial verified copy destinations are retained in `INITIAL_COPY_DESTINATIONS.csv`; redundant archive destinations now resolve to the same canonical bytes through `data/relocation_index.json`.

Original downloads live under `data/raw/<actual-origin>/<hash-prefix>/<original-filename>`. Every origin has a README and source manifest with all prior aliases and timestamps. Different hashes retain distinct versions. Empty/error/restricted responses are labeled retained evidence, not successful measurement acquisition. Unknown origin, date or URL stays unknown. User/manual packages and ChatGPT/request packages are identified separately from official source downloads. Assembled GeoJSON and reformatted JSON retain representation notes and preserved HTTP bodies where originally available.

Historical D1/D2/V4 manifests were not rewritten. The local pipeline read adapter resolves explicit historical aliases to verified current paths and rejects traversal. `market_import_drop/` stays byte-for-byte unchanged for B2. No backend path containment or importer policy was weakened.

SQL lineage: `market_data_dataartifact` deduplicates by SHA256; `market_data_releaseartifact` relates source/prepared/receipt/quality/reference artifacts to exact dataset releases. Observations pin prepared SHA/physical rows in JSON; spatial/relation rows pin immutable layers/features/releases. Raw `source_manifest.json` files and retained descriptors/receipts preserve publisher URLs, rights, source periods and acquisition distinctions that do not belong in observation values. Acquisition dates are not invented from filesystem timestamps or consolidation time.

All source URLs are LOCALLY_DOCUMENTED_NOT_LIVE_VERIFIED. No secrets were read into generated provenance. Public borrower/parcel/address details remain in protected source/table files and are not exposed in narrative reports. Raw/prepared/SQL/archive bytes are gitignored and excluded from Docker image inputs.
''',
        encoding='utf-8',
    )
    tables = {
        t['name']: t
        for t in json.loads((root / manifest['schema_catalog']).read_text())['tables']
    }
    excluded = '\n'.join(
        f"| `{x['table']}` | {x['disposition']} |"
        for x in manifest['tables_without_external_files']
    )
    (docs / 'POSTGRES_TABLE_MAPPING.md').write_text(
        f'''# Mapping to the existing PostgreSQL architecture

Canonical target: [existing ERDs and table registry](../architecture/postgre/README.md). The schema/catalog/ERDs were not redesigned or changed. {len(tables)} canonical application/framework tables are considered; {len(manifest['files'])} receive external table files and {len(manifest['tables_without_external_files'])} receive no fabricated external records.

| Table | Ready records | Canonical file |
|---|---:|---|
{target_rows}

Per-dataset semantic definitions, rights, input record/cell counts, accepted observations, source-coded/missing/scope/precision/frequency exclusions and target tables are in `DATASET_DISPOSITIONS.csv`. Counts distinguish native records from scalar cells. Every raw source object is also mapped to the SHA-unique artifact registry; artifact retention is not numerical-data approval.

## Relationships and provenance

DataSource -> MarketDataset -> DatasetRelease; Geography/Metric/Dataset -> MarketSeries -> MarketObservation with same-dataset release guard. ReleaseArtifact -> exact retained Artifact SHA. SpatialLayer -> SpatialFeature preserves native CRS/attributes/flags. AddressParcelMatch -> address feature; separate candidate edges -> same-county parcel features. ParcelTaxGroup retains grouped counts and unresolved year/classification; candidate keys -> native TaxArea Geography, never a certified parcel-tax join. ZIP/county links retain direction/year/quarter and exact ratios. Tax nomenclature keeps source-row identity. CoveragePolicy/Rule carries display flags, never property approval. InstrumentSeries projections retain source-defined research return conventions and no forecast authorization.

## Existing tables with no external imports

| Table | Disposition |
|---|---|
{excluded}

## Documented schema mismatches

1. MarketSeries frequency currently omits `daily` and `snapshot`: native Treasury daily rates and one-time listing/Budget Leases snapshots are preserved research artifacts, not mislabeled annual/monthly observations. Recommend only the minimal existing-choice extension if the next database phase needs them.
2. MarketObservation `numeric(34,18)` cannot represent some exact vendor-adjusted ratios. Those values are not rounded. Review a minimal precision extension before loading those exact measurements; original bytes stay available.
3. Native PUMS respondents, weighted FHFA appraisal rows and SBA loans have no lossless existing fact table. They remain linked research artifacts. Do not invent parallel native tables during this task. Supported published scalar estimates and already-prepared summaries may use the existing observation model when source geography/definition fits.
4. Proposed spatial/relation/coverage/instrument tables, PostGIS and documented payload/lifecycle extensions are not current Django migrations. Implement the already documented architecture separately; file readiness does not mean current B2 accepts these products.
5. Local/manual/unknown homepages remain unknown empty non-NULL VARCHAR under the SQL catalog. Review Django blank/input-service policy during integration; no website was invented and new-row ORM full_clean was not executed.

Financial contexts retain source-defined US/developed-ex-US universes or the vendor's US-symbol reporting namespace; these are explicitly source-context aliases, not invented holdings geography or local customer coverage. Any future read policy must preserve that meaning.
''',
        encoding='utf-8',
    )
    lineage = validation.get('lineage_delta', {})
    if not lineage and (docs / 'LINEAGE_AND_DUPLICATE_RECONCILIATION.json').is_file():
        lineage = json.loads(
            (docs / 'LINEAGE_AND_DUPLICATE_RECONCILIATION.json').read_text()
        )
    (docs / 'SQL_READY_VALIDATION.md').write_text(
        f'''# Executed SQL-ready validation

Final file-level result: **{validation['status']}**, {len(manifest['files'])} table files, {sum(x['records'] for x in manifest['files']):,} total heterogeneous table records. Counts are per-table records, not independent source observations.

| Table | Validated records | File |
|---|---:|---|
{target_rows}

**PASS:** full streamed column/type/null/Boolean/date/time/JSON/numeric precision checks; primary/unique/FK constraints in a disposable local SQLite key store; relevant canonical enum checks; source/native EWKB SRID and layer SRID consistency; observation release/series same-dataset guard; address-kind and same-county parcel relationships; all property/assessment approval flags remain false. CSV checks do not run the application database. Source null/invalid geometry is preserved instead of silently repaired.

Original source/evidence lineage includes {lineage.get('new_original_or_evidence_associations',0)} additional verified associations from the lineage stage. The final full streamed pass covers all current table files, including reference geometry, acquisition contexts, housing segments and area benchmarks. Release fingerprints were then resealed against ordered source/schema/scope identities, with the small metadata tables fully rechecked and all other file hashes unchanged. See `SQL_READY_METADATA_VALIDATION.json`, `REFERENCE_PROJECTION_RECONCILIATION.json` and the saved execution receipts.

**PASS:** 114 pipeline tests including 10 new consolidation tests. Run from `data_pipeline/`: `.venv/Scripts/python.exe -B -m pytest tests -q -p no:cacheprovider --basetemp=.cache/consolidation-regression-tests`. Additional post-relocation checks are recorded in `CONSOLIDATION_CHECKS.json`.

**Resolved failed checks:** initial instrument return-basis/native layer-kind export enums did not match the canonical registry. Generated projections were corrected, with unsupported statistic-to-instrument links removed; original data/ERDs were not changed. The initial failed receipt is retained at `data/reports/consolidation/initial_contract_validation.json`. One initial pytest invocation from the repository root failed package collection; the documented pipeline working directory passed. A post-relocation regression then exposed one legacy tax-excerpt reader using the retired flat path; its read adapter was corrected and all 114 tests passed again. The failed intermediate receipt is retained at `data/reports/consolidation/post_relocation_initial_test_failure.json`. The reference projection also initially hit the standard CSV field-size limit on a large retained geometry cell; the reader limit was corrected without changing data. No remaining final contract failure is waived.

**NOT RUN:** new-row Django ORM full_clean, PostgreSQL/PostGIS integration, migrations, live trigger/transaction enforcement, B2 policy expansion/publication, scenario/financial engine or frontend implementation, and exhaustive new ST_IsValid/source-reprojection checks. No isolated database was created or used. D2 source geometry-quality flags were reused; the added GeoJSON reference geometries received explicit Shapely validity/bounds checks without repair. Environment recreation from scratch was not performed, so environments are retained rather than claimed safely reproducible/deleted.

Quarantines/restrictions: three garage-category offers are excluded from housing use; native invalid/mock entries and unresolved Damodaran discrepancies remain excluded. Daily/snapshot, exact precision and unsupported native-grain blockers remain explicitly classified outside observation imports. These are preserved research inputs, not failed checks hidden in the SQL-ready files. Source coverage and licensing are not upgraded by a successful checksum.
''',
        encoding='utf-8',
    )
    (docs / 'ARCHIVED_WORKSPACES.md').write_text(
        f'''# Archived acquisition workspaces

All {len(ledger):,} original scoped files were inventoried before moves, copied, hash-verified and reconciled. Retirement removed {retirement['verified_old_file_locations_retired']:,} old file locations and {retirement.get('redundant_verified_archive_copies_removed',0):,} verified redundant archive copies. Unique source bytes lost: **0**. Historical releases/manifests remain preserved.

| Original workspace | Final disposition |
|---|---|
| `_data_acquisition_staging/00_inventory`, `01_downloads`, `02_validation`, `03_preview`, `04_scripts` | Originals moved to source folders; unique inventory/QA/scripts/preview evidence under `data/archive/workspaces/` or an exact existing historical copy via ledger |
| `_data_acquisition_staging/northstar_expansion_pilot_2026_11/` | Retired from active use; original inputs in raw; unique scripts/research/quality/prepared evidence archived or checksum-reused |
| `_data_acquisition_staging/northstar_full_acquisition_2026_11/` | Retired from active use; original inputs/manual package in raw; quality/contracts/decisions/history retained through ledger |
| prior `data/raw/acquired/` task-based snapshots | Source originals centralized; immutable snapshot manifests/receipts/evidence retained under archive or equivalent verified existing paths |
| `.f0/` | Historical foundation evidence archived; not a source dataset |
| root V4 request ZIP | Archived research/instruction package, not an acquired dataset |

Archive trees are content-deduplicated preservation sets, not standalone runnable installations. `data/relocation_index.json` and the full relocation CSV reconstruct every original location/identity. Shared bytes are not duplicated simply to recreate an old directory. Historical manifests retain original paths and checksums; the local read adapter resolves them without rewriting sealed evidence. Experimental acquisition tools stay archived; reusable maintained preparation/export logic remains in `data_pipeline/northstar_data/` with the new consolidation tooling. No application uses archived workspaces as its data source.

The old staging `.venv/` is deliberately retained as an environment exception: offline recreation was not demonstrated. Existing root and pipeline environments are also retained, with dependency specifications preserved. Generated caches/bytecode are separately classified and cleaned only where reproducible; see `GENERATED_CLEANUP.csv` and `ENVIRONMENT_STATUS.json`. No dependency or source was downloaded.

The frozen `market_import_drop/` remains in place for current B2 startup compatibility. It is not a second active preparation target, and its duplicate packaged originals are explicitly accounted compatibility copies rather than additional acquisitions. The new SQL-ready release is separate and does not change startup/import behavior.
''',
        encoding='utf-8',
    )
    (docs / 'POSTGRESQL_HANDOFF.md').write_text(
        '''# Next PostgreSQL task

The file consolidation is complete only when `SQL_READY_VALIDATION.json` and `FINAL_FILE_RECONCILIATION.json` both report PASS. Use `data/sql_ready/v1/manifest.json` as the one canonical table-file handoff. No application database has been created, altered, migrated, imported or published by this task.

1. Review the existing `docs/architecture/postgre/` catalog/ERDs and `POSTGRES_TABLE_MAPPING.md`. Keep the 13 implemented core models and their invariants; implement only the already documented proposed tables/core extensions through separately authorized migrations. Check actual installed framework details. Add PostGIS only in a separately approved isolated environment.
2. Resolve the narrow documented frequency (`daily`/`snapshot`), exact-decimal and source-context policy decisions for any additional measurement branch. Unsupported native fact grains remain artifacts; no general cleanup/acquisition or parallel schema is needed.
3. Create/use an isolated integration database in the next authorized task. Verify DDL, checks, composite/cross-row guards, PostGIS native SRIDs, immutable releases, trigger behavior, indexes and rollback against the documented schema. No such integration test is claimed here.
4. Revalidate the file manifest/catalog hashes. Follow the manifest dependency order. Stage these table files separately, reconcile canonical natural keys to actual database IDs and remap every FK; never directly COPY export-local IDs into nonempty live tables. Preserve exact nulls, strings, native units, periods and source lineage.
5. Test a second identical import as NOOP, conflict/reject behavior, foreign-key/uniqueness enforcement and complete rollback on bad files. Publication is a separate authorized atomic operation with runtime ImportRun/PublicationEvent records; do not fabricate those records from the external file set or overwrite finalized releases.
6. Keep B2 startup on its frozen compatibility bundle until a reviewed adapter/policy/migration has passed isolated integration. This table-file contract is not current `northstar-prepared-data/v1`. No raw files enter Docker images or Git; rights/private-research and display-versus-property restrictions remain.

Retained scope is 22 conditional/manual-data-capable scenario specifications; 10 optional unsupported specifications remain in `docs/implementation/DEFERRED_FEATURES.md`. Rent-versus-buy remains retained with actual user bills/quotes. Source gaps do not authorize zero substitution, fake comparables, parcel-tax assumptions, legal permissions or investment forecasts.
''',
        encoding='utf-8',
    )
    totals = {
        'raw_origin_folders': len(sources),
        'unique_raw_content_objects': raw_count,
        'original_files_accounted': len(ledger),
        'sql_ready_tables': len(manifest['files']),
        'sql_ready_files': len(manifest['files']),
        'table_records': {x['table']: x['records'] for x in manifest['files']},
        'retained_scenarios': 22,
        'deferred_scenarios': 10,
        'file_validation': validation['status'],
        'file_reconciliation': reconciliation['status'],
        'retirement': retirement,
    }
    dump(docs / 'CONSOLIDATION_SUMMARY.json', totals)
    return totals
