# F26 - Individual equities, dividends, sectors, gold, commodities and crypto

Status: **ADVANCED_RESEARCH_INPUT_DESIGN_ONLY**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. This research scenario is not automatically a committedV 1 feature. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Asset-specific analysis unsupported by local observations; scenario assumptions alone are not asset history.

Evidence of need: audit_outputs/northstar_data_audit/20261112T060535441038Z/05_FEATURE_BY_FEATURE_DATA_SUFFICIENCY.md; prior user 32 scenario research request.

Previous data-only verdict: `PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING`. This architecture does not upgrade data availability or validate calculations. Gaps: `G05|G06|G16|G19`.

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
    customer_account_balance {
        bigint id PK
        integer owner_user_id FK
        bigint account_id FK
        bigint evidence_document_id FK
        date balance_on
        decimal amount
        string valuation_basis
    }
    customer_evidence_document {
        bigint id PK
        integer owner_user_id FK
        string private_storage_key
        string sha256
        string content_type
    }
    customer_expense {
        bigint id PK
        integer owner_user_id FK
        string label
        string category_code
        decimal amount
    }
    customer_financial_account {
        bigint id PK
        integer owner_user_id FK
        string name
        string account_kind
        string currency
    }
    customer_goal {
        bigint id PK
        integer owner_user_id FK
        string name
        string goal_kind
        decimal target_amount
    }
    customer_goal_allocation {
        bigint id PK
        integer owner_user_id FK
        bigint goal_id FK
        bigint account_id FK
        decimal monthly_amount
        date effective_from
        date effective_to
    }
    customer_income_stream {
        bigint id PK
        integer owner_user_id FK
        string label
        decimal amount
        string currency
    }
    customer_liability_terms {
        bigint account_id PK, FK
        integer owner_user_id FK
        bigint evidence_document_id FK
        decimal apr_percent
        string interest_convention
        decimal required_payment
    }
    customer_position {
        bigint id PK
        integer owner_user_id FK
        bigint account_id FK
        bigint instrument_id FK
        bigint evidence_document_id FK
        date as_of
        decimal quantity
        decimal cost_basis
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
    customer_profile {
        integer owner_user_id PK, FK
        bigint location_geography_id FK
        string preferred_name
        string base_currency
        string timezone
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
    simulation_market_input {
        bigint id PK
        integer owner_user_id FK
        bigint revision_id FK
        bigint release_id FK
        bigint series_id FK
        string input_key
        date start_on
        date end_on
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
    auth_user ||..o{ customer_account_balance : owner_user_id
    customer_financial_account ||..o{ customer_account_balance : account_id
    customer_evidence_document o|..o{ customer_account_balance : evidence_document_id
    auth_user ||..o{ customer_evidence_document : owner_user_id
    auth_user ||..o{ customer_expense : owner_user_id
    auth_user ||..o{ customer_financial_account : owner_user_id
    auth_user ||..o{ customer_goal : owner_user_id
    auth_user ||..o{ customer_goal_allocation : owner_user_id
    customer_goal ||..o{ customer_goal_allocation : goal_id
    customer_financial_account ||..o{ customer_goal_allocation : account_id
    auth_user ||..o{ customer_income_stream : owner_user_id
    customer_financial_account ||--o| customer_liability_terms : account_id
    auth_user ||..o{ customer_liability_terms : owner_user_id
    customer_evidence_document o|..o{ customer_liability_terms : evidence_document_id
    auth_user ||..o{ customer_position : owner_user_id
    customer_financial_account ||..o{ customer_position : account_id
    market_data_instrument ||..o{ customer_position : instrument_id
    customer_evidence_document o|..o{ customer_position : evidence_document_id
    auth_user ||..o{ customer_product_quote : owner_user_id
    market_data_instrument o|..o{ customer_product_quote : instrument_id
    customer_evidence_document o|..o{ customer_product_quote : evidence_document_id
    auth_user ||--o| customer_profile : owner_user_id
    market_data_geography o|..o{ customer_profile : location_geography_id
    auth_user ||..o{ customer_tax_profile : owner_user_id
    market_data_geography o|..o{ customer_tax_profile : jurisdiction_geography_id
    market_data_datasetrelease ||..o{ market_data_coverage_policy : release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_marketdataset o|..o{ market_data_instrument : source_dataset_id
    market_data_marketseries ||--o| market_data_instrument_series : series_id
    market_data_instrument ||..o{ market_data_instrument_series : instrument_id
    market_data_datasource ||..o{ market_data_marketdataset : source_id
    market_data_marketdataset ||..o{ market_data_marketseries : dataset_id
    market_data_marketmetric ||..o{ market_data_marketseries : metric_id
    market_data_geography ||..o{ market_data_marketseries : geography_id
    auth_user ||..o{ simulation_market_input : owner_user_id
    simulation_revision ||..o{ simulation_market_input : revision_id
    market_data_datasetrelease ||..o{ simulation_market_input : release_id
    market_data_marketseries ||..o{ simulation_market_input : series_id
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
| [`customer_account_balance`](TABLE_REGISTRY.md#customer-account-balance) | Dated owner-entered account balance snapshots; no fabricated price marks. Owner:customer | PROPOSED | R-shared |
| [`customer_evidence_document`](TABLE_REGISTRY.md#customer-evidence-document) | Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact. Owner:customer | PROPOSED | FK endpoint context only |
| [`customer_expense`](TABLE_REGISTRY.md#customer-expense) | Recurring living expenses, existing residence rent and dated upcoming expenses. Owner:customer | PROPOSED | R-shared |
| [`customer_financial_account`](TABLE_REGISTRY.md#customer-financial-account) | Normalized cash/savings/investment/retirement/property/debt account identity. Owner:customer | PROPOSED | R-shared |
| [`customer_goal`](TABLE_REGISTRY.md#customer-goal) | Goal targets and reserve/down-payment/retirement/savings priorities. Owner:customer | PROPOSED | R-shared |
| [`customer_goal_allocation`](TABLE_REGISTRY.md#customer-goal-allocation) | Explicit planned recurring amount from an account to a goal; owner-matched bridge. Owner:customer | PROPOSED | R-shared |
| [`customer_income_stream`](TABLE_REGISTRY.md#customer-income-stream) | Recurring or one-off income schedules independent of scenario assumptions. Owner:customer | PROPOSED | R-shared |
| [`customer_liability_terms`](TABLE_REGISTRY.md#customer-liability-terms) | One currently recorded loan/debt term set per liability account; historical runs freeze copies. Owner:customer | PROPOSED | R-shared |
| [`customer_position`](TABLE_REGISTRY.md#customer-position) | Dated holdings within an owner account; no portfolio recommendation engine. Owner:customer | PROPOSED | R-shared |
| [`customer_product_quote`](TABLE_REGISTRY.md#customer-product-quote) | Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark. Owner:customer | PROPOSED | R-shared |
| [`customer_profile`](TABLE_REGISTRY.md#customer-profile) | One private onboarding/baseline preference record per existing auth user. Owner:customer | PROPOSED | R-shared |
| [`customer_tax_profile`](TABLE_REGISTRY.md#customer-tax-profile) | User-specific year/account/ownership tax facts; no embedded claim of current tax law. Owner:customer | PROPOSED | R-shared |
| [`market_data_coverage_policy`](TABLE_REGISTRY.md#market-data-coverage-policy) | Versioned customer-display/coverage policy with immutable evidence. Owner:market_data | PROPOSED | FK endpoint context only |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_instrument`](TABLE_REGISTRY.md#market-data-instrument) | Source-identified investment/cash/security reference; no fabricated prices or recommendations. Owner:market_data | PROPOSED_DEFERRED | R-shared |
| [`market_data_instrument_series`](TABLE_REGISTRY.md#market-data-instrument-series) | Explicit instrument-to-existing series attachment and return-definition metadata. Owner:market_data | PROPOSED_DEFERRED | R-shared |
| [`market_data_marketdataset`](TABLE_REGISTRY.md#market-data-marketdataset) | One provider product and configured scope, not a file or entire workflow. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketmetric`](TABLE_REGISTRY.md#market-data-marketmetric) | One explicit observed measurement definition/unit/type. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_marketseries`](TABLE_REGISTRY.md#market-data-marketseries) | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. Owner:market_data | EXISTING_B2 | R-shared |
| [`simulation_market_input`](TABLE_REGISTRY.md#simulation-market-input) | Pin exact immutable release+series/date selector used by one snapshot input. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_result`](TABLE_REGISTRY.md#simulation-result) | Typed monthly/summary derived outcome cells, never original MarketObservation. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_revision`](TABLE_REGISTRY.md#simulation-revision) | Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_run`](TABLE_REGISTRY.md#simulation-run) | Calculation attempt with engine/conventions/version/seed, not market import. Owner:simulation | PROPOSED | W-owninglifecycle |
| [`simulation_scenario`](TABLE_REGISTRY.md#simulation-scenario) | Owner saved/copyable decision container; real profile never mutated by simulation. Owner:simulation | PROPOSED | W-owninglifecycle |

## D. Relationships

- `customer_account_balance`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_evidence_document`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_expense`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_financial_account`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_goal`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_goal_allocation`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `goal_id -> customer_goal.id` (required 1 parent; parent has 0..manychildren); `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..manychildren).
- `customer_income_stream`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_liability_terms`: `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..1 child); `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_position`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..manychildren); `instrument_id -> market_data_instrument.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_product_quote`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `instrument_id -> market_data_instrument.id` (nullable 0..1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_profile`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..1 child); `location_geography_id -> market_data_geography.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_tax_profile`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `jurisdiction_geography_id -> market_data_geography.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_coverage_policy`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_instrument`: `source_dataset_id -> market_data_marketdataset.id` (nullable 0..1 parent; parent has 0..manychildren).
- `market_data_instrument_series`: `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..1 child); `instrument_id -> market_data_instrument.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketdataset`: `source_id -> market_data_datasource.id` (required 1 parent; parent has 0..manychildren).
- `market_data_marketseries`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren); `metric_id -> market_data_marketmetric.id` (required 1 parent; parent has 0..manychildren); `geography_id -> market_data_geography.id` (required 1 parent; parent has 0..manychildren).
- `simulation_market_input`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `revision_id -> simulation_revision.id` (required 1 parent; parent has 0..manychildren); `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren); `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..manychildren).
- `simulation_result`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `run_id -> simulation_run.id` (required 1 parent; parent has 0..manychildren).
- `simulation_revision`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `scenario_id -> simulation_scenario.id` (required 1 parent; parent has 0..manychildren); `coverage_policy_id -> market_data_coverage_policy.id` (nullable 0..1 parent; parent has 0..manychildren).
- `simulation_run`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `revision_id -> simulation_revision.id` (required 1 parent; parent has 0..manychildren).
- `simulation_scenario`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).

Every reference to a private parent additionally enforces equalowner_user_id with a composite FK; private parent IDs cannot be substituted across users. Source namespace/vintage matches require documented rules, not similar labels. A user-selected property is distinct from source parcels/addresses; candidate bridges remain reviewable evidence.

## E. Application usage

Create scenario and immutable revision in one transaction; validate typed snapshot JSON and every market/rule association, pin exact release/series/date and coverage policy, then seal. Runs use explicit engine/conventions/config/hash and optional reviewed random seed. Results are derived private cells. Edits create new revisions, retries new runs; comparison compatibility checked before display; real profile untouched. Select explicit instrument/shareclass, validated price/return/yield definition and dated currency/fees. Pin observed total-return history only when an actual suitable dataset exists. Otherwise use documented actual product quotes or clearly editable future assumptions. CPI/mortgage rates/HPI are never securities returns; no stock picking. Advanced research views accept only identified named product/deal facts and verified source documents. Business cashflows remain private dated evidence, with owner work/capital/lease/exit conditions. No generic investment average, product payoff or legal assumption is fabricated from unrelated housing benchmarks.

No Django service/API is implemented here. Public release/series IDs are pinned when used; future services cannot fetch providers or read CSVs in calculation requests. Permissions and private owner enforcement apply to reads,writes,exports anddeletes.

## F. Data sources and column mapping

- `market_import_drop/manifest.json`.
- `contracts/v1/observations.columns.txt`.
- `User saved input snapshots/assumptions; engine results not observations`.
- `No suitable local total-return/yield/security histories found in audited collections`.
- `User actual chosen product/fee/liquidity/holding facts`.
- `data/prepared/fred_cpiaucsl.csv (price-level context only)`.
- `User actual product/deal financial and contract evidence only`.
- `No held public specialist-asset or representative business financial dataset`.
- `Prior auditF24,F26-F28is research scope; no investmentrecommendation feature`.

See [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) for each physical product path, native units, naturalkey, transform/dedup/provenance and current import eligibility. Public datasets do not populate private income/quotes/terms/permissions; those require actual user facts. Locally saved URLs are not live-source verification.

| Individual input requirement | Origin / essential? | Persistent destination or explicit missing-data handling |
| --- | --- | --- |
| Chosen funds/assets, weights, rebalancing convention and base currency | USER_PROVIDED /essential | market_data_instrument +customer_position/product_quote ->revision.investment_snapshot |
| Chosen equity/sector/gold/commodity/crypto adjusted price or total-return series with distributions definition | MISSING_OBSERVATION /essential | future verifiedinstrument_series +MarketObservation pinnedbysimulation_market_input; absent data not inserted |
| Asset distributions, corporate actions and reinvestment treatment when reconstructing total return | MISSING_OBSERVATION /essential | future verifiedinstrument_series +MarketObservation pinnedbysimulation_market_input; absent data not inserted |
| Product expense ratios, transaction/management/custody fees | USER_PROVIDED /essential | customer_product_quote +private evidence; costfees inproperty_cost; revision investment/property snapshots |
| Starting asset balances and asset/account identity | USER_PROVIDED /essential | customer_financial_account/account_balance ->revision.household_snapshot |
| Contribution amounts, growth schedule, employer match and limits supplied separately | USER_PROVIDED /essential | customer_goal/goal_allocation ->revision.household_snapshot |
| Product liquidity, withdrawal/early-sale restrictions, lockups and maturity dates | USER_PROVIDED /essential | customer_product_quote +private evidence; costfees inproperty_cost; revision investment/property snapshots |
| Account types, household tax status, ownership structure and jurisdiction | USER_PROVIDED /essential | customer_tax_profile /typed private facts inrevision.household_snapshot +rule_evidence |
| Comparison start date, time horizon, cash-flow timing and common currency | USER_PROVIDED /essential | simulation_revision.as_of,horizon_months,base_currency |
| Historical CPI-U index at exactly matching calendar months | VERIFIED_LOCAL_DATA /essential | MarketSeries/Metric/Geography/Release/Observation ->simulation_market_input; exact scope and native unit retained |
| Editable future asset return, reinvestment and correlation assumptions | EDITABLE_ASSUMPTION /essential | simulation_revision.assumptions +input_provenance (explicit editable,not observed) |
| Relevant asset/property shocks, drawdowns, leverage, liquidity, loss frequency and exit frictions | MISSING_OBSERVATION /optional | Missing/source-specific measurement: future valid MarketSeries/HousingSegment if real data acquired; or actual private quote documented in revision; never create fake observation |

Private inputs required: Chosen funds/assets, weights, rebalancing convention and base currency; Product expense ratios, transaction/management/custody fees; Starting asset balances and asset/account identity; Contribution amounts, growth schedule, employer match and limits supplied separately; Product liquidity, withdrawal/early-sale restrictions, lockups and maturity dates; Account types, household tax status, ownership structure and jurisdiction; Comparison start date, time horizon, cash-flow timing and common currency.

Explicit assumptions: Editable future asset return, reinvestment and correlation assumptions.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

Chosen equity/sector/gold/commodity/crypto adjusted price or total-return series with distributions definition; Asset distributions, corporate actions and reinvestment treatment when reconstructing total return

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
