# 02 — PostgreSQL schema (revised for prepared data and repeated startup)

**Status:** Proposed schema, not an implemented migration. Preserve and adapt existing project models after a repository audit. The former design had 12 entities. This version has **13**: `RawArtifact` becomes generic immutable `DataArtifact`, and `ReleaseArtifact` is added to support many source/prepared artifacts per release.

## Relationship overview

```text
DataSource --< MarketDataset --< MarketSeries >-- MarketMetric
                 |                   |
                 |                   >-- Geography
                 |
                 +--< DatasetRelease --< MarketObservation >-- MarketSeries
                 |          |
                 |          +--< ReleaseArtifact >-- DataArtifact
                 |
                 +--< ImportRun --< ValidationIssue
                 +--- DatasetPublication -> active DatasetRelease
                 +--< PublicationEvent (append-only changes)
```

Use one PostgreSQL database. The Customer and Simulation models are not modified. Prefer PROTECT for immutable provenance and published data, explicit constraints, Django migrations and decimal numeric values. Prefix paths and primary-key types with actual existing conventions.

## 1. DataSource

`id` PK; `code` UNIQUE; `name`; `homepage_url`; `documentation_url` nullable; `terms_url` nullable; `access_method` (`csv`,`api`,`published_file`,`permitted_html`,`local`); `created_at`. Acquisition provider can differ from underlying statistical publisher; record both when applicable.

## 2. MarketDataset

`id` PK; `source_id` FK; `code` unique within source; `name`; `description`; `source_url` nullable; `methodology_url` nullable; `configuration` JSONB (no secrets); `active` bool; `last_checked_at` nullable. Dataset identity must distinguish source family, location granularity, segment and adjustment, e.g. `zillow_zhvi_metro_mid_tier_sa` versus city/ZIP ZHVI or ZORI. Maintain exactly one active release per dataset, not one for the entire ZIP.

## 3. Geography

`id` PK; `namespace` (e.g. `zillow_metro`, `census_county`, `utah_tax_area`, `nation`); `external_code`; `name`; `level` (`metro`,`county`,`city`,`zip`,`zcta`,`tax_area`,`state`,`nation`); `state_code` nullable; `boundary_version` NOT NULL; `metadata` JSONB. `UNIQUE(namespace, external_code, boundary_version)`.

Support territory is **not** derived from `StateName==UT`. Maintain a versioned allowlist/crosswalk produced by the external geographic-preparation pipeline; its release can be imported as a reference dataset later if necessary. Do not claim unverified crosswalks or geographic containment.

## 4. MarketMetric

`id` PK; `code` UNIQUE; `name`; `definition`; `unit`; `measurement_type`; `metadata` JSONB. Examples: `zhvi_typical_home_value_usd` = USD, `zori_market_rent` = USD/month, `fhfa_hpi` = index points, `cpi` = index points, `pmms_30y_fixed_rate` = percent (6.5 means 6.5%, not 0.065). Do not conflate market asking rents, survey rents or actual signed leases.

## 5. MarketSeries

`id` PK; `dataset_id` FK; `metric_id` FK; `geography_id` FK; `source_series_key` required; `frequency` (`weekly`,`monthly`,`quarterly`,`annual`,`multi_year`); `segment_code` required; `seasonal_adjustment` required; `methodology_code` required; `description`; `is_active`. `UNIQUE(dataset_id,source_series_key)` and `UNIQUE(dataset_id,metric_id,geography_id,frequency,segment_code,seasonal_adjustment,methodology_code)`. Use explicit `not_applicable` rather than nullable uniqueness dimensions.

## 6. DataArtifact (replaces RawArtifact)

An immutable record for every preserved raw, prepared, quality or manifest artifact. Fields: `id`; `sha256` (64 lowercase hex); `storage_path` under controlled persistent root; `kind` (`raw_source`,`prepared`,`manifest`,`quality_report`,`geography_reference`); `content_type`; `size_bytes` >=0; `original_filename`; `source_url` nullable; `first_seen_at`; `retrieved_at` nullable; `metadata` JSONB. Deduplicate identical *bytes* by `UNIQUE(sha256)` or document an alternate storage policy if provenance demands duplicate metadata per acquisition. Multiple sources can cite a shared blob without merging provider identities.

Artifact paths are not externally supplied absolute paths; importer copies verified files into a content-addressed, persistent volume. A raw file can remain in the external archive; it should be copied into protected storage when its release is published where permitted.

## 7. DatasetRelease

`id`; `dataset_id` FK; `release_fingerprint` (hash of canonical release descriptor, source hashes, prepared hashes, dataset/scope/contract and pipeline version); `contract_version`; `preparation_version`; `source_version_label` nullable; `source_published_at` nullable; `first_seen_at`; `validation_state` (`pending`,`validated`,`rejected`); `validation_summary` JSONB; `validated_at` nullable; `created_at`. `UNIQUE(dataset_id,release_fingerprint)`.

Do **not** keep the old mandatory single `raw_artifact_id` FK. Input snapshots can reference multiple artifacts through `ReleaseArtifact`. Reprocessing identical raw input with changed preparation logic yields a new fingerprint and can produce a distinct release; unchanged re-runs are NOOP.

## 8. ReleaseArtifact — new join entity

`id`; `release_id` FK -> DatasetRelease; `artifact_id` FK -> DataArtifact; `role` (`source_input`,`prepared_observations`,`manifest`,`quality_report`,`geographic_reference`); `position` int >=0 (when ordered source inputs matter). `UNIQUE(release_id,artifact_id,role)` plus `UNIQUE(release_id,role,position)` if `position` is used. Validate that required prepared + manifest artifacts exist before marking release `validated`. A release can reference many raw source files.

## 9. MarketObservation

`id`; `release_id` FK; `series_id` FK; `reference_date` DATE; `period_start` DATE nullable; `period_end` DATE nullable; `value` NUMERIC(24,8) finite; `validation_status` (`valid`,`warning_accepted`); `source_row_number` nullable; `observation_metadata` JSONB (e.g. ACS survey vintage/MOE if applicable; sanitized and bounded). `UNIQUE(release_id,series_id,reference_date)`. `CHECK(period_start<=period_end)` where both set. Service invariant: release and series must refer to the **same dataset**, enforced with validation + tests; consider DB-level guard after repository review. No missing-as-zero rows. Published records immutable.

## 10. ImportRun

`id`; `dataset_id` FK; `release_id` nullable FK; `status` (`running`,`validated`,`published`,`noop`,`rejected`,`failed`); `trigger` (`startup`,`manual`,`scheduled`,`test`); `contract_version`; `preparation_version`; `started_at`; `finished_at` nullable; `rows_examined`/`observations_valid`/`observations_missing`/`observations_rejected` nonnegative; `summary` JSONB; `error_message` sanitized. **Each startup sync attempt** produces its own audit record, even NOOP or failed checks; a missing manifest can produce a global log or an optional run summary, not a fake DatasetRelease.

## 11. ValidationIssue

`id`; `run_id` FK; `severity` (`info`,`warning`,`error`); `code`; `series_id` nullable FK; `reference_date` nullable; `source_location` nullable; `message`; `details` JSONB. Used for hash mismatches, invalid geography, schema drift, coverage regression, duplicate series/date, contract mismatch and quality failures.

## 12. DatasetPublication

`dataset_id` OneToOne FK; `active_release_id` FK; `activated_at`. Service guarantees candidate belongs to dataset and is fully staged and validated. In transaction, **lock the MarketDataset row** for concurrent first publish; never rely on locking a nonexistent publication row.

## 13. PublicationEvent

`id`; `dataset_id` FK; `previous_release_id` nullable; `new_release_id` FK; `run_id` nullable FK; `activated_at`; `reason` (`initial`,`update`,`rollback`). Append-only event; rollback activates a validated earlier release without deleting newer history.

## Index guidance

- Geography unique source IDs; MarketSeries composite identity and `(metric_id,geography_id)`.
- DatasetRelease `(dataset_id,first_seen_at)` and unique release fingerprint.
- Observation unique `(release_id,series_id,reference_date)`; useful `(series_id,reference_date)` for revision comparison.
- ImportRun `(dataset_id,started_at)`; ValidationIssue `(run_id,severity)`.
- PublicationEvent `(dataset_id,activated_at,id)`.
- Do not add partitioning, a second DB or duplicate implicit indexes without measured need.

## Source and time semantics

`reference_date` is the period measured; `source_published_at` is nullable and **must not be inferred** from retrieval; pipeline manifest records actual acquisition time and preparation time; `first_seen_at` is the date Northstar first received that prepared snapshot; `activated_at` is when Northstar published it. This metadata does not reconstruct hypothetical original 2018 source vintages from today's revised file.

## Publication invariants

1. Candidate is a **complete, coherent snapshot for one dataset's configured scope**; a partial source update cannot replace a full published dataset unless explicitly designed and validated as such.
2. All prepared files, raw-hash references and quality reports are verified before release can become publishable.
3. The new active pointer and event are updated together in one database transaction.
4. Failed, invalid, partial or out-of-scope input leaves prior valid version in place.
5. Multiple dataset entries in one ZIP can succeed or fail independently. The consolidated sync report must explicitly show each result.
