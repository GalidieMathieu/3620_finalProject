# 05 - Market-data to Simulation domain interfaces

## Dependency rule

`Simulation -> Market-data query service` is allowed. `Market-data -> Simulation` and `Market-data -> Customer private finance models` are forbidden. All shared market observations are public-domain-context records, not user-owned financial records. Customer authorization remains handled by Customer/Simulation services.

```text
Customer domain (private baseline) ----> Simulation domain
                                            |
                                            | MarketDataQueryService (read only)
                                            v
                                     Market-data domain
                                            |
                                            v
                                 active validated release in PostgreSQL
```

Do not parse Zillow CSV, call Zillow/FRED, or access `DataArtifact` from a financial-calculation request.

## Public internal service

Target location: `market_data.services.query.MarketDataQueryService`.

### Required operations

1. `get_history(selector, start_date, end_date)`
   - Retrieve a **single unambiguous** active published series.
   - Inclusive date interval, ascending dates, no interpolation or filled zeros.
   - Return provenance/coverage metadata and explicit missing intervals.
2. `get_latest_observation(selector, as_of_reference_date=None)`
   - Latest observed value within current publication, at or before requested reference date when supplied.
   - `None` means latest available observed date, not a prediction.
3. `get_available_series(dataset_code=None, metric_code=None, geography=None)`
   - Advertise available published series and exact identity/methodological choices.
4. `get_release_metadata(dataset_code=None, release_id=None)`
   - Return publication, verification, retrieval, date coverage and source details.
5. `get_history_as_published(selector, published_at, start_date, end_date)`
   - Select a release from **Northstar's recorded publication events** as of timestamp, then query that snapshot.
   - Do not imply that Northstar reconstructs vintages before it started collecting data.

Use explicit selectors containing dataset, metric, geography namespace/external ID/version, frequency and variant/segment/adjustment. A query with multiple plausible series must raise an ambiguity error, not pick a random first match.

## Typed records (design contract, not code)

### `MarketSeriesSelector`

- `dataset_code`: stable dataset identity (and source disambiguation if necessary).
- `metric_code`: exact measurement.
- `geography_namespace`, `geography_external_code`, `boundary_version`.
- `frequency`.
- `segment_code`, `seasonal_adjustment`, `methodology_code`, where applicable.
- Any internal `series_id` path must be validated against exact published series identity and not blindly trusted from external clients.

### `MarketObservationValue`

- `reference_date`: date.
- `period_start` and `period_end`: optional dates/interval bounds.
- `value`: Python `Decimal`.

### `MarketSeriesResult`

| Field | Meaning |
|---|---|
| `dataset_code` | Exact dataset ID/code |
| `metric_code` | Exact measurement |
| `geography` | Namespace, source ID, level, name, boundary version |
| `frequency` | Monthly/weekly/etc. |
| `segment_code` | Exact housing segment or `not_applicable` |
| `seasonal_adjustment` | Adjusted/unadjusted/etc. |
| `methodology_code` | Series variant |
| `unit` | USD, USD/month, index points, percent, etc. |
| `observations` | Ascending `MarketObservationValue` sequence |
| `missing_periods` | Explicit absent periods within requested range |
| `release_id` | Exact snapshot used |
| `source_name`, `source_url` | Provenance and citation details |
| `source_published_at` | Optional, only verified publication time |
| `first_seen_at` | Northstar first acquisition |
| `activated_at` | Northstar publication event timestamp |
| `data_kind` | Always `observed` for this service |

Include per-observation typed `observation_metadata` where required by source (e.g. ACS margins of error), without leaking raw internal storage paths. Do not return Pandas DataFrames as the cross-domain interface. If DRF endpoints are added later, serialize Decimals consistently as strings and document numeric/units semantics. No public REST endpoint is required in this phase.

## Queries the service must eventually support

### Home values

`get_history(ogden_zhvi_selector, 2020-01-01, 2026-09-30)` returns validated monthly published Ogden **metropolitan** typical home values, not a particular Ogden ZIP or home listing value.

### Rent

A ZORI request is **not available** until its prepared dataset has been imported and published. Return explicit `NoPublishedMarketData` or equivalent; do not guess rent from home value.

### Mortgage rates

Future published Freddie Mac PMMS 30-year fixed-rate observation with actual weekly date, national geography and percentage-point rate convention. It is not a lender quote or customer's approved financing.

### CPI

Return actual sourced CPI index observations. Inflation rates derived from CPI require a separately named calculation and explicit time basis. Do not disguise transformations as observed index levels.

### Additional historical indicators

Compute selected indicators **outside** the persisted observation table, or in a future documented derived-data domain after requirements justify it. For example:

`12-month change = V[t] / V[t-12] - 1`

Require both dated observations; if one is missing, return unavailable. Do not substitute an adjacent observation or extrapolate automatically.

## Four data classes that must remain separate

| Category | Example | Owner | First-phase action |
|---|---|---|---|
| Observed | Zillow monthly ZHVI value | Market-data | Persist and publish |
| Calculated historical indicator | Last 12-month ZHVI growth | Query/analysis helper | Optional documented pure calculation; do not persist as observation |
| User scenario assumption | 3% annual home appreciation | Simulation / Customer | Outside market-data import scope |
| Evaluated forecast | Model-estimated ZHVI for next 12 months | Future forecasting feature | Do not implement |

A forecasting interface may eventually cite its input release IDs, training cutoff, evaluation window, model version and forecast horizon. None of these forecast implementation details belong in phase one migrations.

## Error contract

| Condition | Expected typed error/result |
|---|---|
| Unknown dataset/metric/source series | `UnknownMarketSeries` |
| Unsupported geographic identity | `UnsupportedGeography` |
| Multiple series satisfy a broad selector | `AmbiguousMarketSeries` |
| No validated release currently published | `NoPublishedMarketData` / `not_ready` |
| Source currently stale or last refresh failed | Serve permitted last-known validated data with explicit `stale`/failure status; never silently claim fresh |
| Requested observation date missing | Explicit missing entry / no value (never 0) |
| Historical publication timestamp outside known history | `HistoricalReleaseUnavailable` |

Stable exceptions may use project-conventional naming, but distinguish these categories. Do not leak SQL exceptions, access tokens, local raw-file paths or internals to users.

## Repository behavior and efficiency

- Query only the active release through indexed `(release, series, reference_date)` filtering.
- Apply sane date limits/pagination to any eventual public endpoint.
- Never mix two different series with distinct geography/segment/methodology without explicit caller action.
- No unreviewed fallback from city to metro, county to metro, ZIP to ZCTA, or ZHVI to HPI.
- If a broader area is explicitly chosen, label it as such in result metadata and UI.
- Use typed service results; do not overengineer an ORM repository hierarchy.

## Contract acceptance

- Query a pinned Ogden monthly range through Django without loading any CSV.
- Return correct source, unit, geography, segment, adjustment, release and publication metadata.
- Query empty periods and unsupported geo levels without invented values.
- Reject ambiguous series selection.
- Verify rejected/unpublished releases cannot appear in normal results.
- Verify `get_history_as_published` returns only Northstar-recorded historical publication snapshots.

## Importer boundary and readiness

This query service sees only records published by the prepared-data importer described in sections 04 and 12. A missing `manifest.json` or failed startup sync does **not** directly alter prior published data. Missing first-time data returns `not_ready`; no external network call or market-data transformation occurs in the request path. The geographic scope for local user queries follows the verified versioned allowlist, not a mere metro label.
