# 12 - Source, acquisition, release, import, quality and publication history

Status: **EXISTING_CORE_PLUS_PROPOSED_ACQUISITION_HISTORY**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Preserve B2 dataset locking, immutable artifacts/releases, durable import issues and atomic publication pointer/event. New receipt rows distinguish actual acquisition from local file receipt/import attempts; unknown dates stay NULL. Future spatial/relation modes extend guards/limits explicitly; no new collector or startup import action occurs in this documentation task.

Evidence of need: Implemented B1/B2 models/guards/importer;D1/D2 provenance and audit..

## B. Mermaid ERD

Only canonical physical tables and real FKs are drawn. Dashed relationships are non-identifying FKs; solid relationships use an FK as child PK. Left 0..1 means nullable parent reference; parent-to-child cardinality is 0..many unless this FK is unique/PK or constrained by the same-dataset publication invariant. Snapshot JSON copies are intentional reproducibility payloads, not invented relational FKs.

```mermaid
erDiagram
    market_data_acquisition_event {
        bigint id PK
        bigint dataset_id FK
        bigint artifact_id FK
        bigint receipt_artifact_id FK
        string event_fingerprint
        datetime acquired_at
        datetime recorded_at
    }
    market_data_dataartifact {
        bigint id PK
        string sha256 UK
        string storage_path
        string kind
    }
    market_data_datasetpublication {
        bigint dataset_id PK, FK
        bigint active_release_id FK
        datetime activated_at
    }
    market_data_datasetrelease {
        bigint id PK
        bigint dataset_id FK
        string release_fingerprint
        string contract_version
        string validation_state
    }
    market_data_datasource {
        bigint id PK
        string code UK
        string name
        string homepage_url
    }
    market_data_geography {
        bigint id PK
        string namespace
        string external_code
        string level
        string boundary_version
    }
    market_data_importrun {
        bigint id PK
        bigint dataset_id FK
        bigint release_id FK
        string status
        string trigger
        string contract_version
    }
    market_data_marketdataset {
        bigint id PK
        bigint source_id FK
        string code
        string payload_kind
    }
    market_data_marketmetric {
        bigint id PK
        string code UK
        string name
        string definition
    }
    market_data_marketobservation {
        bigint id PK
        bigint release_id FK
        bigint series_id FK
        date reference_date
        date period_start
        date period_end
        decimal value
        string validation_status
    }
    market_data_marketseries {
        bigint id PK
        bigint dataset_id FK
        bigint metric_id FK
        bigint geography_id FK
        string frequency
        string segment_code
        string seasonal_adjustment
        string methodology_code
    }
    market_data_publicationevent {
        bigint id PK
        bigint dataset_id FK
        bigint previous_release_id FK
        bigint new_release_id FK
        bigint run_id FK
        datetime activated_at
        string reason
    }
    market_data_releaseartifact {
        bigint id PK
        bigint release_id FK
        bigint artifact_id FK
        string role
        integer position
    }
    market_data_validationissue {
        bigint id PK
        bigint run_id FK
        bigint series_id FK
        string severity
        string code
        date reference_date
    }
    market_data_marketdataset ||..o{ market_data_acquisition_event : dataset_id
    market_data_dataartifact ||..o{ market_data_acquisition_event : artifact_id
    market_data_dataartifact o|..o{ market_data_acquisition_event : receipt_artifact_id
    market_data_marketdataset ||--o| market_data_datasetpublication : dataset_id
    market_data_datasetrelease ||..o| market_data_datasetpublication : active_release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_marketdataset ||..o{ market_data_importrun : dataset_id
    market_data_datasetrelease o|..o{ market_data_importrun : release_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_datasetrelease ||..o{ market_data_marketobservation : release_id
    market_data_marketseries ||..o{ market_data_marketobservation : series_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
    market_data_marketdataset ||..o{ market_data_publicationevent : dataset_id
    market_data_datasetrelease o|..o{ market_data_publicationevent : previous_release_id
    market_data_datasetrelease ||..o{ market_data_publicationevent : new_release_id
    market_data_importrun o|..o{ market_data_publicationevent : run_id
    market_data_datasetrelease ||..o{ market_data_releaseartifact : release_id
    market_data_dataartifact ||..o{ market_data_releaseartifact : artifact_id
    market_data_importrun ||..o{ market_data_validationissue : run_id
    market_data_marketseries o|..o{ market_data_validationissue : series_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`market_data_acquisition_event`](TABLE_REGISTRY.md#market-data-acquisition-event) | Receipt-level acquisition lineage, separate from byte-deduplicated DataArtifact and importer attempts. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_dataartifact`](TABLE_REGISTRY.md#market-data-dataartifact) | Globally byte-deduplicated immutable public/source artifact and controlled storage key. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_datasetpublication`](TABLE_REGISTRY.md#market-data-datasetpublication) | One current validated release pointer per dataset, dataset_id is PK. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_importrun`](TABLE_REGISTRY.md#market-data-importrun) | Durable per-attempt importing audit distinct from source acquisition time. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_marketmetric`](TABLE_REGISTRY.md#market-data-marketmetric) | One explicit observed measurement definition/unit/type. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_marketobservation`](TABLE_REGISTRY.md#market-data-marketobservation) | Exact finite scalar value for one release/series/date; absent observation is not 0. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_marketseries`](TABLE_REGISTRY.md#market-data-marketseries) | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_publicationevent`](TABLE_REGISTRY.md#market-data-publicationevent) | Append-only initial/update/rollback publication history. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_releaseartifact`](TABLE_REGISTRY.md#market-data-releaseartifact) | Ordered many-artifact provenance associations with explicit roles. Owner:market_data | EXISTING_B2 | W-owninglifecycle |
| [`market_data_validationissue`](TABLE_REGISTRY.md#market-data-validationissue) | Bounded importer diagnostics and precise file/series/date issue location. Owner:market_data | EXISTING_B2 | W-owninglifecycle |

## D. Relationships

- `market_data_acquisition_event`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren); `receipt_artifact_id -> market_data_dataartifact.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_datasetpublication`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..1 child); `active_release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..1 child).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_importrun`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `release_id -> market_data_datasetrelease.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketobservation`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketseries`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `metric_id -> market_data_marketmetric.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_publicationevent`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `previous_release_id -> market_data_datasetrelease.id` (nullable 0..1 parent; parent has 0..manychildren); `new_release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `run_id -> market_data_importrun.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_releaseartifact`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).
- `market_data_validationissue`: `run_id -> market_data_importrun.id` (required 1 parent; parent has 0..manychildren); `series_id -> market_data_marketseries.id` (nullable 0..1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Preserve B2 dataset locking, immutable artifacts/releases, durable import issues and atomic publication pointer/event. New receipt rows distinguish actual acquisition from local file receipt/import attempts; unknown dates stay NULL. Future spatial/relation modes extend guards/limits explicitly; no new collector or startup import action occurs in this documentation task.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `data/reports/acquired/manifest.json`.
- `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897/provenance.json`.
- `market_import_drop/manifest.json`.
- `contracts/v1/manifest.schema.json`.
- `contracts/spatial/v1/dataset.schema.json`.
- `D2quality/quarantine/source documentation and prioraudit evidence`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

New spatial/relation artifact roles and payload-aware validation must be reviewed without loosening current numerical finalization invariants.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
