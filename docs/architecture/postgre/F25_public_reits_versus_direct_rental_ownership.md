# F25 - Public REITs versus direct rental ownership

Status: **NEAR_TERM_INPUT_DESIGN_ONLY**. Design only; no models/tables/imports were created. One database, shared canonical public-schema names. This research scenario is not automatically a committedV 1 feature. All exact table/column/type/default/constraint definitions are in [TABLE_REGISTRY.md](TABLE_REGISTRY.md).

## A. Feature purpose

Direct-rental illustration possible; REIT total-return comparison unsupported.

Evidence of need: audit_outputs/northstar_data_audit/20261112T060535441038Z/05_FEATURE_BY_FEATURE_DATA_SUFFICIENCY.md; prior user 32 scenario research request.

Previous data-only verdict: `PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING`. This architecture does not upgrade data availability or validate calculations. Gaps: `G01|G02|G06`.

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
    customer_property {
        bigint id PK
        integer owner_user_id FK
        string property_type_code
        string bedroom_definition
        smallint bedrooms_min
        smallint bedrooms_max
    }
    customer_property_quote {
        bigint id PK
        integer owner_user_id FK
        bigint property_id FK
        bigint unit_id FK
        bigint evidence_document_id FK
        string quote_kind
        decimal amount
        string currency
        string rent_definition
    }
    customer_property_unit {
        bigint id PK
        integer owner_user_id FK
        bigint property_id FK
        string unit_label
        string unit_type
        smallint bedrooms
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
    market_data_housing_segment {
        bigint series_id PK, FK
        string property_type_code
        string bedroom_definition
        smallint bedrooms_min
        smallint bedrooms_max
        string rent_measurement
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
    auth_user ||..o{ customer_property : owner_user_id
    auth_user ||..o{ customer_property_quote : owner_user_id
    customer_property ||..o{ customer_property_quote : property_id
    customer_property_unit o|..o{ customer_property_quote : unit_id
    customer_evidence_document o|..o{ customer_property_quote : evidence_document_id
    auth_user ||..o{ customer_property_unit : owner_user_id
    customer_property ||..o{ customer_property_unit : property_id
    market_data_datasetrelease ||..o{ market_data_coverage_policy : release_id
    market_data_marketdataset ||..o{ market_data_datasetrelease : dataset_id
    market_data_marketseries ||--o| market_data_housing_segment : series_id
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
| [`customer_income_stream`](TABLE_REGISTRY.md#customer-income-stream) | Recurring or one-off income schedules independent of scenario assumptions. Owner:customer | PROPOSED | R-shared |
| [`customer_liability_terms`](TABLE_REGISTRY.md#customer-liability-terms) | One currently recorded loan/debt term set per liability account; historical runs freeze copies. Owner:customer | PROPOSED | R-shared |
| [`customer_position`](TABLE_REGISTRY.md#customer-position) | Dated holdings within an owner account; no portfolio recommendation engine. Owner:customer | PROPOSED | R-shared |
| [`customer_product_quote`](TABLE_REGISTRY.md#customer-product-quote) | Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark. Owner:customer | PROPOSED | R-shared |
| [`customer_profile`](TABLE_REGISTRY.md#customer-profile) | One private onboarding/baseline preference record per existing auth user. Owner:customer | PROPOSED | R-shared |
| [`customer_property`](TABLE_REGISTRY.md#customer-property) | Private user subject/comparable property, including manually supplied out-of-state location. Owner:customer | PROPOSED | R-shared |
| [`customer_property_quote`](TABLE_REGISTRY.md#customer-property-quote) | Actual purchase/rent/room/ADU/unit quote or executed contract amount with date and definition. Owner:customer | PROPOSED | R-shared |
| [`customer_property_unit`](TABLE_REGISTRY.md#customer-property-unit) | Individual room/ADU/rental unit within a user subject property, not a parcel subdivision. Owner:customer | PROPOSED | R-shared |
| [`market_data_coverage_policy`](TABLE_REGISTRY.md#market-data-coverage-policy) | Versioned customer-display/coverage policy with immutable evidence. Owner:market_data | PROPOSED | FK endpoint context only |
| [`market_data_datasetrelease`](TABLE_REGISTRY.md#market-data-datasetrelease) | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. Owner:market_data | EXISTING_B2 | R-shared |
| [`market_data_datasource`](TABLE_REGISTRY.md#market-data-datasource) | Stable provider/source identity and attribution URLs. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_geography`](TABLE_REGISTRY.md#market-data-geography) | Source-native geographic identity, level and boundary version. Owner:market_data | EXISTING_B2 | FK endpoint context only |
| [`market_data_housing_segment`](TABLE_REGISTRY.md#market-data-housing-segment) | Typed query projection of a source series segment; cannot create segmentation absent from source. Owner:market_data | PROPOSED | R-shared |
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
- `customer_income_stream`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_liability_terms`: `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..1 child); `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_position`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `account_id -> customer_financial_account.id` (required 1 parent; parent has 0..manychildren); `instrument_id -> market_data_instrument.id` (required 1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_product_quote`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `instrument_id -> market_data_instrument.id` (nullable 0..1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_profile`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..1 child); `location_geography_id -> market_data_geography.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_property`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren).
- `customer_property_quote`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `property_id -> customer_property.id` (required 1 parent; parent has 0..manychildren); `unit_id -> customer_property_unit.id` (nullable 0..1 parent; parent has 0..manychildren); `evidence_document_id -> customer_evidence_document.id` (nullable 0..1 parent; parent has 0..manychildren).
- `customer_property_unit`: `owner_user_id -> auth_user.id` (required 1 parent; parent has 0..manychildren); `property_id -> customer_property.id` (required 1 parent; parent has 0..manychildren).
- `market_data_coverage_policy`: `release_id -> market_data_datasetrelease.id` (required 1 parent; parent has 0..manychildren).
- `market_data_datasetrelease`: `dataset_id -> market_data_marketdataset.id` (required 1 parent; parent has 0..manychildren).
- `market_data_housing_segment`: `series_id -> market_data_marketseries.id` (required 1 parent; parent has 0..1 child).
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
| Dividend/coupon-reinvested investable asset/benchmark total-return histories with splits, dates, currency and survivorship definition | MISSING_OBSERVATION /essential | future verifiedinstrument_series +MarketObservation pinnedbysimulation_market_input; absent data not inserted |
| Asset distributions, corporate actions and reinvestment treatment when reconstructing total return | MISSING_OBSERVATION /essential | future verifiedinstrument_series +MarketObservation pinnedbysimulation_market_input; absent data not inserted |
| Product expense ratios, transaction/management/custody fees | USER_PROVIDED /essential | customer_product_quote +private evidence; costfees inproperty_cost; revision investment/property snapshots |
| Starting asset balances and asset/account identity | USER_PROVIDED /essential | customer_financial_account/account_balance ->revision.household_snapshot |
| Named property asking/offer/purchase amount and location | USER_PROVIDED /essential | customer_property/property_unit +property_quote ->revision.property_snapshot |
| Subject and comparable housing type, exact bedrooms, bathrooms, floor area and condition | USER_PROVIDED /essential | customer_property/property_unit +property_quote ->revision.property_snapshot |
| Actual comparable rental quote or signed lease matched to subject location/type/exact bedrooms/date | USER_PROVIDED /essential | customer_property_quote(kind,amount,period,definition,dates)+evidence ->revision.property_snapshot |
| Observed comparable rent joint location ? exact housing type ? exact bedroom count ? current time | MISSING_OBSERVATION /essential | Missing/source-specific measurement: future valid MarketSeries/HousingSegment if real data acquired; or actual private quote documented in revision; never create fake observation |
| Property-specific loan amount, lender rate, points and repayment term | USER_PROVIDED /essential | customer_product_quote +private evidence; costfees inproperty_cost; revision investment/property snapshots |
| Available down payment and other cash requirements | USER_PROVIDED /essential | Missing/source-specific measurement: future valid MarketSeries/HousingSegment if real data acquired; or actual private quote documented in revision; never create fake observation |
| Actual property bill, taxable/assessed base, exemptions and tax/assessment year | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Reviewed parcel/tax-area link with tax year, assessment year, taxable basis and exemptions | MISSING_OBSERVATION /essential | market_data_parcel_tax_group/candidate_key only candidate; actualbill property_cost +rule_evidence required |
| Property-specific insurance premium, coverage, deductible and use restrictions | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| HOA dues, special assessments and recorded restrictions | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Actual renter and owner utilities, service usage and allocation | USER_PROVIDED /essential | customer_expense /customer_property_cost ->revision.household_snapshot/property_snapshot |
| Documented maintenance and replacement budget by item | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Capital replacement item costs and lifecycle dates | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Management/leasing fees and scope, compared with self-management | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Owner labor commitment, duties and opportunity-cost assumption | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Tenant turn over duration, advertising, cleaning and leasing cost | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Editable vacancy duration, collection loss, turn over frequency and rent escalation | EDITABLE_ASSUMPTION /essential | simulation_revision.assumptions +input_provenance (explicit editable,not observed) |
| Disposition broker/title/transfer costs and assumed sale timing | USER_PROVIDED /essential | customer_property_cost +private evidence; ownerhours/timing in revision.assumptions or documented facts |
| Comparison start date, time horizon, cash-flow timing and common currency | USER_PROVIDED /essential | simulation_revision.as_of,horizon_months,base_currency |
| Editable future rent, home value, interest rate and inflation paths | EDITABLE_ASSUMPTION /essential | simulation_revision.assumptions +input_provenance (explicit editable,not observed) |
| Editable future asset return, reinvestment and correlation assumptions | EDITABLE_ASSUMPTION /essential | simulation_revision.assumptions +input_provenance (explicit editable,not observed) |
| Product liquidity, withdrawal/early-sale restrictions, lockups and maturity dates | USER_PROVIDED /essential | customer_product_quote +private evidence; costfees inproperty_cost; revision investment/property snapshots |

Private inputs required: Chosen funds/assets, weights, rebalancing convention and base currency; Product expense ratios, transaction/management/custody fees; Starting asset balances and asset/account identity; Named property asking/offer/purchase amount and location; Subject and comparable housing type, exact bedrooms, bathrooms, floor area and condition; Actual comparable rental quote or signed lease matched to subject location/type/exact bedrooms/date; Property-specific loan amount, lender rate, points and repayment term; Available down payment and other cash requirements; Actual property bill, taxable/assessed base, exemptions and tax/assessment year; Property-specific insurance premium, coverage, deductible and use restrictions; HOA dues, special assessments and recorded restrictions; Actual renter and owner utilities, service usage and allocation; Documented maintenance and replacement budget by item; Capital replacement item costs and lifecycle dates; Management/leasing fees and scope, compared with self-management; Owner labor commitment, duties and opportunity-cost assumption; Tenant turn over duration, advertising, cleaning and leasing cost; Disposition broker/title/transfer costs and assumed sale timing; Comparison start date, time horizon, cash-flow timing and common currency; Product liquidity, withdrawal/early-sale restrictions, lockups and maturity dates.

Explicit assumptions: Editable vacancy duration, collection loss, turn over frequency and rent escalation; Editable future rent, home value, interest rate and inflation paths; Editable future asset return, reinvestment and correlation assumptions.

## G. Constraints and validation

- Canonical PK/FK types, UKs, CHECKs, indexes and default/null semantics apply unchanged; see each linked table. Graph includes all FK parents; no synthetic many-to-many edge hides an unregistered junctiontable.
- One owner per private row, no cross-owner links; service owns timestamps and scope validation. User financial values never appear in public artifact metadata/logs.
- Numerical observations finite/nonmissing; absent periods are absence, never 0. Result unavailable cells have NULL with state. Units/percents/currency/index bases/return definitions and bedroom exact/range/open-ended semantics remain explicit.
- Snapshot sealing freezes input values, market release/series/time selection, coverage policy and rule evidence; published source history is never overwritten. Source ASOF is not assessment year and display is not property eligibility.
- Approved complete-release staging/finalization/publication order, versioned import limits and privateerasure order are specified in [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md); no import executed.
- Source-specific known limits: missingOct 2025 CPI, ACS pooledsurvey/MOE/sentinels, Morgan Redfin 100.12 percent flag,34 quarantined negative metro cells, missing rental type/bedroom joints, invalid/spatial candidate/source vintage issues. No patch to source bytes or existing active releases.

## H. Open questions and deferred decisions

Dividend/coupon-reinvested investable asset/benchmark total-return histories with splits, dates, currency and survivorship definition; Asset distributions, corporate actions and reinvestment treatment when reconstructing total return; Observed comparable rent joint location ? exact housing type ? exact bedroom count ? current time; Reviewed parcel/tax-area link with tax year, assessment year, taxable basis and exemptions

Future migrations must implement the proposed cross-row/owner/release guards, payload-aware spatial/relation finalization and any approved new source policies before importing that data. Current PostGIS support and Mermaidrender validation limits are reported in [VALIDATION_REPORT.md](VALIDATION_REPORT.md). Generaltradeoffs and exact proposed existing-core changes are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).
