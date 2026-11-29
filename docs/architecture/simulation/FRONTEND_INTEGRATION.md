# React integration handoff

Use the [version-one API contract and manual baseline example](README.md). All paths below are relative to `/api/simulation/v1/`. Use same-origin cookies and the Customer session CSRF token for private methods. Public market GETs take market identifiers only.

## Discover history and methods

1. Request `GET capabilities/` for supported metric keys, assumption modes and forecast horizons.
2. Request `GET market/series/?kind=home_value`. Optionally include `geography_id`, an ISO date in `as_of`, or the previous response's `next_after` cursor as `after`. An empty page may still have a next cursor. Use the service's geography label, namespace, measurement unit, frequency, adjustment, segment and boundary version. Treat identifiers on the new market endpoints as strings.
3. Use `GET market/latest/` with `kind`, `series_id` and the exact local `geography_id` where required. `as_of` defaults to the current date. For national benchmarks, submit `kind` and `series_id`.
4. Use `GET market/history/` with the same identity plus `start_date`, `end_date` and `as_of`. All values are ISO dates. The window is inclusive, at most 30 years, and ends on or before `as_of`. The backend returns `series`, `observations`, `indicators` and `historical_assumptions`. Gaps are explicit. For an optional aligned comparison add `benchmark_kind`, `benchmark_series_id` and, if local, `benchmark_geography_id`. With CPI as the benchmark, the backend also returns matched inflation-adjusted values and their base period.
5. Use `GET market/forecast/` with the same required series and window parameters. The result contains the release and either a precomputed artifact or an unavailable reason. Show 3-, 6-, or 12-month horizon, origin, model version, validation and holdout metrics, and limitations. Display unavailable prediction intervals as unavailable. The operator evaluates forecasts offline.

Keep observation levels, indicators, real values, and forecasts as distinct display series. CPI and HPI are index levels. PMMS is reported in percentage points, while growth rates and loan APR input are fractions. Monthly and quarterly growth indicators label their periods and bounds. Label historical percentiles as descriptive and stress cases as hypothetical.

## Create and compare projections

Start with the manual preview example in the API contract. Pass the original configuration to `POST preview/` or `POST run/`. Maintain a local draft of the exact user inputs. For future Customer integration, populate `baseline` from an authenticated service, keep recurring expenses exclusive of the separately modeled housing and debt fields, and avoid placing the same opening funds into multiple accounts. Model outstanding home and rental holdings explicitly. Populate household facts from the authenticated Customer service or the user's own inputs.

Add selections to `scenario.historical_assumptions` to derive growth. Set the exact source geography in `scenario.geography_id` for local series.

```json
{
  "historical_assumptions": [
    {"kind": "home_value", "series_id": "12345", "tier": "central", "lookback_years": 10},
    {"kind": "inflation", "series_id": "54321", "tier": "high", "override": "0.03"}
  ]
}
```

The IDs above are placeholders. Use discovered IDs. `growth` remains the manual starting point and fallback. Omitted legacy growth fields default to zero. Display the `growth_provenance` effective rates, overridden values, methodology, selected series and release, and why a fallback was used. Use `scenario.references` for display context.

For an evaluated forecast add `"method": "evaluated_forecast"` and `"forecast_horizon": 3` to a selection. Forecast application requires the origin to be one month before the model start and an artifact for the exact history window. The selected rate applies for the recorded number of months and then reverts to the manual `growth` rate. The artifact's evaluated method and effective rate are in `growth_provenance`. An unavailable artifact leaves the manual fallback in effect. `override` applies an editable manual rate to the whole projection.

For a comparison, replace `scenario` with `scenarios` and share the baseline, start date, horizon and manual growth. Give each scenario a unique `key`. For example, pass a `rent` configuration, a `buy` configuration with a `home`, and a `scheduled` configuration with the same home and `purchase_month: 37`. Add dated `allocate` rules or an investment withdrawal to represent financing the later purchase. Use `differences_from_first` for the backend's computed changes, and check `same_effective_growth` and `same_growth_methods` before labeling alternatives as like-for-like.

Within one plan a `sell` event and a later `purchase` event with a new `home` can upgrade the primary residence. The sale returns the household to renting until a subsequent purchase. Separate rental purchases use `rental_purchase` with `property_key` and `home.rental_income`. A rental sale uses `rental_sell` with that key. A rental operating assumption change uses `rental_terms`, with either a rental key or `primary`.

The rental terms include `monthly_rent`, `vacancy`, `management_fee_rate`, `monthly_repairs`, and `monthly_capex`. `management_hours_monthly` is optional. Set a stated `selling_cost_rate` for properties offered for sale. Portfolio accounts accept asset keys, asset classes, weights summing to one, and `annual_return` before the stated fee and tax drag. Use zero drag fields to model an already-net return.

## Timeline, risk and purchase feasibility

- Display `opening` at time zero and `timeline[]` month ends in order. Use the provided wealth, accessible liquidity, property equity, debt, housing bills, rental operation, contributions, fees, shortfall, and inflation-adjusted fields. Keep asset and liability lines separate. `net_worth_reconciliation_error` is zero for returned rows.
- Use `purchase_attempts` and `timeline[].events` for dated changes. `purchase-timing/` adds a list of candidate months to one preview configuration. Show the required cash, financing outputs, constraints, and distinct earliest feasible and sustainable months. Display a null earliest month as ?No qualifying candidate?. For a buyer who rents for 18 complete months, use month 19.
- Use `POST sensitivity/` with `{"configuration": originalDraft, "cases": [...]}`. Each case has a unique `key` and can supply a partial `growth` object, `home` fields, a replacement `purchase_month` or additional dated `events`. Example case `{"key":"income-loss","events":[{"kind":"income_interruption","month":8,"duration_months":3}]}`. Show liquidity, cash-flow risk, leverage, concentration, financing and operational metrics separately. Report deltas as differences from the base case. Probability estimates are unavailable.
- Plot money and ratios from decimal strings, using a decimal implementation for exact formatting. Missing numerics use null or a typed availability result. Use provided values from the backend for all financial totals and forecasts.

## Save, revise and replay

Save the original editable draft with `POST scenarios/` and `{"name":"Buy later","configuration":draft}`. The returned identifier, revision and hash identify the run. The live output's `assumption_snapshot` contains effective values and may include internal forecast scheduling, so use your draft or the saved `configuration` for edits.

Use paginated `GET scenarios/` for the user's library, `GET scenarios/{id}/` for the latest revision, and `GET scenarios/{id}/revisions/{number}/` for one revision. Send name-only changes as `PATCH`, or send a complete replacement configuration with `PATCH` or `PUT`. Replay a selected revision via `POST scenarios/{id}/revisions/{number}/run/`. New runs return their stored timeline and original provenance. Duplicate a revision's latest scenario using `POST scenarios/{id}/duplicate/` and an optional name.

Handle 400 as field/input errors, 403 as a session or CSRF failure, 404 as an unavailable resource, 409 as an existing prerequisite or revision-engine conflict, and 429 as throttled market discovery. An eligible-data absence returns a 200 response with a typed unavailable reason. Keep draft values in private state across an authentication retry.
