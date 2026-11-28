# Architecture validation report and created-file list

Validation date: **November 13, 2026**, America/Denver. Scope: documentation and independent static/local-source checks only. This report is the final task result, not a PostgreSQL execution certificate. No Django models, migrations, APIs, frontend components, collectors, source/prepared files or live database objects were implemented or changed.

## Delivered design

| Measure | Result |
|---|---:|
| Application feature areas, each with its own ERD |17|
| Individually documented research scenarios F01-F32, each with its own ERD |32|
| Total feature/scenario ERD views |49|
| Global high-level ERD |1|
| Total Mermaid erDiagram blocks |50|
| Unique canonical application/framework tables |69|
| Existing implemented Market-data tables preserved |13|
| Expected framework-managed tables documented |10|
| Proposed future domain/reference/spatial tables |46|
| Tables reused in more than one feature/scenario diagram |46|
| Fully specified canonical columns |615|
| Simple foreign keys |135|
| Additional composite owner/CRS/property guards |35|
| Acyclic FK dependency levels |7|
| Primary processed analytical products mapped |52|
| All product/candidate/reference/excluded mapping entries |73|
| Currently v1 contract/policy-supported numerical products |11|
| Files created, all under docs/architecture/postgre/ |60|

The counts distinguish application areas, individual scenario views, tables, physical files and source products.49 views are not49 implemented features. Framework definitions are expected from configured default Django5.2.19, not a live schema introspection. PostGIS-managed spatial_ref_sys, catalogs and extension views are platform dependencies excluded from the69application/framework table count.

## Executed checks

| Check | Actual result | Evidence / limit |
| --- | --- | --- |
| one_canonical_definition_per_table | PASS | {"tables": 69, "fully_qualified_schema": "public"} |
| all_columns_types_null_defaults_and_pk_defined | PASS | {"columns": 615, "single_column_primary_keys": 69} |
| all_foreign_key_targets_and_types | PASS | {"simple_foreign_keys": 135, "additional_composite_guards": 35} |
| private_owner_isolation_and_parent_equality | PASS | {"private_tables": 30, "auth_owner_key_type": "integer", "owner_source": "authenticated server context; immutable", "erasure": "planned reverse dependency order; no runtime authorization tested"} |
| preserve_existing_b2_columns_types_and_nullability | PASS | {"tables": ["market_data_datasource", "market_data_marketdataset", "market_data_geography", "market_data_marketmetric", "market_data_marketseries", "market_data_dataartifact", "market_data_datasetrelease", "market_data_releaseartifact", "market_data_marketobservation", "market_data_importrun", "market_data_validationissue", "market_data_datasetpublication", "market_data_publicationevent"], "only_target_column_addition": "MarketDataset.payload_kind explicitlyPROPOSED; role/guard/globalenum changes separately documented", "execution": "AST/text only; no Django import or migration"} |
| generated_mermaid_subset_grammar_and_complete_canonical_fk_edges | PASS | {"diagrams": 50, "method": "Strict local erDiagram entity/attribute/PK-FK-UK/cardinality grammar and canonical-field/edge checks", "limitations": "Not the official Mermaidparser; actual rendering NOT RUN because no mmdc/mermaid package/tool available."} |
| shared_diagram_columns_and_cardinalities_consistent | PASS | {"shared_tables": 46, "tables_in_featureviews": 69, "distinct_rendered_column_signatures": 398} |
| complete_canonical_registry_all_tables_and_columns | PASS | {"tables": 69, "columns": 615} |
| feature_scope_and_required_sections | PASS | {"area_documents": 17, "individual_scenario_documents": 32, "scenario_ids": "F01-F32", "required_sections": "A-Hperdocument", "new_features_not_in_sources": "NONE"} |
| all_prepared_product_mappings_and_eligibility | PASS | {"primary_products": 52, "structured_target_entries": 73, "current_v1_supported": 11, "D2pendingnumerical": 8, "futurespatial": 32, "futureprocessedrelations": 6, "sourcechecks": 51, "sourcechecklevel": "19numericalhashes+32read-onlyGeoPackagecounts/layers; no liveDBorimports"} |
| import_fk_dependency_graph_acyclic | PASS | {"levels": 7, "tables": 69} |
| all_document_navigation_links_resolve | PASS | {"relative_links": 1570} |
| existing_project_preservation | PASS | {"scoped_existing_files_stat_checked": 5343, "protected_selected_content_hashes": 6, "changed_existing": [], "changed_protected_hashes": [], "exclusions": ".venv,node_modules,.cache,__pycache__,.git,.aws,.codex,.agents; outputpostgre excluded", "database_access": "NoPostgreSQLserver connection; sourceSQLiteopened mode=ro&immutable=1 only"} |
| all_new_files_inside_requested_documentation_root | PASS | {"new_files_outside_output": [], "permitted_root": "docs/architecture/postgre/"} |

The local ERD checker accepted the standard subset used here: erDiagram entities, attributes, PK/FK/UK markers, identifying/non-identifying connectors and cardinalities. It verified every displayed table/column/type/key against the canonical catalog, every edge against an actual canonical FK, all required endpoints and uniqueness/nullable cardinalities, and repeated-table consistency. Active release -> publication0..1is justified by existing same-dataset and datasetPKguards, not a new physicaluniqueindex.

**Official Mermaid parser: NOT RUN. Actual rendering: NOT RUN.** No mmdc executable, local Mermaid package or dedicated Mermaid tool was available. A standalone Node require.resolve('mermaid') check reported not installed. No dependency was downloaded or installed. Static subset checks are not described as an official Mermaid parse or successful renderer run; there are no fabricated SVG/PNG previews. A later environment with Mermaid can render the existing blocks without changing this architecture.

## Source and mapping verification

Nineteen numerical source-file SHA256comparisons (11 current legacy contract files plus8 D2research files) passed against current local manifests.32 GeoPackages were opened only by SQLite mode=ro&immutable=1, query_only and memorytempstorage; their one-layer/feature counts match declared descriptors. These51checks do not claim a repeat of the entire previous data audit or live publisher verification.

All52 primary processed products resolve to registered target tables:12historical numerical,8 D2numerical,32D2spatial. Only11 legacy products currently have source/product/scope policy support. FHFAstate remains scope-blocked; oldMorganpartial tax is superseded/blocked. All8 D2numerical products require reviewed product/metric/geography/scope/quality handling;32 spatial products require proposedPostGIS/adapter/guard work. Sixrelation products,3referenceproducts and8nonadditivecandidateCSVs have explicit specialized targets/dispositions. FY2026SAFMRmissing all368ZCTAkeys, FY2027emptyworkbook and unselected earlierD2build produce no eligible observations.

`DATASET_TO_TABLE_MAPPING.md` gives exact paths, native measurements/units/grains, target columns/tables, natural keys, transformations, dedup/provenance and limitations. `SCHEMA_CATALOG.json` has structured target_tables for all73 entries, checked against the69 canonical definitions. No numerical observations are duplicated from historicalresearch+importdrop, D2research+candidate, taxcomponent+source-cell tables, or retainedD1staging copies. No claim the application currently imports spatial data.

## Compatibility, ownership and scope review

All13 existing Market-data tables retain their actual model columns, PostgreSQL types and nullability, including numeric(34,18). The only proposed target-column addition to an existing table is MarketDataset.payload_kind. Explicit other proposals are artifactrole choices, payload-aware finalization/child guards, optional documentedglobalgeography scope, future source policies/contracts/limits and PostGIS/GeoDjango support. Existing names/PKs/release immutability/atomic publication and contracts/v1 are preserved. No migration/DDL was generated or executed.

Every proposed private row has immutable integer owner_user_id referencing the expected existing auth.User integerPK. Cross-private-parent references have composite owner equality; property/unit references also check the same property. Scenario execution reads the real baseline, writes private immutable revisions/runs/results, pins source releases/series/time/policy and records assumption/evidence origins. Private evidence cannot enter the global publicartifact store. Export/erasure order and protected sealed-rule documents are specified without claiming those services exist.

Unknown source boundaries, sourceASOF/assessment mismatch, duplicate administrativeparcel IDs, invalid/native-curve geometries, displayversusproperty eligibility, exact4versus4+, missing joint comparable rents, priceversustotal returns, missingCPI periods and unverifiedcurrentrules remain explicit. JSONsnapshots have versioned typed/bounded meaning; they do not supply absent private facts or public measurements. Future engine/formula/forecast/business behavior needs separate implementation and testing.

## Checks deliberately not executed

| Check | Result | Reason |
| --- | --- | --- |
| Live PostgreSQL schema/constraints, PostGIS installation, migrations and DDL | NOT RUN | Documentation task; no database server accessed. |
| Importer/startup sync/publication, collectors and ETL/preparation | NOT RUN | Not authorized; data/importdrop remain unchanged. |
| Django/frontend/application/project tests | NOT RUN | No implementation change; only independent documentation checks executed. |
| Financial formulas, risk probabilities, forecasts/training/backtests | NOT RUN | Input/schema design only; no model correctness or accuracy claim. |
| Official Mermaid parser and renderer | NOT RUN | No installed CLI/package/tool; static subset validation reported separately. |
| Current internet publisher, legal/tax rules and licenses | NOT RUN | Local repository evidence used; no source download or external verification. |

## Preservation evidence

All5343 scoped existing files retained their recorded size and modification time. Sixselected protected source/manifest/contract/settings contents retained exact SHA256.19numerical hash checks and32read-only GeoPackage inspections were separate source-mapping checks. No new file appeared outside docs/architecture/postgre/. Dependency/cache directories (.venv,node_modules,.cache,__pycache__) and private tool/Git/config directories were excluded consistently from the preservation inventory; no secrets or private customer data were read into reports.

No internet access, source downloads, dependency installation, database modification, Git mutation, application execution, preparation or publication occurred. Temporary word-formatting evidence was overwritten by final validation results; no executable script or application file was created. Machine evidence: [VALIDATION_RESULTS.json](VALIDATION_RESULTS.json).

## Complete list of files created

All60 files below are new in docs/architecture/postgre/. The17numbered area documents and32F-IDdocuments each contain purpose, a MermaidERD, canonical table descriptions, relationships, proposed service usage, data sources, constraints and open questions. Shared definitions remain in TABLE_REGISTRY.md.

- [01_accounts_and_authentication.md](01_accounts_and_authentication.md)
- [02_profiles_and_onboarding.md](02_profiles_and_onboarding.md)
- [03_personal_finances.md](03_personal_finances.md)
- [04_goals_and_budgets.md](04_goals_and_budgets.md)
- [05_simulation_and_saved_scenarios.md](05_simulation_and_saved_scenarios.md)
- [06_rent_vs_buy_and_homeownership.md](06_rent_vs_buy_and_homeownership.md)
- [07_rental_property_investments.md](07_rental_property_investments.md)
- [08_financial_investments.md](08_financial_investments.md)
- [09_housing_market_observations.md](09_housing_market_observations.md)
- [10_geographic_and_property_reference.md](10_geographic_and_property_reference.md)
- [11_economic_indicators.md](11_economic_indicators.md)
- [12_data_provenance_and_quality.md](12_data_provenance_and_quality.md)
- [13_privacy_evidence_export_and_deletion.md](13_privacy_evidence_export_and_deletion.md)
- [14_tax_and_ownership_costs.md](14_tax_and_ownership_costs.md)
- [15_risk_sensitivity_and_forecasts.md](15_risk_sensitivity_and_forecasts.md)
- [16_spatial_relationships_and_crosswalks.md](16_spatial_relationships_and_crosswalks.md)
- [17_specialist_and_business_cases.md](17_specialist_and_business_cases.md)
- [DATASET_TO_TABLE_MAPPING.md](DATASET_TO_TABLE_MAPPING.md)
- [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md)
- [F01_household_finances_and_available_monthly_investment_budget.md](F01_household_finances_and_available_monthly_investment_budget.md)
- [F02_emergency_savings_versus_investing_surplus.md](F02_emergency_savings_versus_investing_surplus.md)
- [F03_extra_debt_repayment_versus_saving_investing.md](F03_extra_debt_repayment_versus_saving_investing.md)
- [F04_cash_hysa_cd_treasury_bill_bond_ladder_alternatives.md](F04_cash_hysa_cd_treasury_bill_bond_ladder_alternatives.md)
- [F05_broad_equity_funds_stock_bond_portfolios_risk_allocation.md](F05_broad_equity_funds_stock_bond_portfolios_risk_allocation.md)
- [F06_retirement_accumulation_and_changing_contribution_rates.md](F06_retirement_accumulation_and_changing_contribution_rates.md)
- [F07_mixed_allocation_of_monthly_surplus_across_goals.md](F07_mixed_allocation_of_monthly_surplus_across_goals.md)
- [F08_renting_locally_versus_buying_a_comparable_primary_residence.md](F08_renting_locally_versus_buying_a_comparable_primary_residence.md)
- [F09_renting_smaller_cheaper_housing_and_investing_the_savings.md](F09_renting_smaller_cheaper_housing_and_investing_the_savings.md)
- [F10_buying_now_versus_waiting_2_5_years.md](F10_buying_now_versus_waiting_2_5_years.md)
- [F11_down_payment_size_mortgage_term_alternatives.md](F11_down_payment_size_mortgage_term_alternatives.md)
- [F12_comparing_locations_property_types_and_housing_sizes_within_utah.md](F12_comparing_locations_property_types_and_housing_sizes_within_utah.md)
- [F13_buy_a_home_and_rent_spare_bedrooms.md](F13_buy_a_home_and_rent_spare_bedrooms.md)
- [F14_build_or_rent_out_an_adu.md](F14_build_or_rent_out_an_adu.md)
- [F15_live_in_one_duplex_triplex_fourplex_unit_and_rent_others.md](F15_live_in_one_duplex_triplex_fourplex_unit_and_rent_others.md)
- [F16_separate_long_term_rental_property_while_still_renting_one_s_residence.md](F16_separate_long_term_rental_property_while_still_renting_one_s_residence.md)
- [F17_traditional_long_term_rental_with_or_without_manager.md](F17_traditional_long_term_rental_with_or_without_manager.md)
- [F18_furnished_mid_term_rental_e_g_1_6_months.md](F18_furnished_mid_term_rental_e_g_1_6_months.md)
- [F19_short_term_vacation_airbnb_rental.md](F19_short_term_vacation_airbnb_rental.md)
- [F20_rental_arbitrage_subletting.md](F20_rental_arbitrage_subletting.md)
- [F21_out_of_state_rental_property_comparison.md](F21_out_of_state_rental_property_comparison.md)
- [F22_renovate_and_rent_fix_and_flip_brrrr.md](F22_renovate_and_rent_fix_and_flip_brrrr.md)
- [F23_condo_hoa_restricted_student_oriented_or_voucher_rental.md](F23_condo_hoa_restricted_student_oriented_or_voucher_rental.md)
- [F24_commercial_property_parking_storage_and_land_leases.md](F24_commercial_property_parking_storage_and_land_leases.md)
- [F25_public_reits_versus_direct_rental_ownership.md](F25_public_reits_versus_direct_rental_ownership.md)
- [F26_individual_equities_dividends_sectors_gold_commodities_and_crypto.md](F26_individual_equities_dividends_sectors_gold_commodities_and_crypto.md)
- [F27_options_leveraged_funds_private_equity_syndications_crowdfunding.md](F27_options_leveraged_funds_private_equity_syndications_crowdfunding.md)
- [F28_business_purchase_franchise_vending_laundromat_equipment_or_vehicle_rental.md](F28_business_purchase_franchise_vending_laundromat_equipment_or_vehicle_rental.md)
- [F29_household_stress_cases_lost_income_large_bill_high_inflation_market_drawdow.md](F29_household_stress_cases_lost_income_large_bill_high_inflation_market_drawdow.md)
- [F30_rental_property_stress_cases_vacancy_large_repairs_falling_prices_or_rising.md](F30_rental_property_stress_cases_vacancy_large_repairs_falling_prices_or_rising.md)
- [F31_tax_aware_comparisons_of_housing_rental_operations_and_investment_accounts.md](F31_tax_aware_comparisons_of_housing_rental_operations_and_investment_accounts.md)
- [F32_forecasting_historical_market_variables_and_uncertain_future_scenarios.md](F32_forecasting_historical_market_variables_and_uncertain_future_scenarios.md)
- [FEATURE_TABLE_MATRIX.md](FEATURE_TABLE_MATRIX.md)
- [GLOBAL_ERD.md](GLOBAL_ERD.md)
- [IMPORT_DEPENDENCIES.md](IMPORT_DEPENDENCIES.md)
- [README.md](README.md)
- [SCHEMA_CATALOG.json](SCHEMA_CATALOG.json)
- [SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md](SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md)
- [TABLE_REGISTRY.md](TABLE_REGISTRY.md)
- [VALIDATION_REPORT.md](VALIDATION_REPORT.md)
- [VALIDATION_RESULTS.json](VALIDATION_RESULTS.json)

## Remaining review questions

Define the enabled first-release subset; finalize onboarding/snapshot/product-contract schemas and retention; review live framework migration compatibility; choose and integration-test PostGIS/GeoDjango/nativegeometry deployment; implement the documented owner/release/sealing/deletion guards; resolve D2metric/scope/sourcequality policies, taxapplicability/year alignment, comparable rents, proper return histories and currentrule evidence. These are explicit future implementation/data decisions, not silently solved requirements or authorization to execute changes now.
