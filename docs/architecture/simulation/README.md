# Financial Simulation Backend

Northstar's simulation API projects a household's finances month by month in USD. The calculation engine accepts a validated snapshot and computes each alternative independently. A comparison supplies one shared household, start date, horizon, and set of growth assumptions. React renders the returned timelines and tradeoffs.

See the [retained database migration and market integration report](RETAINED_MARKET_INTEGRATION.md), [implementation and verification report](VERIFICATION.md), [dataset utilization](DATASET_UTILIZATION.md), [publication decision log and geographic audit](PUBLICATION_DECISION_LOG.md), and [React integration handoff](FRONTEND_INTEGRATION.md).

## Repository integration

| Component | Location and responsibility |
| --- | --- |
| Financial conventions | `backend/apps/simulation/finance.py` implements pay normalization, rate conversion, rounding, loan schedules and principal reduction |
| Shared engine | `backend/apps/simulation/engine.py` applies events, evaluates purchases, and reconciles monthly balances |
| Request and response handling | `backend/apps/simulation/serializers.py`, `views.py` and `urls.py` validate version-one JSON and expose authenticated routes |
| Saved scenarios | `backend/apps/simulation/services.py` reuses Scenario, Revision, MarketInput and Run, with owner-scoped queries and atomic sealing |
| Market context | `MarketDataQueryService` reads exact published series and recorded publication snapshots. Pure analytics and offline evaluation produce separately typed indicators, assumptions, and forecasts |
| Sessions | `backend/apps/customer/session.py` uses Django accounts, session cookies and CSRF protection |
| Verification | `backend/apps/simulation/tests/__init__.py`, `test_engine.py` and `test_api.py` define the pure engine cases and synthetic PostgreSQL API fixtures |

`backend/config/urls.py` mounts both API domains. `backend/config/settings.py` and `.env.example` configure CSRF origins for the existing Vite proxy. The repository README links to this contract.

Simulation reuses the existing Customer session middleware, Simulation schema, PostgreSQL guards, import services, and retained data. Migration `simulation.0005` adds the sealed result snapshot to the existing run table. Simulation accepts an explicit household snapshot and has no dependency on Customer onboarding.

## Calculations and strategy support

Set `horizon_months` from 1 through 600. Start on the first of a calendar month. Month 1 means the first simulated month. A purchase after 36 rental months occurs in month 37.

| User decision | Configuration |
| --- | --- |
| Continue renting, with optional savings or investing | `rent` strategy and cash, down-payment, or investment allocations |
| Buy now | `buy` and a home configuration |
| Rent then buy, saving or investing while waiting | `scheduled` with `purchase_month` and an allocation strategy. An explicit investment-to-cash transfer can fund the purchase |
| Buy when funds and constraints permit | `when_ready`, funded down-payment allocations, and a home configuration |
| Compare purchase dates | The purchase-timing endpoint projects each candidate independently from the same opening snapshot |
| Estimate a buy-now price from the starting budget | `POST affordability/` takes `baseline`, `home` with fixed dollar costs and financing terms, and `constraints`. It returns the highest feasible price to the cent, or the reasons the opening budget cannot support a purchase. Apply the price to a Buy now scenario to save its inputs and run. |
| Compare down payments, terms, and rates | The comparison endpoint accepts multiple home configurations on one baseline |
| Save versus invest, accelerate debt, build reserves, fund goals | `allocate` with ordered allocation rules and optional caps |
| Change income, expenses, rent, or contributions | Dated events can replace monthly amounts or allocation rules |
| Sell a home purchased during the projection | A later `sell` event and an explicit `selling_cost_rate` settle the mortgage and return the household to rent |
| Buy, sell, and upgrade | Use the initial strategy and a later `sell` plus a `purchase` event with its own `home` inputs |
| Model an existing primary home or rental | Include `baseline.owned_primary` or `baseline.owned_rentals` with stated value, financing, and costs |
| Earn rent as a primary homeowner or landlord | Add `home.rental_income` for an owner-occupied property or use `rental_purchase` and `rental_sell` with a separate property key |
| Model cash, fixed-income, equity, and REIT exposures | Set explicit weighted taxable or retirement portfolios, allocations, and withdrawals |

Required household fields are an income stream list, rent, essential expenses, discretionary expenses and cash. Use an explicit zero where it is accurate. Expense inputs exclude separately modeled rent, mortgage and debt payments. Each opening dollar belongs to a single bucket. Use `investments` for accessible investments and `restricted_investments` for held balances outside liquidity. Emergency reserves and goal balances are additional opening assets. Debt inputs provide balance, APR and contractual monthly payment. Goal inputs provide a balance and target.

Purchase feasibility requires the assumed price, down payment, closing costs, monthly tax, insurance, HOA and maintenance. Borrowing requires APR, term and a PMI cash amount. Use zero PMI explicitly when financing has none. An optional PMI LTV cutoff applies to the projected opening property value and mortgage balance. Gross monthly income is required to enforce a maximum DTI. The DTI indicator uses scheduled principal and interest, property tax, insurance, PMI, HOA and household debt service divided by gross pay. Maintenance is included in household cash flow. Each candidate includes an upfront status, dated warnings, and a separate sustainability result through the simulation horizon. A feasible result describes the supplied constraints. Actual lending eligibility requires lender review.

### Month order and rounding

1. Apply opening events in request order. Income, gross income, costs and rent events replace monthly amounts. Allocation events replace the entire list. Transfers move existing cash, investments or down-payment funds between buckets. Sales settle at the opening property value.
2. Evaluate the scheduled or explicit purchase after those events. A when-ready strategy evaluates every month until successful. Down-payment funds are used first, then ordinary cash. Emergency and investment balances require the appropriate prior saving or transfer. Closing costs are spent and the down payment becomes home equity.
3. Accrue returns on balances remaining at opening. Add normalized take-home pay. Pay essentials, housing bills, mortgage, other debt, prior arrears, then discretionary expenses. Mandatory bills and loan payments may draw emergency savings. Unpaid bills and loan interest become separately reported arrears. Unpaid loan principal stays in the original balance. The cash ledger stays nonnegative.
4. Apply funded one-off extra debt payments, followed by recurring allocations in list order. A fraction uses original monthly disposable income available at this step. Each rule is limited by remaining cash, any cap, and the relevant debt balance or goal target. Unallocated surplus stays in cash. Unused purchase capital is retained in every alternative.
5. Appreciate occupied property, publish month-end balances, and prepare next month's escalated costs. Inflation escalates essential and discretionary expenses and non-PMI ownership costs. Rent and home-price assumptions have their own rates. Income changes through explicit events. Mortgage APR and scheduled payment remain fixed.

Currency is posted in cents using round half even. Weekly, biweekly, semimonthly, monthly, quarterly and annual pay use 52, 26, 24, 12, 4 and 1 payments per year. Percentages in calculation inputs are fractions. Savings, investments, appreciation, rent growth and inflation convert effective annual rates with `(1 + annual)^(1/12) - 1`. Loan APR is nominal and divided by 12. Interest is posted separately from principal, and rounding residue is settled at maturity. Extra principal reduces balance without recasting scheduled payments. The real net-worth series divides nominal wealth by the accumulated inflation index.

Housing cash payments include recurring billed rent or ownership and mortgage payments. Economic housing cost consumes interest and housing bills, plus separately tracked closing and selling costs at the summary level. Principal and down payments transfer value into home equity. Liquid assets include cash, goal assets and accessible investments. Net worth also includes restricted investments and home value, less all debt and arrears. Emergency coverage uses essential, housing and scheduled debt commitments. Goal completion is the first month a target is reached. Month zero indicates a goal already funded at opening.

## Market reference rules

The adapter accepts typed series selectors and selects one eligible row per selector using an indexed series/date query. The response gives source, metric definition, units, frequency, segment, dated coverage, availability basis, release ID and release fingerprint. Observations require an active validated publication as of the start date, observed period coverage, and an unrestricted release. The simulation takes no network dependency.

| Selector | Eligible metric family |
| --- | --- |
| `home_value` | Zillow ZHVI home-value context in the exact selected geography |
| `home_price_index` | FHFA HPI context for eligible geographies and recorded publications, if available |
| `rent` | Zillow ZORI rent context in the exact selected geography |
| `mortgage` | U.S. PMMS 30-year fixed-rate benchmark |
| `inflation` | U.S. CPI-U index |
| `regional_income` | ACS median household income in the exact selected geography |

Municipalities and ZIPs need effective reviewed display coverage for their exact source geography. County-level context is limited to Weber, Davis, Salt Lake and Morgan. The approved Utah County corridor uses municipal or ZIP coverage rules. National benchmark geography is separately labeled. Eligible monthly home-value, rent and CPI levels can drive editable future growth rates through `historical_assumptions`. Individual prices, rent, APR, taxes, and household income still require explicit inputs.

No live imported observation was available to the Simulator at implementation verification because the retained database had no active publications. The published-data path and pinned replay were exercised using synthetic fixtures. Pending, unpublished and restricted data remain unavailable.

## REST contract and React integration

Use same-origin requests under `/api/`. `GET /api/customer/session/` returns `authenticated` and a masked `csrf_token`. Send JSON `username` and `password` with that token in `X-CSRFToken` to `POST /api/customer/session/`, then use the returned rotated token for unsafe methods. Keep session cookies with `credentials: "same-origin"`. `DELETE /api/customer/session/` signs out. Accounts come from existing Django authentication.

The existing Vite proxy forwards the browser origin to the internal API host. Django trusts the loopback frontend origins on `FRONTEND_PORT` in debug mode. Set `DJANGO_CSRF_TRUSTED_ORIGINS` to the exact HTTPS browser origins when another reverse proxy changes the host in a deployment.

The simulation base is `/api/simulation/v1/`. Include a trailing slash.

| Method and path | Purpose |
| --- | --- |
| POST `preview/` or `run/` | Calculate one configuration without persistence |
| POST `compare/` | Replace `scenario` with a `scenarios` array. Returns timelines, shared opening state and summary metrics |
| POST `purchase-timing/` | Add `purchase_months` to one home configuration. Returns each candidate's feasibility, projected ending metrics, earliest feasible month and earliest horizon-sustainable month |
| POST `sensitivity/` | Run bounded hypothetical changes against one shared configuration |
| GET `capabilities/` | Discover metric types and assumption methods |
| GET `market/series/`, `market/latest/`, `market/history/`, `market/forecast/` | Discover approved historical observations, typed indicators, and precomputed forecasts |
| GET, POST `scenarios/` | Page through owned scenarios, or save `{"name": "...", "configuration": {...}}` |
| GET, PUT, PATCH, DELETE `scenarios/{id}/` | Retrieve, replace, rename or replace a complete configuration, or erase the owned scenario |
| POST `scenarios/{id}/duplicate/` | Copy the latest configuration and pinned references. Body accepts optional `name` |
| GET `scenarios/{id}/revisions/{number}/` | Retrieve a specific sealed revision with its summary |
| POST `scenarios/{id}/run/` or `scenarios/{id}/revisions/{number}/run/` | Replay a saved snapshot with its pinned references and matching engine |

### Illustrative preview request

Send this configuration to `POST /api/simulation/v1/preview/`.

```json
{
  "schema_version": "northstar-simulation/v1",
  "start_period": "2027-01-01",
  "horizon_months": 12,
  "baseline": {
    "income": [{"amount": "4000.00", "frequency": "monthly"}],
    "essential_expenses": "1000.00",
    "discretionary_expenses": "200.00",
    "rent": "1000.00",
    "cash": "40000.00",
    "emergency": "6000.00",
    "down_payment": "10000.00"
  },
  "scenario": {
    "key": "buy",
    "strategy": "buy",
    "home": {
      "price": "120000.00", "down_payment": "24000.00", "apr": "0",
      "term_months": 120, "closing_costs": "2000.00",
      "monthly_property_tax": "150.00", "monthly_insurance": "50.00",
      "monthly_pmi": "0", "monthly_hoa": "0", "monthly_maintenance": "100.00"
    }
  }
}
```

The first month returns these fields alongside the remaining ledger details.

```json
{
  "month": 1,
  "period": "2027-01-01",
  "housing_tenure": "own",
  "rent": "0.00",
  "housing_cost": "1100.00",
  "housing_transaction_costs": "2000.00",
  "cash": "25700.00",
  "mortgage_balance": "95200.00",
  "home_equity": "24800.00",
  "net_worth": "56500.00"
}
```

Use `opening` for the shared time-zero chart point, `timeline` for ordered month data, and `summary` for comparison cards. Display `purchase_attempts`, `warnings`, `goals` and `market_references` separately. Money and decimal ratios are strings on the wire. Convert only for chart display or retain a decimal type for value formatting. Missing values are JSON null or have explicit unavailable status. Use decimal strings for submitted inputs. Render DRF validation errors next to fields on 400, require a session or refresh CSRF on 403, and handle 404 for unavailable scenario IDs. A 409 covers unsupported old engine revisions or protected comparison dependencies.

For a purchase-timing chart, reuse the preview configuration and request months 1, 19 and 37 on a five-year horizon.

```ts
const response = await fetch('/api/simulation/v1/purchase-timing/', {
  method: 'POST',
  credentials: 'same-origin',
  headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
  body: JSON.stringify({
    ...previewConfiguration,
    horizon_months: 60,
    purchase_months: [1, 19, 37],
  }),
});
```

Use `candidates[].purchase.period` for the x-axis and `candidates[].summary` for the corresponding financial outcome. The two earliest-month fields are null when no tested candidate meets the respective conditions.

Saving stores the result snapshot and summary, configuration hash, engine digest, version, pinned references, and run timestamp. Replay of a new run returns its original result snapshot. Edits append a sealed revision under an owner-scoped row lock. A name edit leaves the revision number intact. Deletion uses the existing owner-erasure path. Requests are limited to 512 KiB. Comparisons allow ten strategies and 2,400 total month rows. Timing allows 24 unique dates and 7,200 total projected rows. Sensitivity allows ten alternatives and 3,600 total projected rows.

## Release limitations

The engine models one primary home at a time, up to five keyed rentals, fixed-rate financing, and explicit fees and withholding assumptions. Account allocations use monthly portfolio weights and abstract return assumptions. Personal tax calculations, refinancing, securities trading, rental eligibility, lender approvals, and risk probabilities remain outside this implementation. Shortfalls and arrears remain explicit.

Run the calculation tests without Django from `backend/` using `python -m unittest apps.simulation.tests.test_engine`. Run ORM, API and regression tests using the PostGIS environment and Django's temporary synthetic test database. Avoid seeding it from the retained canonical volume.

## Historical verification before the November 29 implementation

- PASS — 13 pure Python calculation tests.
- PASS — 138 combined Simulation and Market-data tests in Docker/PostGIS.
- PASS — 22 Simulation tests after configuring browser-origin handling, including CSRF and ownership checks. These overlap the combined suite.
- PASS — Django system checks and migration drift check.
- PASS — React TypeScript checks and Vite production build.
- PASS — Browser workflow against a temporary synthetic Django/PostGIS database, including sign-in with CSRF, validation, live comparisons, monthly results, purchase timing, saving, revision replay, renaming, duplication and deletion. Desktop and mobile layouts were checked.
- NOT RUN — Main-stack deployment on the retained application database.
