# 04 — Backend Phase B2: prepared-data importer, contract and handoff

## Source-of-truth interface

The **unchanged original** v1 schema and header list are copied under `contracts/v1/` for convenient reading, and remain authoritative in `docs/architecture/market_data/12_Prepared_Data_Contract/`.

- Manifest `contract_version`: `northstar-prepared-data/v1`.
- Observation `contract_schema`: `market-observations/v1`.
- Exactly 19 CSV columns, in this order:

```text
source_code,dataset_code,series_key,metric_code,geography_namespace,geography_code,geography_name,geography_level,boundary_version,reference_date,period_start,period_end,value,unit,frequency,segment_code,seasonal_adjustment,methodology_code,observation_metadata_json
```

- Each validated dataset has its own `dataset_code`, `scope_id`, `preparation_version`, complete snapshot, prepared file hash, actual quality report/hash, nonmissing `expected_observations`, and declared source artifacts. A single ZIP can contain multiple datasets and status=blocked entries.
- Allowed `scope_id` values: `northstar_local_v2`, `northstar_research_metros_v1`, `national_benchmarks_v1`.
- Geography mapping and source method metadata must be verified; do not claim arbitrary Zillow or ACS IDs resolve to exact parcel boundaries.

## The INCLUDED research pipeline is not directly importable

`data/` contains the complete verified source/QA archive contents but its top-level `manifest.json` is a file-integrity index with keys like `project`, `files`, etc., not `contract_version`, `generated_at`, `datasets`. Its prepared files have columns such as `source_id`, `geo_id`, `date`, `metric`, `time_frequency` rather than the exact 19 fields. Preserve the research files and QA as-is. Generate new compatible export files and manifests OFFLINE from the bundled prepared data using `docs/implementation/prompts/02A_OFFLINE_EXPORT_BRIDGE.md` if a later corrected v1 bundle has not already been supplied. Do not repeat downloads or replace existing research files.

**Do not** declare a real import PASS until corrected v1 export files have been generated/verified from the bundled source bytes (or supplied separately) and successfully imported against PostgreSQL.

## Importer responsibilities

1. Discover local available bundles inside the approved read-only import directory; never scan arbitrary host paths or download external URLs.
2. Validate manifest against the included JSON Schema with format and application-level required checks; validate exact contract version.
3. Resolve declared paths strictly inside import root; reject traversal, symlinks, oversized/unexpected files and unrecognized archives; archive extraction requires secure size/count limits.
4. Validate actual SHA-256 for every declared prepared file, quality report and available retained source input.
5. Parse CSV using Decimal-safe types; validate 19 headers, finite nonnull numbers, ISO dates, native units, frequency, scope and geography mappings; reject duplicate series-date keys.
6. Verify publisher provenance and reject artifacts claiming impossible publication dates. Do not convert weekly series to monthly, infer ACS monthly values, or impute missing prices.
7. Enforce validated complete snapshot and local scope approval; permit per-dataset partial failure isolation.
8. Copy accepted artifacts to protected persistent, content-addressed storage; register immutable `DataArtifact` and `ReleaseArtifact` records.
9. Stage observations; run import consistency rules; compute release fingerprint that changes when inputs/preparation change.
10. Publish atomically with a locked `MarketDataset` row and append-only publication event; old active release persists if candidate invalid or import fails.
11. Repeating unchanged prepared snapshot returns NOOP with no duplicate observations/releases; report status for every dataset.
12. Expose management commands `market_sync_prepared --root /imports --publish` and `market_status --all`, per approved architecture, and keep all synchronization outside request handlers.
13. Do not import incomplete 2025 Utah tax excerpt as complete/validated. Keep tax **blocked** until verified original PDF, extraction and tax area mapping exist.
14. Record structured `NO_INPUT`/`NOOP`/`PUBLISHED`/`REJECTED`/`FAILED` outcomes. Missing/corrupted data never blocks core app startup.

## Geographic distinctions

A location can be **eligible for city-level data display** while its exact **address/parcel eligibility** remains unresolved. Do not interpret a municipal polygon seam or `customer_coverage=False` in the older pipeline as a blanket ban on Salt Lake City, Lehi or Draper. The corrected pipeline should provide distinct review flags. Any importer exposing available data must retain review status and fallback labels.

The current exact southern line is an approximate latitude clip at the south extent of Provo. Do not silently declare every intersecting ZIP or entire Utah County eligible. Metro and national series may be exposed **only as labeled context**.

## Rental-history availability

A current nonmissing ZORI observation may support a labelled current benchmark, but not a trend claim. Monthly 12-month YoY needs observation at month t and month t-12, **13 consecutive observations for a complete uninterrupted 12-month window**. Use explicit exact-pair checks (not just number of rows) and optional stricter continuity gates. Do not treat a 12-observation window as a full YoY.

## Data-only owner vs backend owner

- Data-only owner: export 19 fields, create compliant manifest, preserve missingness in research/QA, keep old research integrity manifest unchanged and put new v1 manifest at an independent versioned output location, separation of geographic flags, sparse-rent readiness flags, remove stray partial downloads, leave tax blocked.
- Backend owner: validate import, store versioned observations, release idempotency, atomic publication, safe startup synchronization, typed API reads.
- Integration owner (after both): actual v1 export import + twice-start idempotency + rollback + Docker persistence; not verifiable from data ZIP alone.
