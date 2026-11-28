# 16 - Address/parcel confidence, parcel/tax candidates and directional ZIP/county allocations

Status: **PLANNED_APPLICATION**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Resolve exact source snapshot IDs, explode candidate arrays into bridge edges and retain grouped tax counts without making per-parcel certified joins. Validate classification/county/year and ZIP direction ratio denominators at staging. Queries expose candidate/review status; no ownership/tax/eligibility promotion is automatic.

Evidence of need: D2 relations 6 CSVs; contracts/spatial/v1/relations.json..

## B. Mermaid ERD

Only canonical physical tables and real FKs are drawn. Dashed relationships are non-identifying FKs; solid relationships use an FK as child PK. Left 0..1 means nullable parent reference; parent-to-child cardinality is 0..many unless this FK is unique/PK or constrained by the same-dataset publication invariant. Snapshot JSON copies are intentional reproducibility payloads, not invented relational FKs.

```mermaid
erDiagram
    market_data_address_parcel_candidate {
        bigint id PK
        bigint match_id FK
        bigint parcel_feature_id FK
        integer position
    }
    market_data_address_parcel_match {
        bigint id PK
        bigint release_id FK
        bigint address_feature_id FK
        string literal_source_parcel_identifier
        string classification
        boolean property_specific_use_approved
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
    market_data_marketdataset {
        bigint id PK
        bigint source_id FK
        string code
        string payload_kind
    }
    market_data_parcel_tax_candidate_key {
        bigint id PK
        bigint group_id FK
        bigint tax_area_geography_id FK
        integer position
    }
    market_data_parcel_tax_group {
        bigint id PK
        bigint release_id FK
        bigint parcel_layer_id FK
        string county_fips
        string county_ordinal
        string tax_district_source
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
    market_data_tax_nomenclature {
        bigint id PK
        bigint release_id FK
        bigint tax_area_geography_id FK
        integer source_row_number
        smallint tax_year
        string nomenclature
    }
    market_data_zip_county_crosswalk {
        bigint id PK
        bigint release_id FK
        bigint postal_zip_geography_id FK
        bigint county_geography_id FK
        string direction
        smallint source_year
        smallint source_quarter
        decimal res_ratio
        decimal tot_ratio
    }
    market_data_address_parcel_match ||..o{ market_data_address_parcel_candidate : match_id
    market_data_spatial_feature ||..o{ market_data_address_parcel_candidate : parcel_feature_id
    market_data_datasetrelease ||..o{ market_data_address_parcel_match : release_id
    market_data_spatial_feature ||..o{ market_data_address_parcel_match : address_feature_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_parcel_tax_group ||..o{ market_data_parcel_tax_candidate_key : group_id
    market_data_geography ||..o{ market_data_parcel_tax_candidate_key : tax_area_geography_id
    market_data_datasetrelease ||..o{ market_data_parcel_tax_group : release_id
    market_data_spatial_layer ||..o{ market_data_parcel_tax_group : parcel_layer_id
    market_data_spatial_layer ||..o{ market_data_spatial_feature : layer_id
    market_data_datasetrelease ||..o{ market_data_spatial_layer : release_id
    market_data_dataartifact ||..o{ market_data_spatial_layer : artifact_id
    market_data_datasetrelease ||..o{ market_data_tax_nomenclature : release_id
    market_data_geography ||..o{ market_data_tax_nomenclature : tax_area_geography_id
    market_data_datasetrelease ||..o{ market_data_zip_county_crosswalk : release_id
    market_data_geography ||..o{ market_data_zip_county_crosswalk : postal_zip_geography_id
    market_data_geography ||..o{ market_data_zip_county_crosswalk : county_geography_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`market_data_address_parcel_candidate`](TABLE_REGISTRY.md#market-data-address-parcel-candidate) | Exploded JSON-array candidate edges; preserve all alternatives without selecting ownership. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_address_parcel_match`](TABLE_REGISTRY.md#market-data-address-parcel-match) | One recorded confidence outcome per address and relation release. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_dataartifact`](TABLE_REGISTRY.md#market-data-dataartifact) | Globally byte-deduplicated immutable public/source artifact and controlled storage key. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_parcel_tax_candidate_key`](TABLE_REGISTRY.md#market-data-parcel-tax-candidate-key) | Exploded native tax-key candidates linked only by verified tax-year/county/area/extension identity. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_parcel_tax_group`](TABLE_REGISTRY.md#market-data-parcel-tax-group) | Grouped district/vintage review result with represented parcel count, not per-property tax bill. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_spatial_feature`](TABLE_REGISTRY.md#market-data-spatial-feature) | Source-snapshot feature with native geometry and attributes; not a stable economic property. Owner:market_data | PROPOSED | R-shared |
| [`market_data_spatial_layer`](TABLE_REGISTRY.md#market-data-spatial-layer) | One immutable source layer per selected dataset release, not a unique-property population. Owner:market_data | PROPOSED | R-shared |
| [`market_data_tax_nomenclature`](TABLE_REGISTRY.md#market-data-tax-nomenclature) | Retained duplicate-native-key descriptions/page evidence without certifying applicability. Owner:market_data | PROPOSED | W-owninglifecycle |
| [`market_data_zip_county_crosswalk`](TABLE_REGISTRY.md#market-data-zip-county-crosswalk) | Direction-specific postal ZIP/county allocation ratios with native source period. Owner:market_data | PROPOSED | W-owninglifecycle |

## D. Relationships

- `market_data_address_parcel_candidate`: `match_id -> market_data_address_parcel_match.id` (required 1 parent; parent has 0..manychildren); `parcel_feature_id -> market_data_spatial_feature.id` (required 1 parent; parent has 0..manychildren).
- `market_data_address_parcel_match`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `address_feature_id -> market_data_spatial_feature.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_parcel_tax_candidate_key`: `group_id -> market_data_parcel_tax_group.id` (required 1 parent; parent has 0..manychildren); `tax_area_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_parcel_tax_group`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `parcel_layer_id -> market_data_spatial_layer.id` (required 1 parent; parent has 0..manychildren).
- `market_data_spatial_feature`: `layer_id -> market_data_spatial_layer.id` (required 1 parent; parent has 0..manychildren).
- `market_data_spatial_layer`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).
- `market_data_tax_nomenclature`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `tax_area_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_zip_county_crosswalk`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `postal_zip_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren); `county_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Resolve exact source snapshot IDs, explode candidate arrays into bridge edges and retain grouped tax counts without making per-parcel certified joins. Validate classification/county/year and ZIP direction ratio denominators at staging. Queries expose candidate/review status; no ownership/tax/eligibility promotion is automatic.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/address_parcel_matches.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/parcel_tax_candidates.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/zip_to_county.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/county_to_zip.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_nomenclature.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_rate_components_source_cells.csv (artifact-only; scalars already mapped)`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

Candidate does not mean verified property use; tax keys not automatically tax polygons; ZIP not ZCTA; groupedcountsnotperparceljoins.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
