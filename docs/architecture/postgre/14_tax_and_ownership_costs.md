# 14 - Taxable basis, ownership costs and authoritative rule evidence

Status: **PLANNED_APPLICATION**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Use source-native tax total/component series only as context. Private itemized tax bills require actual taxable basis, exemptions and aligned tax/assessment years; no LIR ASOF assumption or tax-map Rate zero used as adopted rate. Current tax/account/use rules are separate snapshot evidence and remain unresolved if no authority supplied.

Evidence of need: D2 tax 2025,insurance examples; audit F08-F11,F31..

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
    customer_property_cost {
        bigint id PK
        integer owner_user_id FK
        bigint property_id FK
        bigint unit_id FK
        bigint evidence_document_id FK
        string cost_code
        decimal amount
        decimal rate_percent
    }
    customer_property_unit {
        bigint id PK
        integer owner_user_id FK
        bigint property_id FK
        string unit_label
        string unit_type
        smallint bedrooms
    }
    customer_tax_profile {
        bigint id PK
        integer owner_user_id FK
        bigint jurisdiction_geography_id FK
        smallint tax_year
        string filing_status
        jsonb account_and_ownership_facts
    }
    market_data_coverage_policy {
        bigint id PK
        bigint release_id FK
        string code
        string version
        date effective_from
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
    simulation_revision {
        bigint id PK
        integer owner_user_id FK
        bigint scenario_id FK
        bigint coverage_policy_id FK
        date as_of
        integer horizon_months
        string input_schema_version
        string input_sha256
        datetime sealed_at
    }
    simulation_rule_evidence {
        bigint id PK
        integer owner_user_id FK
        bigint revision_id FK
        bigint jurisdiction_geography_id FK
        bigint private_document_id FK
        bigint public_artifact_id FK
        string rule_code
        string jurisdiction_label
        date effective_from
    }
    simulation_scenario {
        bigint id PK
        integer owner_user_id FK
        string name
        string scenario_type
        string state
    }
    auth_user ||..o{ customer_evidence_document : owner_user_id
    auth_user ||..o{ customer_property : owner_user_id
    auth_user ||..o{ customer_property_cost : owner_user_id
    customer_property ||..o{ customer_property_cost : property_id
    customer_property_unit o|..o{ customer_property_cost : unit_id
    customer_evidence_document o|..o{ customer_property_cost : evidence_document_id
    auth_user ||..o{ customer_property_unit : owner_user_id
    customer_property ||..o{ customer_property_unit : property_id
    auth_user ||..o{ customer_tax_profile : owner_user_id
    market_data_geography o|..o{ customer_tax_profile : jurisdiction_geography_id
    market_data_datasetrelease ||..o{ market_data_coverage_policy : release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_datasetrelease ||..o{ market_data_marketobservation : release_id
    market_data_marketseries ||..o{ market_data_marketobservation : series_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
    market_data_parcel_tax_group ||..o{ market_data_parcel_tax_candidate_key : group_id
    market_data_geography ||..o{ market_data_parcel_tax_candidate_key : tax_area_geography_id
    market_data_datasetrelease ||..o{ market_data_parcel_tax_group : release_id
    market_data_spatial_layer ||..o{ market_data_parcel_tax_group : parcel_layer_id
    market_data_datasetrelease ||..o{ market_data_spatial_layer : release_id
    market_data_dataartifact ||..o{ market_data_spatial_layer : artifact_id
    market_data_datasetrelease ||..o{ market_data_tax_nomenclature : release_id
    market_data_geography ||..o{ market_data_tax_nomenclature : tax_area_geography_id
    auth_user ||..o{ simulation_revision : owner_user_id
    simulation_scenario ||..o{ simulation_revision : scenario_id
    market_data_coverage_policy o|..o{ simulation_revision : coverage_policy_id
    auth_user ||..o{ simulation_rule_evidence : owner_user_id
    simulation_revision ||..o{ simulation_rule_evidence : revision_id
    market_data_geography o|..o{ simulation_rule_evidence : jurisdiction_geography_id
    customer_evidence_document o|..o{ simulation_rule_evidence : private_document_id
    market_data_dataartifact o|..o{ simulation_rule_evidence : public_artifact_id
    auth_user ||..o{ simulation_scenario : owner_user_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`auth_user`](TABLE_REGISTRY.md#auth-user) | Existing login identity and credential hash; retain configured default auth.User. Owner:django_framework | FRAMEWORK_EXPECTED | R-shared |
| [`customer_evidence_document`](TABLE_REGISTRY.md#customer-evidence-document) | Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact. Owner:customer | PROPOSED | R-shared |
| [`customer_property`](TABLE_REGISTRY.md#customer-property) | Private user subject/comparable property, including manually supplied out-of-state location. Owner:customer | PROPOSED | R-shared |
| [`customer_property_cost`](TABLE_REGISTRY.md#customer-property-cost) | Itemized tax/insurance/HOA/maintenance/capex/utilities/transaction/operating cost evidence or editable assumption. Owner:customer | PROPOSED | W-owninglifecycle |
| [`customer_property_unit`](TABLE_REGISTRY.md#customer-property-unit) | Individual room/ADU/rental unit within a user subject property, not a parcel subdivision. Owner:customer | PROPOSED | FK endpoint context only |
| [`customer_tax_profile`](TABLE_REGISTRY.md#customer-tax-profile) | User-specific year/account/ownership tax facts; no embedded claim of current tax law. Owner:customer | PROPOSED | W-owninglifecycle |
| [`market_data_coverage_policy`](TABLE_REGISTRY.md#market-data-coverage-policy) | Versioned customer-display/coverage policy with immutable evidence. Owner:market_data | PROPOSED | FK endpoint context only |
| [`market_data_dataartifact`](TABLE_REGISTRY.md#market-data-dataartifact) | Globally byte-deduplicated immutable public/source artifact and controlled storage key. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketmetric`](TABLE_REGISTRY.md#market-data-marketmetric) | One explicit observed measurement definition/unit/type. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketobservation`](TABLE_REGISTRY.md#market-data-marketobservation) | Exact finite scalar value for one release/series/date; absent observation is not 0. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_marketseries`](TABLE_REGISTRY.md#market-data-marketseries) | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_parcel_tax_candidate_key`](TABLE_REGISTRY.md#market-data-parcel-tax-candidate-key) | Exploded native tax-key candidates linked only by verified tax-year/county/area/extension identity. Owner:market_data | PROPOSED | R-shared |
| [`market_data_parcel_tax_group`](TABLE_REGISTRY.md#market-data-parcel-tax-group) | Grouped district/vintage review result with represented parcel count, not per-property tax bill. Owner:market_data | PROPOSED | R-shared |
| [`market_data_spatial_layer`](TABLE_REGISTRY.md#market-data-spatial-layer) | One immutable source layer per selected dataset release, not a unique-property population. Owner:market_data | PROPOSED | FK endpoint context only |
| [`market_data_tax_nomenclature`](TABLE_REGISTRY.md#market-data-tax-nomenclature) | Retained duplicate-native-key descriptions/page evidence without certifying applicability. Owner:market_data | PROPOSED | R-shared |
| [`simulation_revision`](TABLE_REGISTRY.md#simulation-revision) | Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen. Owner:simulation | PROPOSED | FK endpoint context only |
| [`simulation_rule_evidence`](TABLE_REGISTRY.md#simulation-rule-evidence) | Snapshot-specific authoritative/documented rules/permissions evidence and unresolved status. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_scenario`](TABLE_REGISTRY.md#simulation-scenario) | Owner saved/copyable decision container; real profile never mutated by simulation. Owner:simulation | PROPOSED | FK endpoint context only |

## D. Relationships

- `customer_evidence_document`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_property`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_property_cost`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `property_id -> customer_property.id` (required 1 parent; parent has 0..manychildren); `unit_id -> customer_property_unit.id` (nullable 0..1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_property_unit`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `property_id -> customer_property.id` (required 1 parent; parent has 0..manychildren).
- `customer_tax_profile`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `jurisdiction_geography_id -> market_data_geography.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_coverage_policy`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketobservation`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketseries`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `metric_id -> market_data_marketmetric.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_parcel_tax_candidate_key`: `group_id -> market_data_parcel_tax_group.id` (required 1 parent; parent has 0..manychildren); `tax_area_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `market_data_parcel_tax_group`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `parcel_layer_id -> market_data_spatial_layer.id` (required 1 parent; parent has 0..manychildren).
- `market_data_spatial_layer`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `artifact_id -> market_data_dataartifact.id` (required 1 parent; parent has 0..manychildren).
- `market_data_tax_nomenclature`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `tax_area_geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `simulation_revision`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `scenario_id -> simulation_scenario.id` (required 1 parent; parent has 0..manychildren); `coverage_policy_id -> market_data_coverage_policy.id` (nullable 0..1 parent; parent has 0..manychildren).
- `simulation_rule_evidence`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `revision_id -> simulation_revision.id` (required 1 parent; parent has 0..manychildren); `jurisdiction_geography_id -> market_data_geography.id` (nullable 0..1 parent; parent has 0..manychildren); `private_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren); `public_artifact_id -> market_data_dataartifact.id` (nullable 0..1 parent; parent has 0..manychildren).
- `simulation_scenario`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Use source-native tax total/component series only as context. Private itemized tax bills require actual taxable basis, exemptions and aligned tax/assessment years; no LIR ASOF assumption or tax-map Rate zero used as adopted rate. Current tax/account/use rules are separate snapshot evidence and remain unresolved if no authority supplied.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_area_rates_2025.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_components_2025.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/insurance_hypothetical_2025.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_nomenclature.csv`.
- `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/parcel_tax_candidates.csv`.
- `Actual user property tax/assessment/exemption and insurer/HOA/cost records required`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

Currentlaw, exact assessments/exemptions and reviewed property joins remain unresolved. Rate PDF exists; tax map Rate zeros are placeholders.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
