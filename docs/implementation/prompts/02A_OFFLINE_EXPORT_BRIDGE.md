# Codex — B1.5: Offline conversion of EXISTING prepared research outputs to the v1 import contract

**Only run after F0 and B1 are complete, and only if an already corrected v1 export is not present.** Work entirely offline. Do NOT re-collect or reprocess the 15 successful official sources. Source of truth for data bytes is `data/` and its QA/provenance. Preserve `data/raw/`, `data/prepared/`, `data/reports/`, the historical research manifest at `docs/data_pipeline/original_research_manifest.json`, and the existing Python pipeline in `data_pipeline/`. Refer to `docs/data_pipeline/PATH_MIGRATION.md` for original-to-current path mapping. The incomplete Utah 2025 property tax source stays blocked.

## Contract

Use `contracts/v1/manifest.schema.json` and `contracts/v1/observations.columns.txt` exactly:

`source_code,dataset_code,series_key,metric_code,geography_namespace,geography_code,geography_name,geography_level,boundary_version,reference_date,period_start,period_end,value,unit,frequency,segment_code,seasonal_adjustment,methodology_code,observation_metadata_json`

Manifest contract `northstar-prepared-data/v1`, record `market-observations/v1`. Do not overwrite research `manifest.json`. Generate `market_import_drop/` compatible new exports and quality reports, under a well-defined versioned output path. If another existing validated corrected v1 bundle already exists, verify and adopt it instead of repeating this conversion.

## Required non-destructive bridge

- Inspect actual raw/prepared columns and source data dictionary, infer **only verified** source/metric/geography mappings. Don't invent boundary versions, release/publication dates or property-level locations. Use explicitly-null/unknown contract-valid values where supported; if required values cannot be justified, flag blocked and document rather than fabricate.
- Export **only nonmissing finite numerical observations**; preserve every missing value in original research files/QA and report missing-count reconciliation. Avoid float precision loss and keep source native units and dates. Preserve weekly mortgage dates, CPI level/base and ACS 2020–2024 five-year period and MOEs.
- Keep national FRED benchmarks, state/metro FHFA, city/ZIP Zillow and metro research clearly separate by metric, scope and geography. `scope_id` values: `northstar_local_v2`, `northstar_research_metros_v1`, `national_benchmarks_v1`. If data does not fit supported contract, flag it rather than silently relabel.
- Separate **historical data display approval** from **exact address/parcel eligibility** and geographic-boundary-review flags; do not accidentally exclude Salt Lake City, Lehi or Draper due to tiny seams. Retain boundary-ambiguity metadata and ZIP-overlap warnings; do not certify parcel eligibility.
- Add ZORI availability indicators. 12-month YoY requires t vs t-12; an uninterrupted 12-month period normally needs **13 monthly values**. Check actual date pairs and optional continuity; never infer from 12 rows alone.
- Do not convert Morgan tax excerpt into publishable full tax coverage. Do not recreate the four hidden stale download fragments excluded during monorepo reorganization; their original names and hashes are documented in `docs/data_pipeline/original_file_path_mapping.json`.
- Use prepared-data v1 manifest metadata including complete per-dataset snapshots, sha256 of new CSVs, source provenance references, preparation_version, source artifact mapping, quality report location/hash, expected actual nonmissing counts, explicit publishability and blocked flags. Follow JSON Schema and architecture, not assumptions.
- Implement code as small documented extension of the existing pipeline, not a second independent collector. Include deterministic offline tests, actual reconciliation of all selected observations and SHA hashes, and verify no mutation of original source bytes/files.

## Deliverables and stop gate

Write compatible new exports and their v1 manifest into `market_import_drop/` in the local repo; add optional small bridge code/tests and documentation. Report actual row counts, schema checks, retention of original research missingness, failed/blocked datasets and exact test evidence. **Stop after adapter.** Don't implement importer or change schema in this task. A failure to map a required field truthfully is a blocker, not an excuse to fabricate data.
