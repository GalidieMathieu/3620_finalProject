# 03 — Django modules and responsibilities (revised)

## Important boundary change

**No source-specific downloading, scraping, Zillow CSV parsing or Pandas transformation inside Django.** Those operations have already been assigned to the independent GPT-6 / ChatGPT Work data-preparation pipeline. Django validates and imports the **prepared bundle contract** from section 12. This is a proposed tree; Phase 0 must inspect actual folders before implementation.

```text
<existing Django root>/
  market_data/
    apps.py
    models.py
    contracts.py            # Typed domain/query schemas
    exceptions.py
    migrations/
    services/
      publication.py        # Atomic active-pointer swap + events
      query.py              # Simulation-facing public query service
      status.py             # Last import/active release/freshness
    prepared_import/
      manifest.py           # Strict manifest schema/path/hash/version checks
      readers.py            # CSV/Parquet reader only; NO raw Zillow parser
      validation.py         # Recheck normalized records and scope
      identities.py         # Resolve source/metric/series/geography codes
      artifacts.py          # Copy verified inputs to persistent CAS storage
      staging.py            # Insert immutable candidate release/rows
      sync.py               # Iterate all ready dataset entries
      comparison.py         # Compare previous/new complete releases
    management/commands/
      market_sync_prepared.py
      market_import_prepared.py
      market_status.py
      market_rollback.py     # Only after explicit authorization/test gate
    tests/
      fixtures/             # Small test fixtures; never fake production data
      test_manifest.py
      test_hashes.py
      test_geography.py
      test_staging.py
      test_publication.py
      test_sync.py
      test_query.py
```

## CLI contract

```bash
# Import all complete validated entries described by the bundle manifest.
python manage.py market_sync_prepared --root /imports --publish

# Restrict to one dataset entry; useful during development.
python manage.py market_import_prepared --root /imports --dataset zillow_zhvi_metro_mid_tier_sa --publish

# Stage without activating publication.
python manage.py market_import_prepared --root /imports --dataset zillow_zhvi_metro_mid_tier_sa

# Show release/quality/freshness status.
python manage.py market_status --all
```

`--publish` explicitly authorizes activation of *validated* releases. The documented `market-sync` Compose service always passes `--publish`. A completely missing `/imports/manifest.json` is a safe **no-input** status on the startup job (not a fake success/validation), while malformed or tampered data yields an error and leaves the active version unchanged. Each dataset failure should not stop other independent eligible datasets from importing unless the manifest itself is untrusted or broken. Report per-dataset failures.

## Django responsibilities

| Module | Does | Must not do |
|---|---|---|
| `manifest.py` | Validate typed manifest, paths, hashes, versions, dataset list | Trust input unchecked or read paths outside `/imports` |
| `readers.py` | Stream prepared CSV/Parquet and enforce column types | Interpret source-specific wide Zillow CSV or silently repair bad values |
| `validation.py` | Verify identifiers, expected units, rows, dates, uniqueness, scope, quality gate and regressions | Replace external QA entirely or alter source values |
| `artifacts.py` | Verify bytes, copy into read-protected persistent content-addressed store | Expose raw market artifacts via React/static/media |
| `staging.py` | Create releases/observations atomically, record audit | Modify active pointer directly |
| `comparison.py` | Compare added/removed/changed series+date Decimal values | Compare only displayed strings or row numbers |
| `publication.py` | Lock dataset row, select validated release and write event in one transaction | Allow invalid/incomplete snapshots to publish |
| `sync.py` | Iterate manifest datasets and call above with NOOP/FAIL per dataset | Scrape, download or run model training |
| `query.py` | Return published observations with exact measurement/geo/version metadata | Read unpublished candidate by default or guess local fallback |

## Source pipeline integration

The external preparation ZIP may contain `01_raw_data/`, `02_prepared_data/`, `03_quality_reports/`, `04_python_pipeline/`, `05_documentation/` and `manifest.json`. Django imports **only the manifest-declared, validated prepared files**, not the entire directory blindly. Source Python code can be retained for reproducibility but is **not installed as a second Django ETL implementation**.

## Configuration

- `MARKET_IMPORT_ROOT` -> read-only mounted directory containing `manifest.json` and corresponding paths.
- `MARKET_ARTIFACT_ROOT` -> persistent private artifact volume.
- `MARKET_PREPARED_CONTRACT_VERSION` -> supported version, initially `northstar-prepared-data/v1`.
- `MARKET_ALLOWED_SCOPE_ID` -> `northstar_wasatch_front_v2` after approved geographic mapping is available; research-only datasets may have distinct `scope_id`.
- `MARKET_STARTUP_IMPORT` / `MARKET_STRICT_IMPORT_ON_START` only as documented operator settings, not hidden side effects.
- Configured maximum file sizes, row counts and allowed formats; never accept arbitrary customer-uploaded paths.

## Public query interface

The Simulation domain imports only `market_data.services.query.MarketDataQueryService` plus typed results/exceptions. It never receives a Pandas DataFrame or depends on `manifest.json`, Django ingestion flags, original Zillow column names, or source-specific decoding.

## Docker integration

`api` image owns Django, `migrate` is a one-shot job using the same image, `market-sync` is a one-shot job using the same image and mounted input/output volumes. No long-running data collector is needed. See section 11 for a concrete **adaptation template**, not deployed code.
