# Northstar source collection and preparation pipeline

## Current canonical file workflow — 2026-11-14

The owner authorized data consolidation, without new acquisition or database imports.
Original bytes now live under `../data/raw/<actual-origin>/`; the canonical table
handoff is `../data/sql_ready/v1/manifest.json`. Historical preparation and evidence
remain preserved and original aliases resolve through `northstar_data/layout.py`.
The old collector/D2 generator must not recreate task-based raw paths.

```powershell
# From the repository root; no database or network operation
data_pipeline/.venv/Scripts/python.exe -B data_pipeline/consolidate.py validate
# Reuses the sealed valid release rather than repeating preparation
data_pipeline/.venv/Scripts/python.exe -B data_pipeline/consolidate.py build
python -B scripts/verify_packaged_data.py
```

The maintained consolidation package inventories before copying, uses exact SHA256
aliases, projects existing table definitions, validates keys/types/relationships,
and retires only individually hash-verified old copies. The executed ledgers and
handoff are in `../docs/data/`. New clean-root sequence: `inventory`, `copy`,
`build` (includes initial reference finalization and full validation), `lineage`,
`references` (retained GIS, native housing segments, area FMR and receipt projections), then
`retire` only after tests pass. Use `finalize` only to resume an interrupted initial
export. These commands never invoke PostgreSQL, Docker or provider collectors.

New table contract: `../contracts/sql_ready/v1/`. Existing v1 B2 and spatial
contracts and `market_import_drop/` are unchanged. A new table-file contract is not
accepted by the current B2 importer; preserve its startup input until a future
adapter/migration/policy task is authorized. Current models/ERDs are not modified.

This is the **existing verified Phase 1–2 pipeline**, reorganized into the monorepo.
Raw and prepared datasets are located at `../data/raw/` and `../data/prepared/`; original QA reports are at `../data/reports/`.
The source-code modules, original 46 tests and B1.5 offline export tests are in
`northstar_data/` and `tests/`.

The scripts use four-space Python indentation and LF line endings. The 2026-11-10
cleanup preserved the processing logic and fixed Windows ZIP/manifest member paths
to use portable forward slashes. Original raw/prepared/research-report bytes were
not regenerated or changed.

## Formatting checks

From the repository root, using an activated virtual environment:

```bash
python -m pip install -r data_pipeline/requirements-dev.txt
python -m black --check --diff data_pipeline
python -m tabnanny data_pipeline
bash -n data_pipeline/run_local.sh
```

`pyproject.toml` pins the Black version and formatting options; `.editorconfig`
sets the same indentation and line endings in editors. To apply formatting, run
`python -m black data_pipeline`. Formatter dependencies are development-only and
are not added to the Django application or its Docker images.

## Offline checks (do not download anything)

From the repository root:

```bash
python -m pip install -r data_pipeline/requirements.txt
cd data_pipeline
python -m pytest -q
```

For a read-only check of preserved source/research hashes, run
`python scripts/verify_packaged_data.py` from the repository root.

`audit_live_data.py` recomputes independent raw/prepared consistency. Its new
`--report-dir` option writes fresh evidence separately, preserving the historical
reports. From the root, a non-destructive audit invocation is:

```bash
python data_pipeline/audit_live_data.py --root . --report-dir .f0/independent_audit
```

Without `--report-dir`, its legacy behavior still writes to `data/reports/`;
use that mode only when intentionally regenerating reports.
Likewise, `run_local.sh` runs preparation before its tests and is not a read-only
formatting or verification command.
To rerun the source preparation from **existing local inputs**, use:

```bash
python -m northstar_data.cli --root ..
```

`--collect` / `--refresh` explicitly contact official websites. Do **not** run them in Docker startup.
Existing verified originals should not be downloaded again merely because their locations have changed.
The source pipeline is **not** a Django importer. Original prepared CSVs keep their
research format. The B1.5 bridge produces separate v1 derivatives without running
the collector, normalizers or preparation CLI again.

## B1.5 offline export bridge

From the repository root:

```bash
python data_pipeline/export_prepared.py --root . --output market_import_drop
python data_pipeline/export_prepared.py --root . --output market_import_drop --validate-only
```

The extension is `northstar_data/export_bridge/`. It reads existing research CSVs
as strings/Decimals, maps verified definitions and identities to the exact 19
columns, retains source artifacts, validates the unchanged JSON Schema, and writes
reconciliation, geography and rental-availability reports. Independent raw/research
verification writes only inside the new bundle. Repeated export checks reuse an
unchanged valid version; this is file-generation behavior, not database-import
idempotency. No Django code or startup logic is called.

`market_import_drop/manifest.json` selects a complete version under `releases/`.
The directory is gitignored and excluded from Docker builds. It contains copied
original source bytes, research inputs, QA, metadata and new observation CSVs;
provider redistribution is not certified by this private export.

The configured ACS county derivative includes four complete supported counties,
excluding the six full-Utah-County aggregate metrics. FHFA state stays blocked
because the approved scopes have no Utah-wide benchmark category. The tax excerpt
is always blocked. Source units, FHFA base periods, ACS 2020–2024 periods and MOEs,
weekly mortgage dates, Zillow segments and source IDs are retained. Native Census
places keep their namespace/GEOID; the contract's city level is explicitly a
subcounty hierarchy alias, not a claim of municipal polygon equivalence.

Zillow/FHFA historical source boundary versions are explicitly unknown, rather
than invented; actual UGRC reference snapshot hashes/edit timestamps are recorded
separately. Municipal/ZIP display flags and parcel/address eligibility are separate.
ZIP overlap requires a contextual scope label and never certifies every address.

The bridge does not round high-precision values to the B1 database's eight decimal
places. It records affected rows so B2 can implement an explicit, reviewed precision
policy while retaining original decimal strings. This phase verifies the file
contract, not end-to-end database importing/publication.

The separate B2 backend importer now stores exact prepared values in
`NUMERIC(34,18)` and publishes verified complete releases; it does not call this
pipeline or recollect sources. See `../backend/apps/market_data/IMPORTER.md` and
`../docs/implementation/B2_VALIDATION.md` for operations and actual integration results.

**Pending:** Reviewed parcel/tax-area and assessment-year mapping; exact address eligibility. D1 acquired the complete original 2025 tax PDF. Original
historical records remain in `../docs/data_pipeline/` and `PATH_MIGRATION.md`.

## D2 acquired-source preparation (offline, file-only)

The extension is `northstar_data/preparation/`, within this existing package.
Use the optional isolated GIS/PDF environment; never install it in Django images:

```powershell
python -m venv data_pipeline/.venv
data_pipeline/.venv/Scripts/python.exe -m pip install -r data_pipeline/requirements-spatial.lock
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root .
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root . --validate-only
```

On POSIX, use `data_pipeline/.venv/bin/python`. Run from the repository root.
`requirements-spatial.txt` defines optional dependency constraints; the lock records
the executed environment, including pandas 2.3.3 compatible with this pipeline.
No backend dependencies or collectors change.

The build checks every D1 indexed file, its seal, source status and quality report;
existing historical original hashes are checked too. Only verified source bytes,
their provenance and audit references are promoted. Blocked/incomplete SAFMR raw
files, failed downloads and defective curve derivatives remain in D1 staging.
The raw snapshot preserves original paths, receipts/retrieval dates, service
versions, licensing evidence and source fields. Native curves and the separately
requested publisher-linearized representation are distinguished.

Permanent storage:

- `data/raw/acquired/d1-<fingerprint>/`: immutable verified original snapshot.
- `data/prepared/acquired/d2-<fingerprint>/`: 19-column numerical research exports,
  approved-scope candidates, separate GeoPackages, CSV relationships, metadata,
  quarantined numerical anomalies and source-specific quality reports.
- `data/reports/acquired/d2-<fingerprint>/`: executed extraction reconciliation,
  source disposition, build inputs and the complete workflow manifest.
- `data/reports/acquired/manifest.json`: pointer copy updated only after successful
  validation. `verification/` contains separate test/preservation evidence.

The fingerprint includes source provenance, preparation code, contract files,
reference geometry/allowlist hashes, dependency lock and actual package versions.
Existing snapshots are hash-verified and reused; changed inputs/code receive a
new version. Partial copies use atomic completion and never replace original
bytes. An interrupted output does not update the completed workflow pointer.

To operate without staging after promotion:

```powershell
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root . --source-snapshot data/raw/acquired/d1-<fingerprint>
```

The source snapshot is self-contained for new inputs and D1 evidence; existing
Northstar reference geometry and approved allowlist remain explicit, hashed
dependencies. No imported observations or publication state are used as inputs.

Numerical values use Decimal text, missing values create no row, and source
frequency/period/adjustment/measurement definitions remain distinct. Redfin
percentage-labelled level columns retain percent units (98.51 means 98.51%, no
implicit division by 100). MOM/YOY/WOW derived columns stay in raw data; D2 exports
the documented level metrics, with negative adjusted levels quarantined. Source
adjustment rows remain distinct even where a column is explicitly NSA.

HUD FMR uses labelled fiscal-year intervals; income-limit and insurance reference
dates are year labels with unknown effective bounds left blank. Policy rent,
asking rent, actual lease, income thresholds and observed household income are
different measures. Insurance examples retain their full hypothetical scenario.
Tax certified/proposed/adopted rates and blank/zero component cells stay distinct.

All 13 county research coverage and whole-Utah-County inputs remain available.
The unchanged approved v1 manifest enum has no extended-county research scope:
those numerical rows remain in the 19-column research exports, not falsely
labelled local. Candidate exports contain only the four full primary counties
or the explicitly labelled metro research context. Every candidate is `pending`;
backend policies and publication are deliberately untouched. Manifest paths are
resolved against the repository root, as documented in each candidate's notes.

Prepared spatial contracts and relation confidence definitions are in
`../contracts/spatial/v1/README.md`. No polygons, points or relational ZIP ratios
are forced into scalar observation records. All property eligibility flags remain
false. Parcel/address and parcel/tax relationships retain ambiguity and vintage
conflicts. Tax-map Rate zeros are placeholders, not adopted rates.

Run existing and D2 tests with the isolated environment from `data_pipeline/`:

```powershell
New-Item -ItemType Directory -Path .cache -Force | Out-Null
.venv/Scripts/python.exe -m pytest tests -q --basetemp .cache/unique-test-run -o cache_dir=.cache/pytest
```

Use a new temp directory name per execution. The optional D2 tests are skipped in
the base environment if GIS dependencies are absent. Validation is read-only;
the build calls no Docker, Django, database or provider service. Independent
readiness audit is the next phase, not part of this implementation.
