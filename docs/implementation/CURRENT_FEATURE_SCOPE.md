# Current feature scope ? data acceptance, 2026-11-14

The owner accepts partial coverage and separately identified user inputs. This is the active **implementation/data scope**, not a claim these calculators already exist. The application remains the B2 backend plus health-only frontend shell. No unsupported feature navigation/routes currently exist, so no navigation or broad application changes are needed.

Keep the original ERDs and shared tables in `../architecture/postgre/`. Do not delete private finances, scenarios, provenance or shared Market-data structures when an optional feature is deferred. PostgreSQL models/migrations/imports, B3 APIs and full UI remain separate future implementation tasks.

## Retained scenarios

| ID | Scenario | Required operating boundary |
|---|---|---|
| F01 | Household finances and available monthly investment budget | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F02 | Emergency savings versus investing surplus | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F03 | Extra debt repayment versus saving/investing | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F04 | Cash, HYSA, CD, Treasury-bill / bond ladder alternatives | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F05 | Broad equity funds, stock/bond portfolios, risk allocation | Held financial histories/research proxies within rights and exact precision limits; user supplies allocation, contributions, fees/taxes and future assumptions. No promised returns or predictive probability. |
| F06 | Retirement accumulation and changing contribution rates | Held financial histories/research proxies within rights and exact precision limits; user supplies allocation, contributions, fees/taxes and future assumptions. No promised returns or predictive probability. |
| F07 | Mixed allocation of monthly surplus across goals | Held financial histories/research proxies within rights and exact precision limits; user supplies allocation, contributions, fees/taxes and future assumptions. No promised returns or predictive probability. |
| F08 | Renting locally versus buying a comparable primary residence | Retain rent-versus-buy. User supplies actual rent/purchase, tax bill, insurance, HOA, utilities and financing terms; held housing histories are context. |
| F09 | Renting smaller/cheaper housing and investing the savings | Held financial histories/research proxies within rights and exact precision limits; user supplies allocation, contributions, fees/taxes and future assumptions. No promised returns or predictive probability. |
| F10 | Buying now versus waiting 2–5+ years | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F11 | Down-payment size / mortgage-term alternatives | Actual user values and explicit assumptions; show missing dates/coverage; no automatic eligibility or forecasts. |
| F12 | Comparing locations, property types and housing sizes within Utah | Compare only actual supported measurement cells; preserve source type/bedroom definitions and periods. Missing cells unavailable; user can supply quotes. |
| F13 | Buy a home and rent spare bedrooms | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F14 | Build or rent out an ADU | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F15 | Live in one duplex/triplex/fourplex unit and rent others | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F16 | Separate long-term rental property while still renting one's residence | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F17 | Traditional long-term rental with or without manager | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F21 | Out-of-state rental property comparison | Manual named-property comparison; no implied out-of-state local data or tax/legal coverage. |
| F23 | Condo, HOA-restricted, student-oriented or voucher rental | Named-property deterministic scenario only when user supplies required rents, costs/bids, vacancy assumptions and actual use permissions. No automatic room/ADU rent or legal-use claim. |
| F25 | Public REITs versus direct rental ownership | Held financial histories/research proxies within rights and exact precision limits; user supplies allocation, contributions, fees/taxes and future assumptions. No promised returns or predictive probability. |
| F29 | Household stress cases: lost income, large bill, high inflation, market drawdown | Deterministic user-defined stress changes only; no estimated event probability, loss-frequency or forecast. |
| F30 | Rental/property stress cases: vacancy, large repairs, falling prices or rising rates | Deterministic user-defined stress changes only; no estimated event probability, loss-frequency or forecast. |

## Shared scope and data gates

Retain account/profile/private finances, goals/budgets, saved scenario snapshots/comparisons, housing/economic history, source quality/provenance and versioned display geography as specified. They are designs where not yet implemented. Every future run must distinguish observation, proxy, actual user fact and assumption; input absence produces unavailable results rather than zeroes.

Current external file handoff is `data/sql_ready/v1/manifest.json`; a PASS file validation is distinct from live database readiness. Existing `market_import_drop/` remains a frozen B2 compatibility bundle. No new source is silently approved for public display, automatic publication or the current B2 importer. Three garage-category offers are excluded from housing eligibility and recorded under `data/reports/consolidation/quarantine_records.csv`; old source bytes remain unchanged.

Daily/snapshot frequency and >18-decimal exact return values that cannot fit the canonical architecture remain research artifacts with explicit blockers. User-provided terms can support a scenario even where a public regional dataset is absent. Do not interpret these limits as a reason to remove the retained rent-versus-buy feature.

See `DEFERRED_FEATURES.md`, `../../docs/data/SQL_READY_VALIDATION.md` and the 2026-11-13 missing-data delta audit for limitations. No financial engine implementation or calculated outcomes were created during consolidation.
