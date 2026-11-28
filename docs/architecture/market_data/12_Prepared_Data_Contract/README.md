# 12 — Prepared-data ZIP → Django import contract (v1)

## This is the critical coordination point

The external GPT-6/ChatGPT Work workflow is already collecting and preparing datasets. It must export **real prepared observations and real quality reports**; Django must receive exactly documented identifiers, units, filenames, hashes, source metadata and geographic scope. **Do not ask Codex to download and reparse the raw Zillow files.**

A desired prepared bundle can retain this layout:

```text
Northstar_Market_Data/
  manifest.json
  01_raw_data/...
  02_prepared_data/...
  03_quality_reports/...
  04_python_pipeline/...
  05_documentation/...
  06_work_handoff/... (if available)
```

Django reads the `manifest.json` and only the paths it declares. The entire bundle is copied/extracted to the host `market_import_drop/` and mounted read-only as `/imports`. The importer uses SHA-256 to prove paths contain exactly the expected bytes.

## Versioning

- Top-level `contract_version`: `northstar-prepared-data/v1`.
- Per-dataset `dataset_code` is stable **within source scope**, not an arbitrary filename.
- Per-dataset `preparation_version` identifies parsing/transformation code version (e.g. commit or semantic version, not an invented timestamp).
- Each import requires a **complete** dataset snapshot for its dataset-specific scope. An incremental file alone must not replace a full active dataset.
- `scope_id` values can be `northstar_local_v2`, `northstar_research_metros_v1` or `national_benchmarks_v1`; validate geography against corresponding allowlists/identifiers and metrics. Add actual versioned geography mapping artifacts to the bundle when local scope is involved.

## Top-level manifest schema

The machine-readable JSON Schema is in `manifest.schema.json`. Every dataset entry should describe:

| Field | Rule |
|---|---|
| `dataset_code`,`source_code`,`scope_id` | Required stable strings |
| `status` | `validated`, `blocked` or `pending`; import only validated |
| `snapshot_type` | `complete` required for publish |
| `preparation_version` | Required for validated entry |
| `prepared_file` | Relative path to real `.csv` or `.parquet` |
| `prepared_sha256` | Required exact checksum |
| `quality_report` and `quality_sha256` | Required real executed QA report + exact hash |
| `input_artifacts[]` | Source file path/hash and original URL where retained; missing retained bytes clearly explained |
| `retrieved_at` | Actual input retrieval time, nullable if unavailable |
| `source_published_at` | Verified timestamp or null, never guessed from retrieval |
| `expected_observations` | Count of nonmissing prepared rows, verified by importer |
| `contract_schema` | Expected normalized record contract, e.g. `market-observations/v1` |
| `geography_mapping_file` | Optional file+hash for local allowlist/crosswalk; required if new geography codes have not been approved |

`generated_at` records when *this bundle manifest* was created. Do not imply it was the original publisher's release time.

## Prepared observations: `market-observations/v1`

The normalized numerical observations CSV uses one row per **source-defined series + observation/reference period**, never one column per month.

Required columns (also in `observations.columns.txt`):

- `source_code`, `dataset_code`
- `series_key`
- `metric_code`
- `geography_namespace`, `geography_code`, `geography_name`, `geography_level`, `boundary_version`
- `reference_date` (`YYYY-MM-DD`)
- `period_start`, `period_end` (empty if not supplied; retained for weekly/ACS/multi-year concepts)
- `value` (finite Decimal string, source metric's actual units; **nonmissing rows only**)
- `unit`, `frequency`
- `segment_code`, `seasonal_adjustment`, `methodology_code`
- `observation_metadata_json` (JSON object or `{}`, including ACS survey vintage and margin of error when relevant)

The importer must validate exact row identity, types, units, dates, frequency and geo namespace. A metric with special supplementary values (e.g. ACS MOE) may use typed metadata and/or a separate measure, but the decision must be source-specific and documented. The Django `MarketObservation` model must preserve `observation_metadata` JSONB to avoid dropping required survey information; do not put arbitrary credentials into it.

**Missing observation means no row**, not a fake zero. Leading missingness and other absent dates must remain in the quality report. A CSV with the same series/date repeated is invalid. A city/ZIP record is not the same as a metro record with a similar name.

## Research vs local product exposure

- `northstar_research_metros_v1`: retains the four historic Zillow metro series (Salt Lake, Ogden, Provo, Logan). Not a rule that all four metros are available as exact local user geographies.
- `northstar_local_v2`: supported local scope covers **all Weber, Davis, Salt Lake, Morgan counties and northern Utah County through Provo**. Official GIS boundaries and validated mapping version must govern included city/ZIP/ZCTA/tax-area units. A ZIP partially overlapping supported area requires explicit scope/overlap treatment; cannot be silently deemed entirely covered.
- `national_benchmarks_v1`: CPI and mortgage-rate sources may be nationwide by nature; must identify geography=`nation` and explicit national benchmark attribution.

## Must happen before Codex imports the actual final ZIP

1. Verify the external archive actually contains `manifest.json`, correct paths, source hashes and real prepared files. Its earlier prompts did not guarantee this exact schema; it may require a **thin export/manifest conversion step in the external pipeline**.
2. Review all unique `dataset_code` and `metric_code` values and source units. Don't assume four Zillow metros are the only imported ZHVI coverage after the extended local collection.
3. Confirm geographic allowlist GIS source and version; build a report of local area coverage and partial intersections.
4. Verify all quality reports were executed on actual source data, not boilerplate, and reflect current dataset versions.
5. Do not place API keys, customer account data or private financial data inside the ZIP.

## Ready-to-paste request to the external preparation ChatGPT

> Please ensure the final `Northstar_Market_Data` ZIP exports a top-level `manifest.json` conforming to `northstar-prepared-data/v1` from the attached architecture's section 12, and per-dataset normalized observation files with the exact `market-observations/v1` column contract. Include real SHA-256 for every declared file, status, source metadata, quality report, source geography identifiers, explicit scope IDs (`northstar_local_v2`, `northstar_research_metros_v1`, `national_benchmarks_v1`) and preparation version. Keep raw original files and executed quality reports. Do not create fake observations; report any source that cannot be accessed. If the present pipeline differs, add a minimal exporter/adaptor rather than rewriting the collectors. Keep all Weber/Davis/Salt Lake/Morgan counties and northern Utah County through Provo as customer coverage; the four Zillow metro histories are separate research scope.
