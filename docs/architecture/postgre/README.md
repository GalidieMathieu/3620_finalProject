# Northstar PostgreSQL architecture and feature ERDs

**Latest execution:** Stage 1 passes with the Mermaid-tooling limitation and Stage 2
passes in a fresh low-memory isolated database (38 migrations, including 17 new;
56 domain models / 66 active tables). All catalog column types/nullability now
match the reconciled implementation. The 112-test suite and post-alignment
26-test suite passed. Stage 3 remains blocked by host disk headroom; Docker has
recovered. See the [current handoff](../../database/FINAL_DATABASE_HANDOFF.md).
The older design/status prose below is historical context.


**November 15, 2026 implementation update:** the v1.1 supplemental contract resolves both original blockers and Stage 1 passes. Models/migrations and a partial isolated import have executed; full database acceptance is blocked by host storage exhaustion and Docker recovery. See [ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md), [SCHEMA_CHANGELOG.md](SCHEMA_CHANGELOG.md) and [the current handoff](../../database/FINAL_DATABASE_HANDOFF.md). The sealed baseline catalog is preserved; the effective implementation includes the additive amendment and updated instrument ERD fields.

**Design date: November 13, 2026. Documentation only.** This directory is the coherent review package for the next authorized PostgreSQL/Django implementation. It does not change current models, migrations, data, imports or publication. Existing Market-data source/contracts remain the baseline; explicitly proposed extensions are not yet implemented or approved data products.

The repository contains 13 implemented Market-data models and a validated B2 importer. Customer/Simulation remain app shells; the React frontend is a health-check shell. Older architecture/hand-off documents that say numeric(24,8), no importer or missing 2025 tax PDF are historical. Actual migration 0003 uses numeric(34,18); the complete 2025 official tax source exists. Property-tax/assessment/use relationships and many scenario measurements remain unresolved.

## Architecture at a glance

- **One PostgreSQL 16 database and Django modular monolith**, public schema, compatible existing physical names. Domain prefixes separate framework, private Customer, private Simulation and public Market/reference/spatial ownership. No new microservice or second database.
- **69 canonical application/framework tables:**13 existing B2,10 expected framework-managed tables,46 proposed future tables. Framework physical details are inferred from configured default Django 5.2.19 and must be checked against actual installed migrations before implementation. PostGIS-owned spatial_ref_sys/platform catalogs/views are excluded from application table counts.
- **17 application feature-area documents and 32 individual scenario documents**, each with its own Mermaid ERD:49 feature views plus 1 global view. **46 tables are reused across multiple views**, with one canonical definition and consistent key types/cardinalities. These are not 49 implemented features.
- **52 primary processed products mapped:**12 historical numerical,8 D2 numerical,32 D2 spatial;6 relation and 3 reference products also mapped, plus nonadditive candidates/exclusions.11 legacy numerical products currently have v1 contract/policy support. FHFA state blocked; D2 numerical pending; spatial/relation adapters/PostGIS are proposed. No import or data-readiness upgrade occurs here.
- **Private snapshots and outcomes are separate from observations.** Real financial/profile facts are owner-controlled; scenario revisions deliberately freeze exact typed inputs, observed/proxy/assumption origins, pinned releases/policies/rules, engine/conventions versions and result availability. No fake rent, price, return, tax eligibility or probability is generated.

## Recommended navigation

1. [FEATURE_TABLE_MATRIX.md](FEATURE_TABLE_MATRIX.md) - complete feature inventory, owning writes, reads and explicit FK context.
2. [GLOBAL_ERD.md](GLOBAL_ERD.md) - readable 24 major-table cross-domain view.
3. [TABLE_REGISTRY.md](TABLE_REGISTRY.md) - the one complete canonical table/column/type/null/default/key/constraint/index/lifecycle/source definition, plus exact proposed core changes.
4. Open a feature-area or individual scenario document below; repeated tables are selected-column views of the registry, not alternate schemas.
5. [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md) - exact paths, native units, definitions, natural keys, transforms, dedup/provenance, current eligible/pending/blocked/source-only classifications.
6. [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md) - proposed platform/import/finalization/publication/snapshot/erasure order and mechanically checked acyclic FK levels. No commands were executed.
7. [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md) - evidence precedence, tradeoffs, existing-core compatibility, deferred scope, uncertainties and owner decisions.
8. [SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md](SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md) - structured immutable JSON meaning, per-input origins/units and all 88 semantic input requirements.
9. [VALIDATION_REPORT.md](VALIDATION_REPORT.md) - actual static/source/preservation outcomes, honest Mermaid renderer limitations and complete list of created files. [VALIDATION_RESULTS.json](VALIDATION_RESULTS.json) provides machine evidence; [SCHEMA_CATALOG.json](SCHEMA_CATALOG.json) mirrors canonical definitions/mappings for checking, not executable DDL or models.

## Feature-area ERDs

| View | State | Document |
| --- | --- | --- |
| 01 | EXISTING_FRAMEWORK_EXPECTED | [Accounts, authentication and authorization](01_accounts_and_authentication.md) |
| 02 | PLANNED_APPLICATION | [Profiles and conditional onboarding](02_profiles_and_onboarding.md) |
| 03 | PLANNED_APPLICATION | [Private finances, income, spending, assets and liabilities](03_personal_finances.md) |
| 04 | PLANNED_APPLICATION | [Goals, budgets, savings targets and paycheck allocation](04_goals_and_budgets.md) |
| 05 | PLANNED_APPLICATION | [Saved scenarios, revisions, reproducible runs and comparisons](05_simulation_and_saved_scenarios.md) |
| 06 | PLANNED_APPLICATION | [Rent-versus-buy, affordability, waiting and mortgage alternatives](06_rent_vs_buy_and_homeownership.md) |
| 07 | DEFERRED_RESEARCH_DESIGN | [Owner-occupied, ADU, multi-unit and rental operation inputs](07_rental_property_investments.md) |
| 08 | PLANNED_APPLICATION | [Cash products, portfolios, retirement and public investment history](08_financial_investments.md) |
| 09 | EXISTING_CORE_PLUS_PROPOSED_PROJECTION | [Housing Explorer and housing/rental market observations](09_housing_market_observations.md) |
| 10 | PLANNED_APPLICATION | [Versioned geography, boundaries, coverage, addresses and parcels](10_geographic_and_property_reference.md) |
| 11 | EXISTING_NUMERICAL_CORE | [Economic indicators, mortgage rates, inflation and missing unemployment context](11_economic_indicators.md) |
| 12 | EXISTING_CORE_PLUS_PROPOSED_ACQUISITION_HISTORY | [Source, acquisition, release, import, quality and publication history](12_data_provenance_and_quality.md) |
| 13 | PLANNED_APPLICATION | [Private evidence, ownership, export and erasure](13_privacy_evidence_export_and_deletion.md) |
| 14 | PLANNED_APPLICATION | [Taxable basis, ownership costs and authoritative rule evidence](14_tax_and_ownership_costs.md) |
| 15 | DEFERRED_FORECAST_WITH_PLANNED_DETERMINISTIC_STRESS | [Sensitivity, missing-data risk and deferred evaluated forecasts](15_risk_sensitivity_and_forecasts.md) |
| 16 | PLANNED_APPLICATION | [Address/parcel confidence, parcel/tax candidates and directional ZIP/county allocations](16_spatial_relationships_and_crosswalks.md) |
| 17 | DEFERRED_RESEARCH_DESIGN | [Deferred specialist products and named business/deal evidence](17_specialist_and_business_cases.md) |

## Individual research/decision scenario ERDs

F01-F32 are requirements/input-sufficiency IDs from the completed offline audit, not current feature availability. Core original PDF use cases are distinguished from near-term/advanced research. Each document maps individual inputs to normalized/private/pinned/missing-data handling; no table percalculator is created.

| Scenario | Tier / state | Document | Prior data-only verdict |
| --- | --- | --- | --- |
| F01 | CORE_INPUT_DESIGN_ONLY | [Household finances and available monthly investment budget](F01_household_finances_and_available_monthly_investment_budget.md) | COMPLETE_USING_VERIFIED_LOCAL_DATA |
| F02 | CORE_INPUT_DESIGN_ONLY | [Emergency savings versus investing surplus](F02_emergency_savings_versus_investing_surplus.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F03 | CORE_INPUT_DESIGN_ONLY | [Extra debt repayment versus saving/investing](F03_extra_debt_repayment_versus_saving_investing.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F04 | CORE_INPUT_DESIGN_ONLY | [Cash, HYSA, CD, Treasury-bill / bond ladder alternatives](F04_cash_hysa_cd_treasury_bill_bond_ladder_alternatives.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F05 | CORE_INPUT_DESIGN_ONLY | [Broad equity funds, stock/bond portfolios, risk allocation](F05_broad_equity_funds_stock_bond_portfolios_risk_allocation.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F06 | CORE_INPUT_DESIGN_ONLY | [Retirement accumulation and changing contribution rates](F06_retirement_accumulation_and_changing_contribution_rates.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F07 | CORE_INPUT_DESIGN_ONLY | [Mixed allocation of monthly surplus across goals](F07_mixed_allocation_of_monthly_surplus_across_goals.md) | SUPPORTED_ONLY_WITH_DISCLOSED_PROXIES_OR_ASSUMPTIONS |
| F08 | CORE_INPUT_DESIGN_ONLY | [Renting locally versus buying a comparable primary residence](F08_renting_locally_versus_buying_a_comparable_primary_residence.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F09 | CORE_INPUT_DESIGN_ONLY | [Renting smaller/cheaper housing and investing the savings](F09_renting_smaller_cheaper_housing_and_investing_the_savings.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F10 | CORE_INPUT_DESIGN_ONLY | [Buying now versus waiting 2–5+ years](F10_buying_now_versus_waiting_2_5_years.md) | SUPPORTED_ONLY_WITH_DISCLOSED_PROXIES_OR_ASSUMPTIONS |
| F11 | CORE_INPUT_DESIGN_ONLY | [Down-payment size / mortgage-term alternatives](F11_down_payment_size_mortgage_term_alternatives.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F12 | NEAR_TERM_INPUT_DESIGN_ONLY | [Comparing locations, property types and housing sizes within Utah](F12_comparing_locations_property_types_and_housing_sizes_within_utah.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F13 | NEAR_TERM_INPUT_DESIGN_ONLY | [Buy a home and rent spare bedrooms](F13_buy_a_home_and_rent_spare_bedrooms.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F14 | NEAR_TERM_INPUT_DESIGN_ONLY | [Build or rent out an ADU](F14_build_or_rent_out_an_adu.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F15 | NEAR_TERM_INPUT_DESIGN_ONLY | [Live in one duplex/triplex/fourplex unit and rent others](F15_live_in_one_duplex_triplex_fourplex_unit_and_rent_others.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F16 | NEAR_TERM_INPUT_DESIGN_ONLY | [Separate long-term rental property while still renting one's residence](F16_separate_long_term_rental_property_while_still_renting_one_s_residence.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F17 | NEAR_TERM_INPUT_DESIGN_ONLY | [Traditional long-term rental with or without manager](F17_traditional_long_term_rental_with_or_without_manager.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F18 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Furnished mid-term rental (e.g. 1–6 months)](F18_furnished_mid_term_rental_e_g_1_6_months.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F19 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Short-term vacation/Airbnb rental](F19_short_term_vacation_airbnb_rental.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F20 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Rental arbitrage/subletting](F20_rental_arbitrage_subletting.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F21 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Out-of-state rental property comparison](F21_out_of_state_rental_property_comparison.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F22 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Renovate-and-rent / fix-and-flip / BRRRR](F22_renovate_and_rent_fix_and_flip_brrrr.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F23 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Condo, HOA-restricted, student-oriented or voucher rental](F23_condo_hoa_restricted_student_oriented_or_voucher_rental.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F24 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Commercial property, parking, storage and land leases](F24_commercial_property_parking_storage_and_land_leases.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F25 | NEAR_TERM_INPUT_DESIGN_ONLY | [Public REITs versus direct rental ownership](F25_public_reits_versus_direct_rental_ownership.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F26 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Individual equities, dividends, sectors, gold, commodities and crypto](F26_individual_equities_dividends_sectors_gold_commodities_and_crypto.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F27 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Options, leveraged funds, private equity, syndications, crowdfunding](F27_options_leveraged_funds_private_equity_syndications_crowdfunding.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F28 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Business purchase, franchise, vending, laundromat, equipment or vehicle rental](F28_business_purchase_franchise_vending_laundromat_equipment_or_vehicle_rental.md) | COMPLETE_IF_USER_SUPPLIES_REQUIRED_INPUTS |
| F29 | NEAR_TERM_INPUT_DESIGN_ONLY | [Household stress cases: lost income, large bill, high inflation, market drawdown](F29_household_stress_cases_lost_income_large_bill_high_inflation_market_drawdow.md) | SUPPORTED_ONLY_WITH_DISCLOSED_PROXIES_OR_ASSUMPTIONS |
| F30 | NEAR_TERM_INPUT_DESIGN_ONLY | [Rental/property stress cases: vacancy, large repairs, falling prices or rising rates](F30_rental_property_stress_cases_vacancy_large_repairs_falling_prices_or_rising.md) | SUPPORTED_ONLY_WITH_DISCLOSED_PROXIES_OR_ASSUMPTIONS |
| F31 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Tax-aware comparisons of housing, rental operations and investment accounts](F31_tax_aware_comparisons_of_housing_rental_operations_and_investment_accounts.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |
| F32 | ADVANCED_RESEARCH_INPUT_DESIGN_ONLY | [Forecasting historical market variables and uncertain future scenarios](F32_forecasting_historical_market_variables_and_uncertain_future_scenarios.md) | PARTIAL_ESSENTIAL_MEASUREMENTS_MISSING |

## Schema conventions and integrity boundaries

Canonical Mermaidentity names are exact unqualified physical table names; all resolve to public schema. Dotted connectors are non-identifying FKs; solid connectors use an FK as child PK. Nullable parent FK means 0..1 parent; optionalchildren remain 0..many, or 0..1 for unique/PK  FKs. Active-release-to-publication 0..1 also follows the existing same-dataset/dataset PK guard, not an invented new unique index. Detailed columns may be omitted in diagrams, but every real FK endpoint in a featureview is included. Snapshot copies, sessionencodeduser IDs, label matches and geometricoverlaps are not fictitious FKs.

Existing market/default private IDs are bigint; expected default auth user/framework auth IDs are integer, preserved across private owner FKs. Sessions have string PKs. The registry distinguishes Python APP defaults from PostgreSQL defaults; no existing SQL DEFAULT is claimed from a Django default. All new owner links use composite ownership guards; RLS is an optional future hardening choice, not existing configuration. Every use checks service-level authorization.

Numerical units, percent/fraction conventions, source frequency, metric/series identity, geography version, survey MOE/sentinels and fiscal date labels are preserved. Missing is not zero; no observed CPI/price/rent/return is invented. Housing type/bedroomjoint data are missing: broad ZORI and bedroom FMR can not be combined into an exact comparable. Exactly 4 isnot 4+; roomrentisnotstudio policy rent. Price-only return isnot total return. Source assessed/market value fields are not exact current prices or alignedtaxablebases. Native source geometry/invalidity/curves and uncertain candidates are retained. Display approval is not ownership/parcel/financial/legal eligibility.

## Evidence inspected and current limits

- `AGENTS.md`, root README, START_HERE/root foundation prompt and existing market_data architecture/integration contracts.
- Actual backend settings, market_data models/migrations/validators/policies/staging/importer docs, app shells and current frontend App.tsx; no application code executed.
- Original productPDFpp 1-4,8-12 and traceability; acquisition/completeness reports and D2 validation, permanent provenance, current manifests, actual CSV headers/metrics/segments and source dictionaries/contracts. Legacy B1/B2 test evidence read as historical claims, not re-run.
- Current `data/reports/acquired/manifest.json` selects D2`d2-888ff3309e4b82fdf6d92e7e`; `market_import_drop/manifest.json` selects `v1-a56128014a0f8cb65fe43d89`.19 numerical file hashes and 32 read-only GeoPackage counts/layers checked here; no database server connection.
- Existing independent audit at `audit_outputs/northstar_data_audit/20261112T060535441038Z/`, especially reports 04-07 and per-feature/input/missing-measurement CSVs. Its data-only counts and limitations are preserved, not reinterpreted as application ready.

Mermaid CLI/package are not installed in the available environment. StaticERDgrammar, canonical field/FK/cardinality consistency, ownership, mapping coverage, links and dependency checks are executed and documented. Actual Mermaidparser/rendering, live PostgreSQL  DDL, migrations, project tests, financial calculations and forecasts are **NOT RUN**. No missing tool was downloaded/installed or source publisher contacted. Open design choices remain explicitly proposed, with no claim a diagram alone proves runtime correctness.
