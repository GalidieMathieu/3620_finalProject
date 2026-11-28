# 17 - Deferred specialist products and named business/deal evidence

Status: **DEFERRED_RESEARCH_DESIGN**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Advanced research views accept only identified named product/deal facts and verified source documents. Business cashflows remain private dated evidence, with owner work/capital/lease/exit conditions. No generic investment average, product payoff or legal assumption is fabricated from unrelated housing benchmarks.

Evidence of need: Audit F24,F26-F28 only expanded research; originalPDFexcludesstockpicking..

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
    customer_business_case {
        bigint id PK
        integer owner_user_id FK
        bigint evidence_document_id FK
        string name
        string business_kind
        string currency
    }
    customer_business_cashflow {
        bigint id PK
        integer owner_user_id FK
        bigint business_case_id FK
        bigint evidence_document_id FK
        date period_start
        date period_end
        string line_code
    }
    customer_evidence_document {
        bigint id PK
        integer owner_user_id FK
        string private_storage_key
        string sha256
        string content_type
    }
    customer_product_quote {
        bigint id PK
        integer owner_user_id FK
        bigint instrument_id FK
        bigint evidence_document_id FK
        decimal rate_percent
        string rate_convention
        string quote_kind
        decimal loan_principal
        integer loan_term_months
    }
    market_data_coverage_policy {
        bigint id PK
        bigint release_id FK
        string code
        string version
        date effective_from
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
    market_data_instrument {
        bigint id PK
        bigint source_dataset_id FK
        string namespace
        string external_code
        string name
    }
    market_data_instrument_series {
        bigint series_id PK, FK
        bigint instrument_id FK
        string return_basis
        string currency
        string distribution_treatment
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
    simulation_result {
        bigint id PK
        integer owner_user_id FK
        bigint run_id FK
        string metric_code
        integer period_index
        decimal value
        string value_state
        string result_kind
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
    simulation_run {
        bigint id PK
        integer owner_user_id FK
        bigint revision_id FK
        string engine_version
        string configuration_sha256
        string status
    }
    simulation_scenario {
        bigint id PK
        integer owner_user_id FK
        string name
        string scenario_type
        string state
    }
    auth_user ||..o{ customer_business_case : owner_user_id
    customer_evidence_document o|..o{ customer_business_case : evidence_document_id
    auth_user ||..o{ customer_business_cashflow : owner_user_id
    customer_business_case ||..o{ customer_business_cashflow : business_case_id
    customer_evidence_document o|..o{ customer_business_cashflow : evidence_document_id
    auth_user ||..o{ customer_evidence_document : owner_user_id
    auth_user ||..o{ customer_product_quote : owner_user_id
    market_data_instrument o|..o{ customer_product_quote : instrument_id
    customer_evidence_document o|..o{ customer_product_quote : evidence_document_id
    market_data_datasetrelease ||..o{ market_data_coverage_policy : release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_marketdataset o|..o{ market_data_instrument : source_dataset_id
    market_data_marketseries ||--o| market_data_instrument_series : series_id
    market_data_instrument ||..o{ market_data_instrument_series : instrument_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
    auth_user ||..o{ simulation_result : owner_user_id
    simulation_run ||..o{ simulation_result : run_id
    auth_user ||..o{ simulation_revision : owner_user_id
    simulation_scenario ||..o{ simulation_revision : scenario_id
    market_data_coverage_policy o|..o{ simulation_revision : coverage_policy_id
    auth_user ||..o{ simulation_run : owner_user_id
    simulation_revision ||..o{ simulation_run : revision_id
    auth_user ||..o{ simulation_scenario : owner_user_id
```

## C. Table descriptions

| Canonical table | Responsibility / canonical owner | Status | Use in this view |
| --- | --- | --- | --- |
| [`auth_user`](TABLE_REGISTRY.md#auth-user) | Existing login identity and credential hash; retain configured default auth.User. Owner:django_framework | FRAMEWORK_EXPECTED | R-shared |
| [`customer_business_case`](TABLE_REGISTRY.md#customer-business-case) | Deferred private named-business/product deal facts, no representative return benchmark. Owner:customer | PROPOSED_DEFERRED | W-owninglifecycle |
| [`customer_business_cashflow`](TABLE_REGISTRY.md#customer-business-cashflow) | Dated actual/user-documented business revenue/expense/capex lines, separate from scenario results. Owner:customer | PROPOSED_DEFERRED | W-owninglifecycle |
| [`customer_evidence_document`](TABLE_REGISTRY.md#customer-evidence-document) | Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact. Owner:customer | PROPOSED | R-shared |
| [`customer_product_quote`](TABLE_REGISTRY.md#customer-product-quote) | Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark. Owner:customer | PROPOSED | W-owninglifecycle |
| [`market_data_coverage_policy`](TABLE_REGISTRY.md#market-data-coverage-policy) | Versioned customer-display/coverage policy with immutable evidence. Owner:market_data | PROPOSED | FK endpoint context only |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_instrument`](TABLE_REGISTRY.md#market-data-instrument) | Source-identified investment/cash/security reference; no fabricated prices or recommendations. Owner:market_data | PROPOSED_DEFERRED | R-shared |
| [`market_data_instrument_series`](TABLE_REGISTRY.md#market-data-instrument-series) | Explicit instrument-to-existing series attachment and return-definition metadata. Owner:market_data | PROPOSED_DEFERRED | R-shared |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketmetric`](TABLE_REGISTRY.md#market-data-marketmetric) | One explicit observed measurement definition/unit/type. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketseries`](TABLE_REGISTRY.md#market-data-marketseries) | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`simulation_result`](TABLE_REGISTRY.md#simulation-result) | Typed monthly/summary derived outcome cells, never original MarketObservation. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_revision`](TABLE_REGISTRY.md#simulation-revision) | Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_run`](TABLE_REGISTRY.md#simulation-run) | Calculation attempt with engine/conventions/version/seed, not market import. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_scenario`](TABLE_REGISTRY.md#simulation-scenario) | Owner saved/copyable decision container; real profile never mutated by simulation. Owner:simulation | PROPOSED | W-owninglifecycle |

## D. Relationships

- `customer_business_case`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_business_cashflow`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `business_case_id -> customer_business_case.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_evidence_document`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_product_quote`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `instrument_id -> market_data_instrument.id` (nullable 0..1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_coverage_policy`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_instrument`: `source_dataset_id -> market_data_marketdataset.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_instrument_series`: `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..1 child); `instrument_id -> market_data_instrument.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketseries`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `metric_id -> market_data_marketmetric.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `simulation_result`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `run_id -> simulation_run.id` (required 1 parent; parent has 0..manychildren).
- `simulation_revision`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `scenario_id -> simulation_scenario.id` (required 1 parent; parent has 0..manychildren); `coverage_policy_id -> market_data_coverage_policy.id` (nullable 0..1 parent; parent has 0..manychildren).
- `simulation_run`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `revision_id -> simulation_revision.id` (required 1 parent; parent has 0..manychildren).
- `simulation_scenario`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Advanced research views accept only identified named product/deal facts and verified source documents. Business cashflows remain private dated evidence, with owner work/capital/lease/exit conditions. No generic investment average, product payoff or legal assumption is fabricated from unrelated housing benchmarks.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `User actual product/deal financial and contract evidence only`.
- `No held public specialist-asset or representative business financial dataset`.
- `Prior auditF24,F26-F28is research scope; no investmentrecommendation feature`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

No representative business/derivative/private as set dataset or recommendation feature. Only named verified product/deal input scaffolding proposed.

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
