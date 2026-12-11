# Northstar — Financial Planning and Utah Housing Analysis

## Start the project

1. Install and start Docker Desktop with Linux containers. Open a terminal in
   the Northstar project folder.
2. Rename `.env.example` to `.env`. On Windows PowerShell you can also run
   `Copy-Item .env.example .env`.
3. Start the application:

   ```powershell
   docker compose up -d --build
   ```

4. Open [http://localhost:5173](http://localhost:5173). Choose **Try an
   example** to explore a fictional household, or create your own account.

### Add the research data (optional)

You can use the classroom example, create an account, and run simulations
with your own inputs without downloading the research data. Housing Explorer
needs an approved market-data publication to show historical observations.

Allow about **55 GiB of free disk space** for the full setup: the 3.2 GiB ZIP,
roughly 10 GiB of extracted files, and at least 40 GiB of free space for the
PostgreSQL import. Check the Docker Desktop storage drive as well as the drive
holding the project.

On a typical 16 GB RAM computer, allow **1–3 hours for the import**, plus the
download. This is a planning estimate, not a measured benchmark for every
computer. SSD speed, Docker memory limits, available space, and whether the
import resumes existing work can change the duration. A recorded continuation
on this project took about 53 minutes and reused part of an earlier import.

Download [data.zip from Google Drive](https://drive.google.com/file/d/1RHr5qjvYxhuj30zQTbpX2y4QU2s1yPDI/view?usp=drive_link)
and extract it in the Northstar project folder. Check that the file below exists:

```text
Northstar/data/sql_ready/v1/manifest.json
```

If the extracted path is `Northstar/data/data/sql_ready/v1/manifest.json`, move
the inner `data` folder to the project root. Preserve any existing data rather
than overwriting it. With the stack running, import the verified files using
Python 3.11 or newer:

```powershell
python scripts/install_market_data.py
```

The import requires sufficient free disk space and can be retried after an
interruption. It loads research tables into PostgreSQL. Housing Explorer shows
market history once a release has been approved for the requested area.

To stop the containers and keep the database, run `docker compose down`.

**React / TypeScript, Django REST Framework, PostgreSQL and Python data engineering**

The local application includes account registration and recovery, onboarding,
household finances, goals, and a private Simulator with saved projections and
comparisons. See the [full-stack handoff](docs/implementation/FULL_STACK_APPLICATION_HANDOFF.md)
for startup, verification and production requirements.

The canonical PostgreSQL import reconciled 24 tables and
6,669,881 records on the retained volume. The deterministic Simulation backend
supports monthly projections, home-purchase timing, and private saved scenarios.
It uses published references when eligible and runs with explicit inputs when
references are unavailable. The retained database has no active market-data
publications. The React Simulator supports guided planning, interactive
projections and private saved scenarios. The main-stack database handoff is pending.

[Simulation API and React integration](docs/architecture/simulation/README.md) ?
[Canonical database import results](docs/database/IMPORT_RESULTS.md)

**Authorship:** I developed the customer-interface prototype by hand. AI helped me organize and write the project documentation. The screenshots show that prototype with example information; they are not evidence of completed calculators, data imports or predictive models.

**Low-memory Docker setup:** WSL2 is now capped at 4 GB RAM / 2 CPUs / 1 GB swap
with owner approval. Compose has service memory limits, conservative PostgreSQL
settings and optional pgAdmin. See the [resource audit](docs/development/DOCKER_RESOURCE_AUDIT.md)
and [8 GB development workflow](docs/development/LOW_MEMORY_DEVELOPMENT.md).
The canonical import completed on the retained volume. The initial import
reserve still applies when starting a new import.

## 1. What I want to build

I am building **Northstar**, a personal financial planning application focused on northern Utah. My main question is: **Given my finances and goals, how should I allocate my money, and what changes if I rent, buy a home, save, invest, repay debt or operate a rental property?**

The primary local scope is **Weber, Davis, Salt Lake and Morgan counties, plus northern Utah County through the complete Provo area**. Research files can cover broader areas. That does not automatically make every area eligible for customer-facing comparisons: Logan metro history, for example, does not establish local coverage for Cache County.

I want this to be more than a website with formulas. The React interface will ask about a person's situation; Django will load the person's financial inputs and relevant verified observations; and a Python calculation engine will build comparable monthly scenarios. The result should explain how cash, debt, investments and property ownership change under each set of assumptions.

The project now includes named-property rental cases as well as household planning. Those cases depend on actual rents, financing, operating costs and property permissions supplied by the user. A regional rent series cannot tell me whether a particular basement can legally be rented or how much its tenant will pay.

The application **will not** pick individual stocks or promise returns. I will distinguish observed information, actual user facts, research proxies and adjustable assumptions. Evaluated forecasts and probability-based outcomes are deferred; the retained planning scope uses deterministic scenarios and sensitivity comparisons.

### How I expect somebody to use it

1. **Create an account**, then answer a conditional onboarding questionnaire about the main goal and financial situation.
2. **Enter a financial baseline**: location, take-home income and pay frequency, recurring expenses, accessible cash, investments, debts, goals and upcoming costs. Property scenarios ask for actual quotes, bills and terms.
3. **See a goal-focused home page** with cash flow, emergency coverage, goal progress and a route to the Simulator.
4. **Choose a decision** from the retained scenarios below. Missing required inputs should produce an unavailable result or a request for input, rather than a made-up value.
5. **Adjust scenario assumptions** without changing the real financial profile. Alternatives begin from the same financial resources and use the same timeline.
6. **Compare outcomes**: net worth, accessible cash, debt, home equity, monthly cash flow, housing costs and goal dates. Save revisions with the exact inputs and data versions used.
7. **Use the planned Housing Explorer** for supported historical comparisons and editable regional reference values. It will preserve the source's geography, property category, measurement definition and period.

### Customer-interface prototype screenshots

All four screenshots use **synthetic example values**. They show the intended customer experience, rather than the current health-check frontend. The files are in [`docs/screenshots/`](docs/screenshots/).

**Dashboard — primary goal and financial position.** Available money, reserve coverage, goals and a route to a simulation.  
![Northstar financial dashboard](docs/screenshots/01-dashboard.png)

**Simulator — entry point.** Choosing a financial decision to explore.  
![Northstar simulator](docs/screenshots/02-simulator.png)

**Decision catalog.** Templates built around a shared financial model. The current retained scope is listed below.  
![Northstar simulation choices](docs/screenshots/03-simulation-options.png)

**Scenario configuration.** Changing horizon, balances and assumptions without editing the real financial profile.  
![Northstar simulation configuration](docs/screenshots/04-simulation-configuration.png)

## 2. What the Simulator will compare

I plan to reuse a single **monthly cash-flow engine**. The current scope contains **22 retained scenario specifications**. Retained means I intend to support the decision with the required inputs; it does not mean the calculator already exists or every input is available from public data.

The IDs match [`CURRENT_FEATURE_SCOPE.md`](docs/implementation/CURRENT_FEATURE_SCOPE.md). The math references point to the calculation families in section 5.

| ID | Decision I want to support | Inputs and comparison | Math |
| --- | --- | --- | --- |
| F01 | Household finances and available monthly budget | Actual income, spending, assets and debts; calculate surplus and net worth | 5.1, 5.7 |
| F02 | Emergency savings versus investing surplus | Essential spending, accessible reserves, target months and contribution choices | 5.2–5.3 |
| F03 | Extra debt repayment versus saving or investing | Actual balance, contractual rate, payment terms and equal extra cash across alternatives | 5.3–5.4 |
| F04 | Cash, HYSA, CD and Treasury-bill / bond ladders | Dated product quotes, maturity dates, payment schedules, access restrictions and fees | 5.3, 5.5 |
| F05 | Broad equity funds, stock/bond portfolios and allocation | User weights, contributions, fees and assumed returns; research histories only within their restrictions | 5.3, 5.6 |
| F06 | Retirement accumulation and changing contributions | Starting balance, contribution schedule, any documented employer contribution and vesting | 5.6 |
| F07 | Split monthly surplus across multiple goals | Contribution priorities, target amounts, dates and available cash | 5.1–5.3 |
| F08 | Rent locally versus buy a comparable primary home | Actual rent, purchase terms, tax bill, insurance, HOA, utilities and ownership costs | 5.4, 5.7–5.8 |
| F09 | Rent smaller or cheaper housing and invest the difference | Actual housing alternatives, moving costs and a chosen savings/investment allocation | 5.3, 5.8 |
| F10 | Buy now versus wait 2–5+ years | Waiting-period rent, savings, future purchase assumptions and financing at the purchase date | 5.3–5.4, 5.8 |
| F11 | Down-payment size and mortgage-term alternatives | Same starting resources, actual loan quotes, fees and mortgage-insurance terms | 5.4, 5.8 |
| F12 | Compare Utah locations, property types and sizes | Supported source-defined cells or actual user quotes; preserve missing categories | 5.8, 5.11 |
| F13 | Buy a home and rent spare bedrooms | Actual room rents, vacancy, added costs and independently established permission | 5.9 |
| F14 | Build or rent out an ADU | Actual bids, construction/payment timing, financing, rent and permission | 5.9–5.10 |
| F15 | Live in one duplex/triplex/fourplex unit and rent the others | Unit-level rents, owner occupancy, shared costs, debt and property permissions | 5.9 |
| F16 | Own a separate long-term rental while renting my residence | Both personal housing costs and the rental's full cash flows | 5.7, 5.9 |
| F17 | Traditional long-term rental with or without a manager | Actual property terms, rent, vacancy, management contract and operating costs | 5.9 |
| F21 | Compare an out-of-state rental | Manual named-property inputs; no implied out-of-state data, tax or legal coverage | 5.9–5.10 |
| F23 | Condo, HOA-restricted, student-oriented or voucher rental | Actual lease/payment terms, HOA costs, restrictions and permission | 5.9 |
| F25 | Public REITs versus direct rental ownership | Equal initial capital, documented fund assumptions and named-property cash flows | 5.6–5.7, 5.9–5.10 |
| F29 | Household stress cases | User-defined lost income, large bills, inflation or market drawdowns | 5.12 |
| F30 | Rental/property stress cases | User-defined vacancy, repairs, price declines or contract-supported rate changes | 5.9, 5.12 |

The local workspace includes accounts, onboarding, private financial records,
goals, export, erasure and saved scenario revisions and comparisons. Housing
history depends on eligible publications. Budget planning and private evidence
uploads remain architecture designs.

### What is deferred

The following **10 optional specifications** remain documented but are outside the active feature scope:

| ID | Deferred feature | What is missing |
| --- | --- | --- |
| F18 | Furnished mid-term rental | Verified operating history and property permission |
| F19 | Short-term/vacation rental | Booked-night, seasonal revenue/cost evidence and permission |
| F20 | Rental arbitrage/subletting | Reviewed contractual rights and actual operating evidence |
| F22 | Renovate-and-rent, flipping and BRRRR | Verified renovation, valuation, timing, refinance and exit inputs |
| F24 | Commercial property, parking, storage and land leases | Representative lease, operating and exit evidence |
| F26 | Individual equities, dividends, sectors, gold, commodities and crypto | Complete supported product histories, adjustments and rights |
| F27 | Options, leveraged funds and private investments | Actual payoff, leverage, capital-call, custody and lockup terms |
| F28 | Business purchase, franchises and equipment/vehicle rental | Named-deal financial statements, purchase terms and operations |
| F31 | Automated tax-aware comparisons and optimization | Verified account-, jurisdiction- and year-specific rules |
| F32 | Evaluated forecasts and probabilistic future outcomes | Suitable historical vintages, backtests and calibrated uncertainty |

The exact re-entry conditions are in [`DEFERRED_FEATURES.md`](docs/implementation/DEFERRED_FEATURES.md). A retained ADU construction illustration uses supplied bids and assumptions; it does not add automated renovation valuation or BRRRR analysis. Explicit user-entered tax costs remain usable without an automated tax engine.

The result must **not** automatically declare the highest projected net worth to be the best choice. A buyer can have more equity and less emergency cash. A higher assumed return can make a strategy look better without making it safer. I want the comparison to show these differences.

## 3. How the code is organized

The repository has **one modular Django project** and one PostgreSQL database. Customer, Simulation and Market-data are separate logical domains. The calculation code lives outside API views.

```text
React + TypeScript                 Financial Simulator and saved scenarios
       │ REST requests
       ▼
Django REST Framework
       ├── Customer                Sessions, onboarding, private household records and goals
       ├── Simulation              Monthly engine and private scenario API
       └── Market-data             13 models, validation/import/publication services
       │
       ▼
PostgreSQL 16                      Existing core; proposed extensions documented

Separate file-based Python workflow:
Preserved source bytes → preparation / validation → canonical table files
                                                     │
                         Future reviewed staging / schema integration

Current B2 startup sync → frozen market_import_drop/ compatibility bundle
```

The React application does not talk to PostgreSQL or source websites directly. Data collection is separate from application startup and HTTP requests. Existing source bytes and completed preparation should be reused; pressing **Compare** will not scrape a website.

Docker Compose runs the React workspace and Django APIs, including health and
readiness checks. PostgreSQL provides the schema and database guards, exact
`NUMERIC(34,18)` observations, and B2 local import and atomic publication support.
The public market endpoints under the Simulation API read through Market-data's
publication, permitted-use and geographic controls.

**Why PostgreSQL?** Accounts, goals and scenarios have relationships. Observations need source, metric, geography, period and release identities. Transactions and constraints matter when publishing a verified release or preserving a reproducible scenario. The [existing PostgreSQL architecture and Mermaid ERDs](docs/architecture/postgre/README.md) describe **69 canonical tables**, including framework tables and future extensions. That is a design inventory, not 69 implemented models. Spatial/PostGIS integration remains future work.

```text
backend/                       Django application and B2 importer
frontend/                      React / TypeScript Financial Simulator
docker/                        Dockerfiles and pgAdmin server configuration
scripts/                       Startup and verification scripts
contracts/v1/                  Current B2 importer contract
contracts/sql_ready/v1/        New table-file handoff contract
contracts/spatial/v1/          File-based spatial contracts
data/sql_ready/v1/             Canonical PostgreSQL table files and manifest
docs/architecture/postgre/     Canonical schema catalog, ERDs and feature mappings
docs/data/                     Consolidation evidence and PostgreSQL handoff
docs/implementation/           Active scope, phase history and validation
docs/screenshots/              Customer-interface prototype screenshots
compose.yaml                   Root development stack
```

## 4. The actual data I have, and what it can support

The project has moved beyond the initial source-collection proposal. The [consolidation report](docs/data/CONSOLIDATION_FINAL_REPORT.md) records **1,027 unique raw files/response objects across 29 origin folders**. Those objects include versions, paged responses and retained error evidence; they are not 1,027 independent datasets or approved observations.

The canonical handoff is [`data/sql_ready/v1/manifest.json`](data/sql_ready/v1/manifest.json): **24 gzip CSV table files, 209,881 scalar observations and 6,669,881 total heterogeneous table records**. The total includes spatial features, relationship candidates, dimensions and provenance. The manifest's file validation is PASS; it does not establish live PostgreSQL/PostGIS integration, import approval or public-display permission.

| Held source family | Intended use | Important boundary |
| --- | --- | --- |
| Zillow ZHVI/ZORI, Redfin and FHFA | Historical home-value, rent and housing-market context | Source definitions, adjustments, units and geography differ; a value index is not a property quote |
| Census ACS and native microdata | Income, housing and population context | Survey estimates, margins of error, periods and native fact grains remain distinct |
| HUD FMR/SAFMR and income references | Labelled policy and affordability context | Policy rents and income limits are not actual leases or observed household income; coverage varies |
| Local manager/platform offers and the manual 37-city package | Dated asking-rent and property-category context | Offers are not realized leases or a representative operating panel; manual records stay identified as manual |
| FRED, BLS and Treasury | Inflation, economic history, mortgage benchmarks and quoted rates | National benchmarks are not personal quotes; daily/snapshot frequency limitations remain |
| Alpha Vantage, BlackRock, Kenneth French and Damodaran material | Preserved financial histories and research proxies | Rights, adjustments, precision and discrepancies restrict use; retention does not approve every value |
| Utah GIS, county services and FEMA representations | Boundaries, addresses, parcels and reference geometry | A spatial match or display boundary does not establish ownership, legal use, insurability or tax eligibility |
| Utah tax and insurance sources | Official tax references and labelled insurance examples | The complete 2025 tax source exists; property-specific tax relationships and assessment-year alignment remain unresolved |
| SBA and other native research artifacts | Preserved research evidence | Loan approvals do not measure business purchase returns; unsupported grains stay artifacts |

The [source inventory](docs/data/FINAL_SOURCE_INVENTORY.md) and [table mapping](docs/data/POSTGRES_TABLE_MAPPING.md) contain the detailed local evidence. This README describes the held files; it does not claim that source websites were checked again today.

**Where personal/property inputs come from:** manual onboarding and edits, actual bills, lender/product quotes, lease terms, construction bids and user-supplied evidence. These are necessary even when a regional dataset exists. I do not need banking passwords, Social Security numbers or card numbers to run the planned comparisons.

**Location handling:** cities, counties, Census places, postal ZIPs, ZCTAs and metros have different boundaries and IDs. Source codes, vintages and coverage restrictions stay attached to their measurements. The broader research footprint does not expand the primary customer scope. Missing cells stay unavailable; bedrooms and property-type marginals cannot be combined into an invented joint measurement.

### Research and data-quality workflow

1. **Preserve:** keep original bytes, checksums, source URLs, actual retrieval dates when known and acquisition outcomes. Unknown provenance stays unknown.
2. **Prepare separately:** normalize only in derived files, preserving source units, periods, adjustment choices, missingness and geographic identities.
3. **Validate:** check columns, types, exact precision, keys, duplicate identities, relationships and source-specific exclusions. A missing rent is not `$0`.
4. **Separate acceptance states:** research retention, file validation, importer eligibility, database finalization and public display are different decisions.
5. **Import through the appropriate contract:** B2 accepts its existing prepared-data format. The new table-file handoff requires future schema/adapter work and isolated staging with natural-key reconciliation and foreign-key remapping.
6. **Publish explicitly:** verified application releases use atomic publication; a failed import cannot displace the last valid release. New handoff files have not been published by consolidation.

Completed originals are not downloaded again as part of startup. Future acquisition would be a separate authorized workflow. The existing [`data_pipeline/README.md`](data_pipeline/README.md) explains the offline tools and historical commands.

## 5. Financial mathematics — what the engine will calculate

These are the **planned calculation conventions**, not a claim that the engine is implemented. Together they cover all 22 retained scenarios. A scenario must identify its required inputs, their dates/units/origins, payment timing, fees and assumptions before producing a result.

I will use monthly opening balances indexed by `t`. Contractual payments follow their actual schedule; ordinary savings contributions in the formulas below occur at month end. Actual dated cash flows are needed for maturities, purchases and irregular bills. The engine will keep one ledger: a payment or transfer must be recorded once, even if it appears in several summary views. An unfunded cash shortfall must be shown rather than silently creating a loan.

### 5.1 Cash flow and allocating the monthly surplus — F01, F07

$$
A_t=I_t^{net}+Y_t-E_t-P_t^{required}
$$

`I` is take-home household income, `Y` is other net cash flow not already counted, `E` is household spending, and `P` is required debt service. For a separately modeled rental, `Y` can be its net cash flow from section 5.9; its expenses and mortgage must then not be counted again in `E` or `P`.

For optional contributions `C` and extra debt payments `X`, the planned allocation must satisfy:

$$
\sum_k C_{k,t}+\sum_\ell X_{\ell,t}\leq\max(0,A_t)
$$

This limit applies to allocations funded by that month's surplus. Lump-sum investing, purchases and deliberate draws from existing savings need separate funded transfers. If `A_t < 0`, the simulation shows the deficit and any explicit draw from available cash. Unallocated positive cash remains cash. A transfer into savings or investments reduces the funding account and increases the destination account; it is not a loss of net worth.

A weekly paycheck uses `52/12` for an average month, biweekly uses `26/12`, and twice monthly uses `2`. Those averages support summaries; a dated schedule is needed to show actual shortfalls between paydays. Payroll deductions already reflected in take-home pay are not deducted again.

### 5.2 Emergency coverage and goal dates — F02, F07

$$
\text{Coverage}_t=\frac{\text{accessible emergency cash}_t}{\text{essential monthly obligations}_t},\qquad
\text{ReserveTarget}_t=m\times\text{essential monthly obligations}_t
$$

Essential obligations include required housing and debt payments once. Restricted retirement balances, home equity and locked products are not immediately accessible reserves. A zero or missing denominator produces an undefined coverage result, not an invented number. For example, $9,000 divided by $3,000 is **3 months** of coverage.

For an eligible goal balance `B`, target `T` and deadline `n`, the engine finds the first month with `B_t >= T_t`. With a fixed target, a positive number of months `n`, constant monthly rate `r` and end-of-month deposits, the required monthly contribution is:

$$
C=\max\left(0,\frac{\left[T-B_0(1+r)^n\right]r}{(1+r)^n-1}\right)
$$

At `r=0`, this becomes `max(0,(T-B_0)/n)`. A goal met today has already reached its first completion month; maintaining that balance through a future deadline is a separate condition. Moving targets, changing deposits and insufficient surplus require the monthly simulation rather than this closed form. The same dollar cannot simultaneously fund two goals unless the display explicitly shows that overlap.

### 5.3 Savings, investment growth and fees — F02–F05, F07, F09–F10

$$
B_{t+1}=B_t(1+r_t)+C_t-W_t-F_t-T_t
$$

Here `C` is an end-of-month contribution, `W` is a withdrawal, and `F` and `T` are explicit cash fees and user-supplied taxes for that period. The return `r_t` must state whether those costs are already included; they are never subtracted twice. Other payment timings need their own dated calculation.

For an effective annual growth rate `R`, the monthly equivalent is `(1+R)^(1/12)-1`. A nominal contractual annual rate compounded monthly instead uses `R/12`. A quoted yield, deposit APY and historical total return are not interchangeable. Rates and units must be declared; a constant effective-rate path requires `R > -1`.

With constant `r`, contribution `C`, no withdrawals/costs and `n` months:

$$
B_n=B_0(1+r)^n+C\frac{(1+r)^n-1}{r}
$$

At `r=0`, `B_n=B_0+nC`. These formulas are calculation checks, not promises of deposit rates or investment performance.

### 5.4 Debt repayment and mortgages — F03, F08, F10–F11

For a fixed-rate, fully amortizing loan with principal `L`, contractual monthly rate `j` and `N` payments:

$$
M=L\frac{j}{1-(1+j)^{-N}}
$$

If `j=0`, `M=L/N`. For a nominal annual **note rate** compounded monthly, `j=rate/12`; a lender's disclosed APR can include fees and should not replace the contractual interest rate in the amortization schedule.

For a simple monthly loan without additional financed charges:

$$
J_t=j_tD_t,\qquad Q_t=\min(M_t+X_t,D_t+J_t),\qquad D_{t+1}=D_t+J_t-Q_t
$$

`D` is the opening balance, `J` interest, `X` the requested extra payment and `Q` the actual payment capped at payoff. Principal repaid is `Q_t-J_t`; a payment below interest signals negative amortization rather than hiding it. Daily-accrual debt, variable rates, financed fees and prepayment penalties require their actual contractual rules. Extra payments reduce the funding cash account too.

I will compare interest paid, payoff date, remaining debt and liquidity under the **same available extra cash**. Mortgage principal reduces debt; interest is a cost. Both leave cash. Zero interest, final partial payments and early payoff are necessary calculation checks.

### 5.5 Cash products and maturity ladders — F04

For a zero-coupon instrument bought for actual price `P` and redeemed for `F`, the holding-period return is:

$$
R_{holding}=F/P-1
$$

That is not automatically its quoted annual yield. A coupon bond's theoretical price, with per-period discount rate `y`, coupons `c_k` and `n` equal periods, is:

$$
P=\sum_{k=1}^{n}\frac{c_k}{(1+y)^k}+\frac{F}{(1+y)^n}
$$

Actual quotes, settlement/accrued interest and payment conventions determine the cash flows. A ladder records each purchase outflow, coupon and redemption on its date. Reinvestment requires a new explicit rate assumption; the same principal cannot remain spendable cash while locked in a rung. Early withdrawals, penalties and sale prices need actual terms. Face-value repayment at maturity does not guarantee an early-sale value or eliminate issuer/default risk.

### 5.6 Portfolios, retirement and public REITs — F05–F07, F25

With opening portfolio weights `w_k` and compatible period total returns `r_k`, before contributions, trading and external costs:

$$
r_{p,t}=\sum_k w_{k,t}r_{k,t},\qquad \sum_k w_{k,t}=1
$$

The scenario specifies weights, cash holdings, rebalance timing and fees. A total-return series already includes its distribution/reinvestment convention; I will not add the same dividend again. Price-only history needs separately evidenced distributions before it can represent total return. Historical weights can drift between rebalances.

Retirement accumulation uses the balance recurrence in section 5.3 with an explicit contribution path. For a percentage-based contribution:

$$
C_t^{employee}=\alpha_t\times\text{eligible pay}_t
$$

Any employer contribution is a separately documented schedule; vested and unvested balances remain distinct. Employee contributions funded before take-home pay are not charged to take-home cash a second time. The comparison must use consistent payroll inputs or an explicit user-supplied take-home adjustment. Current statutory limits, tax deductions, withdrawal rules and tax-optimal allocations are not inferred. Account balances are accumulation illustrations; restricted retirement money is not emergency cash.

Public REITs use the fund/portfolio calculation. Direct rentals use the property ledger below. Both alternatives need the same starting resources, horizon and declared costs before their outcomes can be compared.

### 5.7 Property value, equity, net worth and sale proceeds — F01, F08–F17, F21, F23, F25

$$
H_{t+1}=H_t(1+g_{h,t}),\qquad \text{Equity}_t=H_t-D_t^{secured}
$$

Here `g_h,t` is a **monthly assumption**; an effective annual growth assumption converts using section 5.3. `D^secured` includes all debt secured by the property. For multiple properties and accounts:

$$
NW_t=\text{Cash}_t+\text{Investments}_t+\sum_p H_{p,t}-\text{AllDebt}_t
$$

Cash includes separately earmarked cash reserves once. Investments exclude those cash balances; all debt includes the mortgage once. Net worth, immediately accessible cash and vested/restricted balances need separate views.

At a modeled sale:

$$
\text{NetSaleProceeds}=\text{SalePrice}-\text{SellingCosts}-\text{SecuredDebtPayoff}-\text{ExplicitExitTaxes}
$$

The ledger removes the sold property and discharged debt and adds the net proceeds. It must not keep the home value or subtract the mortgage twice. Negative proceeds require additional funding. An unsold ending market value is different from liquidation value after selling costs.

### 5.8 Renting, buying, waiting and choosing a mortgage — F08–F12

For purchase price `P`, down-payment fraction `d`, out-of-pocket closing costs `K` and other immediate nonfinanced costs `U`:

$$
\text{CashNeeded}=dP+K+U,\qquad L=(1-d)P+\text{financed costs}
$$

Required post-purchase reserves remain assets but must also be available. A down payment transfers cash into equity; closing costs reduce wealth. Financed costs increase debt and are not also charged as an immediate cash payment.

Monthly ownership cash outflow is the actual loan payment plus tax, insurance, maintenance, HOA, mortgage insurance and applicable utilities/other costs. A budgeted maintenance reserve is a transfer to an earmarked account until spent; it is not also an actual repair bill. Escrow contributions and the tax/insurance payments they fund must reconcile without double counting. Property tax uses the user's bill or an explicit estimate, not an unverified parcel-to-tax-area join. Mortgage-insurance removal and rate changes follow supplied terms.

The renter pays rent, renter insurance, utilities and moving/deposit costs as applicable. Refundable deposits remain restricted assets until refunded or forfeited. Both alternatives use the same starting finances and common comparison date. The renter keeps unused down-payment cash and can invest affordable differences according to the chosen allocation; those funds are not deleted or automatically invested without instruction.

For waiting, the simulation first pays rent and accumulates funds, then checks the actual purchase-month cash requirement using the assumed future price and loan quote/rate. A later purchase has fewer mortgage payments by the common ending date. Down-payment and term alternatives also include their different fees, mortgage insurance, remaining debt and retained investments.

Cheaper-rent comparisons include moving/transaction costs before investing any savings. Location/property-size comparisons reuse the same cash-flow model with supported source cells or explicit quotes. A missing two-bedroom measurement does not become a city-wide average presented as an exact two-bedroom rent.

### 5.9 Rooms, ADUs, multi-unit and long-term rentals — F13–F17, F21, F23, F25, F30

For rental units `u`, scheduled rents `R`, assumed vacancy fractions `v`, collection-loss fractions `b` applied to occupied rent, and other actual operating income `O`:

$$
G_t=\sum_u R_{u,t}(1-v_{u,t})(1-b_{u,t})+O_t
$$

An explicit occupied/unoccupied monthly schedule can replace the vacancy fraction. These are alternatives for the same loss, not two deductions for one vacant month. Owner-occupied units generate no fictional rent receipt. Voucher cases use actual tenant/agency payment terms rather than assuming a HUD benchmark is cash collected.

$$
NOI_t=G_t-\text{OperatingExpenses}_t
$$
$$
CF_t^{rental}=NOI_t-\text{DebtService}_t-\text{CapitalSpending}_t-\text{ExplicitCashTaxes}_t
$$

Operating expenses include applicable property tax, insurance, HOA, landlord-paid utilities, routine repairs, management and leasing costs according to actual terms. NOI excludes financing, capital expenditure and income tax. Debt service includes principal and interest; equity still uses the reduced loan balance. The household receives `CF^rental` once in section 5.1, or funds its deficit.

Management fees follow the contract's basis, which may differ from a percentage of collected rent. New-tenant fees and major replacements have their own dates. Transfers into a property reserve restrict available cash but are not a second expense when a reserve-funded repair occurs.

For house hacking, all actual property costs still need funding. Owner/rental allocation can explain the result without duplicating shared costs. A separate rental comparison also pays for the owner's own residence. Out-of-state, student, HOA and ADU cases require supplied permission and operating facts; none of these formulas proves legal use, tenant eligibility or a market rent.

### 5.10 Construction timing and rental investment comparisons — F14, F16–F17, F21, F25

An ADU build records actual assumed construction payments and borrowing by month. Rent begins only on the supplied completion/occupancy schedule. Construction cost does not automatically increase property value dollar for dollar; any completion valuation is a separate assumption. The cash ledger must expose funding gaps and carrying costs before rent starts.

Useful descriptive comparisons, when their denominators are positive and defined, include:

$$
\text{CapRate}=\frac{\text{annual NOI}}{\text{stated property value}},\qquad
\text{CashOnCash}=\frac{\text{annual pre-income-tax cash flow after debt and capital spending}}{\text{stated cash invested}}
$$

The cash-invested basis includes the stated acquisition, closing, initial improvement and reserve contributions; added contributions must be disclosed. The numerator's capital-spending convention is explicit because cash-on-cash conventions vary. Neither ratio includes all terminal appreciation or captures the timing of contributions.

For a time-sensitive comparison with cash flows `CF_t` and an explicit monthly discount assumption `q > -1`:

$$
NPV=\sum_{t=0}^{n}\frac{CF_t}{(1+q)^t}
$$

Initial equity contributions are negative; distributions and net exit proceeds are positive. Period cash flows use the same tax basis and include reserve release only once. Irregular dated flows require the corresponding time fractions. NPV is conditional on the discount assumption, not an observed market return. Primary comparison outputs remain the full monthly ledger, net worth and liquidity rather than a single ratio.

### 5.11 Inflation and historical housing comparisons — F01–F12, F25

For a nominal value measured at `t` and a compatible CPI series:

$$
\text{RealValue}_t=\text{NominalValue}_t\frac{CPI_{base}}{CPI_t}
$$

For future constant assumed annual inflation `i`, a value after `n` months is divided by `(1+i)^(n/12)`. The exact annual real return is `(1+R)/(1+i)-1`, rather than simply `R-i`. Future inflation is an assumption; CPI is an index, not a personal spending forecast.

Historical change for compatible positive measurements is `x_t/x_(t-k)-1`. Monthly year-over-year change requires the corresponding month one year earlier; a complete monthly 12-month comparison window contains 13 observations. Missing/zero denominators produce an unavailable percentage. I will preserve source units, rent definitions, housing segments and adjustment choices, rather than treat policy rent, asking rent, surveyed rent and indexes as interchangeable.

### 5.12 Deterministic stress cases — F29–F30

Stress scenarios change specified inputs on specified dates and rerun the same ledger. Examples include an explicit income interruption, a one-time repair bill, a vacant unit, higher assumed inflation or a market drawdown `s`:

$$
V_{after}=V_{before}(1-s),\qquad 0\leq s\leq1
$$

A drawdown applies once at the declared time, not every future month unless requested. A fixed-rate mortgage does not reprice because a stress assumption raises market rates; only a new loan, refinance or actual reset terms change its payment. Vacancy losses are applied once through the rental calculation.

The outputs compare reserve exhaustion, deficit months, goal delays, debt and ending balances. Low/base/high paths are user-defined alternatives, **not statistical confidence intervals or estimated event probabilities**.

## 6. Predicting the future — deferred research

My earlier proposal included evaluated rent/home-value forecasts and Monte Carlo outcome probabilities. **F32 is deferred.** There is no completed forecasting model or calibrated probability engine in the current application. Historical charts, deterministic growth assumptions and the stress cases above remain in the retained design.

If forecasting returns in a separately authorized phase, I would define a specific target, geography, segment and horizon; preserve publication dates and historical vintages; and use walk-forward evaluation against a last-value baseline. A model must be evaluated on information available at each forecast origin. Revised history cannot silently stand in for what was known then.

For observed values `y_i` and predictions `yhat_i`, basic held-out error measures are:

$$
MAE=\frac{1}{n}\sum_{i=1}^{n}|y_i-\hat y_i|,\qquad
RMSE=\sqrt{\frac{1}{n}\sum_{i=1}^{n}(y_i-\hat y_i)^2}
$$

I would also check bias and interval coverage by horizon and geography. A regional forecast still would not establish the future price of a particular property. Keeping those research requirements documented does not make forecasting an active feature or justify a probability of success today.

## 7. Accuracy, privacy and tests

I want a result to be traceable to its actual inputs. Planned scenario revisions will freeze financial facts, assumptions, source releases, units and engine/convention versions. Editing a hypothetical scenario must not silently edit the person's real baseline.

The future engine needs checks for cash/debt reconciliation, zero-interest loans, final payoff, fees, contribution timing, purchase/sale transfers, dividend treatment, rental reserves, equal starting resources and missing-input behavior. Those calculation tests will be part of engine implementation; the formulas in this README are not executed financial software.

Existing evidence is kept separately:

| Check | Recorded status and limits |
| --- | --- |
| Foundation and B1/B2 application integration | Historical executed results in [F0](docs/implementation/F0_VALIDATION.md), [B1](docs/implementation/B1_VALIDATION.md) and [B2](docs/implementation/B2_VALIDATION.md) validation reports; not a new test of today's running stack |
| Consolidation pipeline | **PASS:** 114 tests in the recorded post-relocation run |
| Canonical table-file validation | **PASS:** 24 files checked for catalog/type/key/relationship requirements; see [SQL-ready validation](docs/data/SQL_READY_VALIDATION.md) |
| New table-file PostgreSQL/PostGIS integration | **NOT RUN:** proposed migrations, new adapter, live constraints/import and publication still need isolated integration |
| Financial engine, full customer UI and evaluated forecasts | **NOT IMPLEMENTED:** no completed results are claimed |

For private customer features I plan owner-bound access checks, protected sessions, deployment HTTPS, private evidence storage and export/erasure controls. The browser should never receive database credentials or source API secrets. Those workflows require implementation and tests beyond the existing framework foundations.

## 8. What I want to learn from this project

This project combines **React UX**, **Django**, **PostgreSQL**, **Python data engineering** and **financial mathematics**. The most interesting part for me is whether I can understand what the data measures, preserve its limitations, test the calculations and explain how different assumptions change a decision.

The scope has grown from a household-planning proposal into a documented set of household, investment and named-property comparisons. I want to build those on a reliable ledger and verified inputs before adding forecasting or more specialist products.

## 9. Running the current project

Run commands from this repository root. Use Docker Desktop with Linux containers and Docker Compose v2.23 or later. The initial image/dependency build needs network access; startup does not collect provider data.

Create the local environment file once:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

The example contains local classroom defaults and works after copying or renaming it to `.env`. Keep the settings on your local machine.

To start core services:

```powershell
./scripts/start.ps1
# Reuse built images:
./scripts/start.ps1 -NoBuild
```

On Bash, use `bash scripts/start.sh` or `bash scripts/start.sh --no-build`. Use `-SyncPrepared` on PowerShell or `--sync-prepared` on Bash to stage the B2 compatibility bundle. Customer activation is a separate [reviewed publication step](docs/architecture/simulation/PUBLICATION_DECISION_LOG.md).

```powershell
docker compose up --build -d --wait --wait-timeout 180
docker compose ps -a
docker compose logs --tail=100 api migrate pgadmin
```

| Service | Default local address | What is available |
| --- | --- | --- |
| React / Vite | http://localhost:5173 | Financial Simulator and saved scenarios |
| Django liveness | http://localhost:8000/api/health/ | Application health |
| Django readiness | http://localhost:8000/api/ready/ | Database connectivity check |
| pgAdmin | http://localhost:5050 | Database administration using local `.env` credentials |
| PostgreSQL | `db:5432` within Compose | Persistent application database; no host port published |

The `migrate` job applies existing migrations after the database is healthy. It does not load the new SQL-ready files. pgAdmin registers the default `northstar` database/user; if those environment values change, update the registered connection as well.

### Classroom account

After starting the local stack with `DJANGO_DEBUG=true`, run this command once
per database to create the fictional classroom workspace:

```powershell
docker compose exec -T api python manage.py seed_classroom_account
```

On the local sign-in page, select **Use classroom account** to open the saved
scenarios for `CS3620_Profil_test`. Select **Lehi townhome: keep renting or buy**.
The account has a completed
profile, $24,000 in savings, and three saved projections that start with the
same finances. Housing prices and loan terms are illustrative inputs.

### Which data Docker uses

In local debug mode, **Housing Explorer → Install research data** detects the
canonical import ledger and local table manifest. The example is available
without an import at `http://localhost:5173/example`. Copy or rename
`.env.example` to `.env` before starting the stack.

The complete portable `data.zip` contains the `data/` directory, including
the sealed table files and the evidence the importer needs. For a manual
install, extract it at the project root and run the host command with Python
3.11 or newer:

```powershell
python scripts/install_market_data.py
```

The classroom defaults include the complete ZIP's Drive file ID, size,
checksum, and installer operator `CS3620_Profil_test`. The host helper uses
the Drive link without an interactive Google login. If the ZIP changes, update
its file ID, size and SHA-256 together.

Start with `./scripts/start.ps1` on Windows. The script starts the installer
when the operator is configured. With Bash, start the app and run
`python scripts/install_market_data.py --serve` in a separate terminal.
Sign in and choose **Download and install**
or **Install local data** in Housing Explorer. The host helper needs at least
40 GiB free after allowing for the download and extraction. Check the Docker
Desktop backing drive if you moved it. Progress shows download bytes,
verified files, and committed tables. Restarting the worker resumes an
interrupted request. The import installs research data. Market history still
depends on approved customer publications.

- **`data/sql_ready/`** contains the canonical local export. The explicit `canonical-data` Compose profile mounts the data read-only for the canonical importer. The normal startup graph is database, migrations, API, and frontend.
- **`market_import_drop/`** is the existing B2 compatibility bundle. The optional `market-sync` service mounts it read-only at `/imports`. Missing input is reported as `NO_INPUT` and an identical accepted bundle as `NOOP`.
- All data files stay local and outside Git and the Docker build context. Source and preparation code, contracts, and documentation remain project files.

The [completed canonical import report](docs/database/IMPORT_RESULTS.md) records the retained import. The [Simulation data audit](docs/architecture/simulation/DATASET_UTILIZATION.md) records current publication and geographic eligibility.

To stop and remove containers while keeping database/artifact volumes:

```powershell
docker compose down
```

**`docker compose down -v` also deletes the named PostgreSQL, pgAdmin and market-artifact volumes.** It leaves host files such as `data/sql_ready/` intact, but it is not the normal shutdown command.

### Useful checks

```powershell
# Validate Compose configuration without starting services:
docker compose config --quiet

# With the stack running:
docker compose exec -T api python manage.py check
docker compose exec -T api python manage.py test -v 2
docker compose exec -T api python manage.py makemigrations --check --dry-run
docker compose exec -T frontend npm run typecheck
docker compose exec -T frontend npm run build

# With the existing Python pipeline dependencies available, from the root:
python -B data_pipeline/consolidate.py validate
```

The last command validates local table files without importing PostgreSQL. Pipeline setup and tests are documented in [`data_pipeline/README.md`](data_pipeline/README.md); current importer operations are in [`IMPORTER.md`](backend/apps/market_data/IMPORTER.md). These commands are instructions, not claims that they were rerun for this README edit.

## 10. Documentation files

- [Codex engineering framework](docs/ai/README.md) — skills, reviewer roles, quality commands and validation evidence.
- [UI design system](docs/architecture/frontend/design-system/DESIGN_SYSTEM.md) — tokens, shared components and Builder adaptation.

- [Current feature scope](docs/implementation/CURRENT_FEATURE_SCOPE.md) — the 22 retained conditional scenario specifications.
- [Deferred features](docs/implementation/DEFERRED_FEATURES.md) — the 10 optional specifications and their re-entry gates.
- [Implementation entry point](docs/implementation/START_HERE.md) — existing phases and authorized boundaries.
- [PostgreSQL architecture](docs/architecture/postgre/README.md) and [global ERD](docs/architecture/postgre/GLOBAL_ERD.md) — canonical schema and relationships.
- [Financial input and snapshot contracts](docs/architecture/postgre/SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md) — reproducible inputs, origins and missing-data handling.
- [Consolidation report](docs/data/CONSOLIDATION_FINAL_REPORT.md) and [source inventory](docs/data/FINAL_SOURCE_INVENTORY.md) — held data and recorded checks.
- [SQL-ready file guide](data/sql_ready/v1/README.md) and [file contract](contracts/sql_ready/v1/README.md) — canonical table-file format and limitations.
- [Next PostgreSQL task](docs/data/POSTGRESQL_HANDOFF.md) — schema prerequisites, staging and integration requirements.
- [Data pipeline](data_pipeline/README.md) and [B2 importer](backend/apps/market_data/IMPORTER.md) — separate file preparation and application import workflows.
- [Prototype screenshots](docs/screenshots/) — four customer-interface examples with synthetic data.
