# Deferred optional features ? 2026-11-14

Deferred specifications are preserved, including all existing ERDs. Do not remove shared services/tables used by retained features. These features are outside the current data/implementation scope; deferral is not deletion of research evidence.

| ID | Preserved specification | Reason and re-entry gate |
|---|---|---|
| F18 | [Furnished mid-term rental (e.g. 1–6 months)](../architecture/postgre/F18_furnished_mid_term_rental_e_g_1_6_months.md) | No verified MTR operating panel; require actual realized revenue/occupancy/cost history and property permission. |
| F19 | [Short-term vacation/Airbnb rental](../architecture/postgre/F19_short_term_vacation_airbnb_rental.md) | No verified STR booked-night/seasonal revenue panel or property permission; lodging tax references do not substitute. |
| F20 | [Rental arbitrage/subletting](../architecture/postgre/F20_rental_arbitrage_subletting.md) | No reviewed sublease/insurance/legal rights and actual operating evidence for arbitrage. |
| F22 | [Renovate-and-rent / fix-and-flip / BRRRR](../architecture/postgre/F22_renovate_and_rent_fix_and_flip_brrrr.md) | No current verified ARV, renovation execution/timing, refinance and exit evidence for automated renovation/BRRRR comparisons. |
| F24 | [Commercial property, parking, storage and land leases](../architecture/postgre/F24_commercial_property_parking_storage_and_land_leases.md) | Sparse nonresidential asking offers do not supply representative leases, income/costs, tenant terms or exits. |
| F26 | [Individual equities, dividends, sectors, gold, commodities and crypto](../architecture/postgre/F26_individual_equities_dividends_sectors_gold_commodities_and_crypto.md) | No complete supported histories/product terms/adjustment rights for the specialist asset families. |
| F27 | [Options, leveraged funds, private equity, syndications, crowdfunding](../architecture/postgre/F27_options_leveraged_funds_private_equity_syndications_crowdfunding.md) | No actual contract payoff/capital-call/lockup/custody evidence for leveraged/private products. |
| F28 | [Business purchase, franchise, vending, laundromat, equipment or vehicle rental](../architecture/postgre/F28_business_purchase_franchise_vending_laundromat_equipment_or_vehicle_rental.md) | SBA loan approvals do not measure business purchase price, income, operations or ROI; require named-deal financial statements and terms. |
| F31 | [Tax-aware comparisons of housing, rental operations and investment accounts](../architecture/postgre/F31_tax_aware_comparisons_of_housing_rental_operations_and_investment_accounts.md) | No verified applicable account/jurisdiction/year rules for automated tax optimization. Explicit user-entered net costs remain permitted in retained scenarios. |
| F32 | [Forecasting historical market variables and uncertain future scenarios](../architecture/postgre/F32_forecasting_historical_market_variables_and_uncertain_future_scenarios.md) | No evaluated/vintage-complete forecast data or target-event probability basis. Historical charts and deterministic stress remain retained. |

Re-entry requires a separately authorized feature implementation and its exact missing inputs/rights. No new acquisition was attempted. Preservation of a native dataset as a research artifact does not certify business ROI, underwriting, legal use or forecast validity. The active scope is `CURRENT_FEATURE_SCOPE.md` (22 retained scenario specifications, 10 deferred).
