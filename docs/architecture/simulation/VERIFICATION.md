# Financial Simulation implementation and verification

## Architecture and calculation changes

The November 29 assignment moved Northstar from offline consolidation into Simulation implementation. The project rules now authorize Simulation and its market-read interfaces while retaining publication, provenance, geography, and volume safeguards. The canonical export, compatibility drop, prior import evidence and source contracts remain in place.

- Market reads use `MarketDataQueryService` and indexed PostgreSQL selectors. A series is identified explicitly and joined to the release selected by the recorded publication events. Access checks cover validation, release and dataset usage, reference date, period end, source availability, and geographic eligibility. Live projections use the persisted history and precomputed forecast artifacts.
- Market analytics compute matched-period growth, annualized start-date comparisons, historical distributions, volatility, drawdown and recovery, and aligned CPI adjustment and change correlations. Monthly and quarterly calculations retain their cadence. Missing periods and unsupported rate or multi-year measurements remain identifiable.
- Historical planning rates take the lower 20th-percentile order statistic, median, and lower 80th-percentile order statistic of contiguous trailing 12-month changes. At least 24 usable annual windows are required. The selected rate, editable override, release, effective history, unit, and method version travel with the simulation. Overlapping historical windows characterize the chosen history.
- The forecast evaluator compares last value, trailing geometric growth, seasonal naive, and fixed-alpha exponential smoothing at 3, 6, and 12 months. All models share expanding-window origins with at least 36 months of training. Validation selects a candidate, and the last-value baseline remains the default unless the selected candidate beats it on the holdout diagnostic. A 12-month gap separates the final validation origin and the start of the holdout. At least 79 recently contiguous positive monthly observations are required. Inputs come from one published release snapshot, so revised history and historic release delays remain limitations. Prediction intervals are unavailable.
- The evaluator runs as the offline `market_evaluate_forecast` Django command. It writes a bounded artifact under `MARKET_FORECAST_ROOT` for the exact series, release fingerprint and requested window. For example, invoke it with `home_value SERIES_ID 2017-01-01 2026-12-31 --geography-id GEOGRAPHY_ID --as-of 2027-01-01` once that release and window are eligible. A simulation applies the evaluated annual-equivalent rate only for that forecast's horizon, then uses the manual planning rate.
- One monthly ledger models opening home and rental holdings, selling and upgrading, funded purchases, dated financing changes, income losses, exceptional expenses, new goals, portfolio changes and explicit withdrawals. The ledger keeps primary and separately keyed rental loans and values distinct. Loans remain fixed once originated. Operating rent, vacancy, repair, capital expense, managing fees, taxes and financing are modeled from the supplied property terms.
- Round-half-even cents remain the posting unit. The engine applies dated opening instructions and settles sales, transfers and withdrawals before purchases. It applies rental changes and returns, receives monthly income and rents, pays obligations, posts optional allocations and appreciates properties. It independently reconciles the resulting change in net worth to earnings, expenses, interest, property gains and transaction costs. Principal, funding transfers and arrears payments reconcile as balance-sheet movements.
- A separate rental's NOI subtracts operating costs before financing and capex. Owner-occupied room or unit rent tracks incremental operations alongside the primary housing ledger. Cash-on-cash uses the modeled cumulative after-financing cash flow divided by initial invested cash. The rental disposal gain is a simplified pre-tax calculation from stated purchase price and selling costs. Management hours remain a separate user input.
- The investment model supports monthly rebalanced cash, Treasury, bond, equity and REIT proxies under editable weights and effective annual rates. Fees and tax drag are explicit scenario inputs. A withdrawal posts gross amount, fees, withholding and net cash. Detailed security lots, Treasury maturity ladders, tax basis and personal tax models are outside this implementation.
- Comparison, timing and sensitivity call the same engine on shared opening resources. Results supply comparable net-worth and liquidity deltas, financial constraints, purchase and sale dates, and separate risk dimensions. Probability estimates remain unavailable.
- Existing version-one routes remain available. Public reads use bounded series windows and throttling. Private calculations retain session authentication, CSRF protection and owner scoping. Revision and MarketInput pins retain their existing database integrity rules. The new `simulation_run.result_snapshot` column stores the bounded original result with the sealed run, enabling replay after source or engine changes. Existing older runs that lack a full snapshot still require their original engine artifact for exact replay.
- Default Compose startup runs migrations and the application. Canonical import uses the explicit `canonical-data` profile and prepared sync is opt-in. Both workflows retain their existing data paths.

See the [API contract](README.md), the [dataset audit](DATASET_UTILIZATION.md), and the [React handoff](FRONTEND_INTEGRATION.md).

## Verification

| Check | Outcome and evidence |
| --- | --- |
| Pure engine and market statistics | **PASS**. 26 tests with `python -m unittest apps.simulation.tests.test_engine apps.simulation.tests.test_extended_engine apps.market_data.tests.test_analytics` and `PYTHONPATH=backend`. |
| Django, PostgreSQL and PostGIS regression | **PASS**. Full discovery ran 159 tests in 150.8 seconds using the isolated `northstar-simulation-verification` Compose project and `python manage.py test --noinput`. This used a PostgreSQL test database with synthetic facts. Tests exercised authentication, CSRF, owner isolation, migrations, integrity and import rollback. |
| Migration drift | **PASS**. Isolated Docker `python manage.py makemigrations --check --dry-run` returned “No changes detected”. The Django test runner applied the migration graph. |
| Real database read, counts and eligibility | **PASS**. Read-only `psql` reconciled 24 tables and 6,670,385 physical rows including the 504 documented supplemental records. Read-only ORM smoke found actual Zillow city ZHVI and CPI series and verified the typed unavailable results. |
| Real published-data projection, forecast accuracy and saved replay | **NOT RUN**. The retained database has zero approved publications. Zillow has the independent geographic mapping blocker recorded in the dataset report. The full projection and replay path passed using authorized synthetic fixtures. |
| Compose and shell configuration | **PASS**. `docker compose config --services` excludes the canonical importer by default and includes it with `--profile canonical-data`. The PowerShell and Bash startup scripts parsed successfully. |
| Main-stack deployment and retained migration | **NOT RUN**. The retained database check used read-only access. Deployment and React browser verification remain pending. |
| Earlier iterations | **FAIL**, resolved. An early Docker run collected three save-path errors while the model and services were being edited. Full discovery also exposed a stale foundation test that still required the Customer and Simulation apps to be empty. The replacement checks public capability discovery and private household calculations. Initial host PostgreSQL authentication and Docker input encoding failed before the retained read-only audit succeeded through the PostGIS container. |

The synthetic forecast evaluation on 120 linearly increasing observations used 48 validation origins and 13 holdout origins. Historical growth was selected at 3, 6 and 12 months with holdout mean absolute errors of 0.5953, 1.2549 and 2.7718 in the fixture's measurement units. The matching last-value errors were 3, 6 and 12. A constant-level fixture retained the last-value baseline.

A local engine-only measurement ran four 600-month strategies with 30 loans and 20 goals per strategy. The 2,400 rows took 0.821 seconds untraced. A separate traced run allocated up to 100.9 MiB in Python while holding all four results. One serialized result was 4.87 MiB. These measurements exclude PostgreSQL and HTTP overhead.

## Readiness matrix

| Required capability | Status | Evidence or boundary |
| --- | --- | --- |
| Preserve PostgreSQL/PostGIS architecture, source artifacts, and private records | IMPLEMENTED_AND_TESTED | Existing domains and sealed records were reused. Live audit was read-only. |
| Discover and read exact publications, latest observations and snapshots | IMPLEMENTED_AND_TESTED | Synthetic approval fixture and retained unavailable path passed. |
| Publish retained canonical releases for customer use | BLOCKED_BY_AUTHORIZATION | Validation attestations explicitly say research-only and publication approval false. |
| Retrieve real approved local Zillow history and drive Utah projections | BLOCKED_BY_AUTHORIZATION | Active publication count is zero. |
| Local Zillow geography linkage | BLOCKED_BY_DATA | Requires a reviewed provider-to-UGRC mapping or an approved exact-source rule. |
| Source-aware historical indicators, gaps, and real-value calculations | IMPLEMENTED_AND_TESTED | Pure methods and ORM integration with synthetic observations. |
| Editable manual, historical-reference, forecast and stress assumptions | IMPLEMENTED_AND_TESTED | Manual fallback, overrides, and short forecast application tested. |
| Short-term forecast research and offline artifact retrieval | IMPLEMENTED_AND_TESTED | Chronological synthetic benchmark results and end-to-end forecast application. |
| Real regional forecasting and original-vintage validation | BLOCKED_BY_DATA | Requires eligible published observations and archived vintages. |
| Calibrated forecast intervals and financial risk probabilities | BLOCKED_BY_DATA | Intervals and probabilities are unavailable. |
| Reconciled monthly savings, cash flow, investing, loans and goals | IMPLEMENTED_AND_TESTED | Pure mathematics, component accounting, arrears and asset/liability checks. |
| Multistage primary housing, dated events and timing sustainability | IMPLEMENTED_AND_TESTED | Rent 18 and 36 months, buy, sell, buy again, and funding cases. |
| Deterministic rental and owner-occupied rental strategy services | IMPLEMENTED_AND_TESTED | User-input rents and costs, separate property ledgers, mortgage isolation, vacancy and sales. |
| Explicit asset mixes, retirement, fee and tax assumptions | IMPLEMENTED_AND_TESTED | Proxy-based allocations and explicit costs. |
| Specialized bond and Treasury schedules, business valuations, exact tax or legal decisions | PARTIALLY_IMPLEMENTED | Proxy and user-supplied cash assumptions supported. Specialized calculations and determinations remain outside the model. |
| Opportunity-cost comparisons and sensitivity risk outputs | IMPLEMENTED_AND_TESTED | Shared opening balances, outcome differences and hypothetical stress cases. |
| Stable API, authenticated ownership, and new sealed replay | IMPLEMENTED_AND_TESTED | Version-one routes and synthetic API/post-publication replay coverage. |
| Exact replay for runs predating stored result snapshots | PARTIALLY_IMPLEMENTED | Exact replay requires the old engine artifact. |
| Bounded processing and startup without automatic imports | IMPLEMENTED_AND_TESTED | Benchmarked engine, request/query limits and Compose graph checks. |
| React feature development and Customer profile integration | NOT_IMPLEMENTED | The separate product workflows are documented in the React handoff. |
| Production deployment and acceptance with actual eligible data | IMPLEMENTED_NOT_VERIFIED | Migrations and synthetic Docker API tests pass. Retained production-like startup and live published validation remain pending. |
