# 10 - Versioned geography, boundaries, coverage, addresses and parcels

Status: **PLANNED_APPLICATION**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Future spatial adapter stages immutable source layers/features in pending releases, verifies source IDs/CRS/counts/flags, then applies payload-aware validation. Geography-feature links require documented identifiers. Queries distinguish valid analysis geometry from native retained invalid geometry; display approval and property-use eligibility remain independent.

Evidence of need: contracts/spatial/v1;D2 GeoPackages/reference metadata; approved geography..

## B. Mermaid ERD

Only canonical physical tables and real FKs are drawn. Dashed relationships are non-identifying FKs; solid relationships use an FK as child PK. Left 0..1 means nullable parent reference; parent-to-child cardinality is 0..many unless this FK is unique/PK or constrained by the same-dataset publication invariant. Snapshot JSON copies are intentional reproducibility payloads, not invented relational FKs.

```mermaid
erDiagram
    auth_user {
        integer id PK
        string username UK
        boolean is_staff
        boolean is_active
    }
    customer_evidence_document {
        bigint id PK
        integer owner_user_id FK
        string private_storage_key
        string sha256
        string content_type
    }
    customer_property {
        bigint id PK
        integer owner_user_id FK
        string property_type_code
        string bedroom_definition
        smallint bedrooms_min
        smallint bedrooms_max
    }
    customer_property_reference {
        bigint id PK
        integer owner_user_id FK
        bigint property_id FK
        bigint feature_id FK
        bigint evidence_document_id FK
        string match_method
        string review_state
        datetime reviewed_at
    }
    market_data_coverage_policy {
        bigint id PK
        bigint release_id FK
        string code
        string version
        date effective_from
    }
    market_data_coverage_rule {
        bigint id PK
        bigint policy_id FK
        bigint geography_id FK
        boolean display_allowed
        boolean requires_boundary_review
        string property_eligibility_state
    }
    market_data_dataartifact {
        bigint id PK
        string sha256 UK
        string storage_path
        string kind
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
    market_data_geography_feature {
        bigint id PK
        bigint geography_id FK
        bigint feature_id FK
        bigint evidence_artifact_id FK
        string mapping_method
        string review_state
    }
    market_data_geography_relation {
        bigint id PK
        bigint release_id FK
        bigint from_geography_id FK
        bigint to_geography_id FK
        bigint evidence_artifact_id FK
        string relation_kind
        string method_code
        string review_state
    }
    market_data_marketdataset {
        bigint id PK
        bigint source_id FK
        string code
        string payload_kind
    }
    market_data_spatial_feature {
        bigint id PK
        bigint layer_id FK
        string source_record_id
        integer native_srid
        geometry native_geom
        boolean geometry_valid
        boolean property_eligible
    }
    market_data_spatial_layer {
        bigint id PK
        bigint release_id FK
        bigint artifact_id FK
        string source_id
        string layer_name
        string layer_kind
    }
    auth_user ||..o{ customer_evidence_document : owner_user_id
    auth_user ||..o{ customer_property : owner_user_id
    auth_user ||..o{ customer_property_reference : owner_user_id
    customer_property ||..o{ customer_property_reference : property_id
    market_data_spatial_feature ||..o{ customer_property_reference : feature_id
    customer_evidence_document o|..o{ customer_property_reference : evidence_document_id
    market_data_datasetrelease ||..o{ market_data_coverage_policy : release_id
    market_data_coverage_policy ||..o{ market_data_coverage_rule : policy_id
    market_data_geography ||..o{ market_data_coverage_rule : geography_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_geography ||..o{ market_data_geography_feature : geography_id
    market_data_spatial_feature ||..o{ market_data_geography_feature : feature_id
    market_data_dataartifact ||..o{ market_data_geography_feature : evidence_artifact_id
    market_data_datasetrelease ||..o{ market_data_geography_relation : release_id
    market_data_geography ||..o{ market_data_geography_relation : from_geography_id
    market_data_geography ||..o{ market_data_geography_relation : to_geography_id
    market_data_dataartifact ||..o{ market_data_geography_relation : evidence_artifact_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_spatial_layer ||..o{ market_data_spatial_feature : layer_id
    market_data_datasetrelease ||..o{ market_data_spatial_layer : release_id
    market_data_dataartifact ||..o{ market_data_spatial_layer : artifact_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`auth_user`](TABLE_REGISTRY.md#auth-user) | Existing login identity and credential hash; retain configured default auth.User. Owner:django_framework | FRAMEWORK_EXPECTED | R-shared |
| [`customer_evidence_document`](TABLE_REGISTRY.md#customer-evidence-document) | Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact. Owner:customer | PROPOSED | FK endpoint context only |
| [`customer_property`](TABLE_REGISTRY.md#customer-property) | Private user subject/comparable property, including manually supplied out-of-state location. Owner:customer | PROPOSED | R-shared |
| [`customer_property_reference`](TABLE_REGISTRY.md#customer-property-reference) | Reviewed or candidate private-property/public-feature bridge; never inferred by shared labels. Owner:customer | PROPOSED | R-shared |
| [`market_data_coverage_policy`](TABLE_REGISTRY.md#market-data-coverage-policy) | Versioned customer-display/coverage policy with immutable evidence. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_coverage_rule`](TABLE_REGISTRY.md#market-data-coverage-rule) | Distinct display approval, boundary review and exact property-eligibility status per policy/geography. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_dataartifact`](TABLE_REGISTRY.md#market-data-dataartifact) | Globally byte-deduplicated immutable public/source artifact and controlled storage key. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_geography_feature`](TABLE_REGISTRY.md#market-data-geography-feature) | Versioned many-to-many link from source geography to documented boundary feature components. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_geography_relation`](TABLE_REGISTRY.md#market-data-geography-relation) | Explicit reviewed or candidate cross-namespace/overlapping geography mappings; no universal parent_id. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_spatial_feature`](TABLE_REGISTRY.md#market-data-spatial-feature) | Source-snapshot feature with native geometry and attributes; not a stable economic property. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_spatial_layer`](TABLE_REGISTRY.md#market-data-spatial-layer) | One immutable source layer per selected dataset release, not a unique-property population. Owner:market_data | PROPOSED | W-owninglifecycle |

## D. Relationships

- `customer_evidence_document`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_property`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_property_reference`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `property_id -> customer_property.id` (required 1 parent; parent has 0..manychildren); `feature_id -> market_data_spatial_feature.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_coverage_policy`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren).
- `market_data_coverage_rule`: `policy_id -> market_data_coverage_policy.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_geography_feature`: `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren); `feature_id -> market_data_spatial_feature.id` (required 1 parent; parent has 0..manychildren); `evidence_artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).
- `market_data_geography_relation`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `from_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren); `to_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren); `evidence_artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_spatial_feature`: `layer_id -> market_data_spatial_layer.id` (required 1 parent; parent has 0..manychildren).
- `market_data_spatial_layer`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Future spatial adapter stages immutable source layers/features in pending releases, verifies source IDs/CRS/counts/flags, then applies payload-aware validation. Geography-feature links require documented identifiers. Queries distinguish valid analysis geometry from native retained invalid geometry; display approval and property-use eligibility remain independent.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/ (all32GeoPackages)`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/metadata/geography.json`.
- `data/raw/gis_counties.geojson`.
- `data/raw/gis_municipal.geojson`.
- `data/raw/gis_zips.geojson`.
- `contracts/spatial/v1/README.md`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

PostGIS16-compatible deployment/version and explicit future spatial import contract required. Invalid/native-curve geometry retained, not financially certified.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
