# 11 - Economic indicators, mortgage rates, inflation and missing unemployment context

Status: **EXISTING_NUMERICAL_CORE**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Use existing source/dataset/metric/series/release/observation tables for national CPI, weekly mortgage and source-specific indexes/survey contexts. Historical derived inflation/change/volatility is computed outside observed rows, with exact matching periods and named units. Future unemployment/wages require actual prepared data, policy and provenance first.

Evidence of need: PDF source families; data/prepared/fred_*.csv,fhfa,ACS..

## B. Mermaid ERD

Only canonical physical tables and real FKs are drawn. Dashed relationships are non-identifying FKs; solid relationships use an FK as child PK. Left 0..1 means nullable parent reference; parent-to-child cardinality is 0..many unless this FK is unique/PK or constrained by the same-dataset publication invariant. Snapshot JSON copies are intentional reproducibility payloads, not invented relational FKs.

```mermaid
erDiagram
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
    market_data_marketdataset ||--o| market_data_datasetpublication : dataset_id
    market_data_datasetrelease ||..o| market_data_datasetpublication : active_release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_datasetrelease ||..o{ market_data_marketobservation : release_id
    market_data_marketseries ||..o{ market_data_marketobservation : series_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`market_data_datasetpublication`](TABLE_REGISTRY.md#market-data-datasetpublication) | One current validated release pointer per dataset, dataset_id is PK. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketmetric`](TABLE_REGISTRY.md#market-data-marketmetric) | One explicit observed measurement definition/unit/type. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketobservation`](TABLE_REGISTRY.md#market-data-marketobservation) | Exact finite scalar value for one release/series/date; absent observation is not 0. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketseries`](TABLE_REGISTRY.md#market-data-marketseries) | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. Owner:market_data | EXISTING_B2 | R-shared |

## D. Relationships

- `market_data_datasetpublication`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..1 child); `active_release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..1 child).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketobservation`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketseries`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `metric_id -> market_data_marketmetric.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Use existing source/dataset/metric/series/release/observation tables for national CPI, weekly mortgage and source-specific indexes/survey contexts. Historical derived inflation/change/volatility is computed outside observed rows, with exact matching periods and named units. Future unemployment/wages require actual prepared data, policy and provenance first.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `data/prepared/fred_cpiaucsl.csv`.
- `data/prepared/fred_mortgage30us.csv`.
- `data/prepared/fhfa_metro.csv`.
- `data/prepared/fhfa_state.csv`.
- `data/prepared/acs_2024_counties.csv`.
- `data/prepared/acs_2024_places.csv`.
- `No acquired unemployment/wage series; not populated by design`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

No local unemployment/wage prepared series identified; they are future optional economic context, never private salary predictions.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
