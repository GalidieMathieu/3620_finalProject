# 06 — Backend-first roadmap after data import

## B3 — Market-data read services and API

- Implement a typed `MarketDataQueryService` that reads **only active, validated published** observations and returns source, release/version, definition, date/frequency, native units, geography, scope, available periods and warning/fallback information.
- No direct raw CSV access in HTTP requests; no silent locale-specific proxy. A caller must request a geography/metric/period and see when a metro or national fallback is used.
- For first API design, consider `GET /api/market/coverage/`, `GET /api/market/series/`, and `GET /api/market/datasets/` — these paths are **proposals**, not pre-existing endpoints. Validate schema with frontend before locking.
- Return market-not-ready/series-not-found statuses rather than fabricated zeros. Pagination and date range limits; careful caching (only if needed and release-keyed).
- Existing 71,501 research data rows are small enough for PostgreSQL; no ClickHouse, Kafka, Redis or partitioning required at this stage.

## B4 — Customer domain

- Account creation/login, goal-oriented onboarding, user finances, debts, fixed/variable expenses, income/paychecks, current savings, emergency fund, assumptions and saved scenarios.
- Authentication/session/security choices follow the existing project, not automatic inventions. Never expose another user's values; tenancy/authorization tests required.
- Source datasets are shared public market context; personal finances must not be stored in Market-data tables.
- Bank sync via Plaid and 2FA can be deferred; do not make them blockers for MVP.

## B5 — Simulation domain

- Deterministic interest/debt amortization, rent-versus-buy costs, scenario budgets, savings/debt plans, compounding and real-vs-nominal assumptions; precision, time bases and units must be explicit.
- Financial safety (emergency fund and obligations) comes before promising optimistic investment outcomes.
- Inject validated Market-data via internal service; no direct re-query of Zillow or business logic inside Pandas import code.
- Property tax **cannot be exact** without tax-area mapping; use user-provided estimate or clearly labelled conditional estimates until unblocked.
- Historical growth is not a forecast. Forecast evaluation (naive/seasonal baselines, rolling backtests, leakage and vintage limitations) belongs to separate research phase, not auto-generated live simulator values.

## U1 — Real frontend features last

- Reuse prior React/screenshots if actual source is supplied; the initial root only needs a minimal Vite shell.
- Develop dashboard, finance onboarding, scenarios and local housing views against stable DRF contracts; never treat screenshot demo values as real bank or market data.
