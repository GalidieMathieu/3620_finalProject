# 03 — Backend Phase B1: Market-data relational schema

**Dependencies:** successful F0, actual Django project to extend. **No real dataset ZIP needed.** Use the approved `docs/architecture/market_data/02_PostgreSQL_Schema/README.md` as the authoritative model specification; do not invent a smaller schema because there are relatively few observations.

## Exactly 13 proposed models

`DataSource`, `MarketDataset`, `Geography`, `MarketMetric`, `MarketSeries`, `DataArtifact`, `DatasetRelease`, `ReleaseArtifact`, `MarketObservation`, `ImportRun`, `ValidationIssue`, `DatasetPublication`, `PublicationEvent`.

## Required invariants

- Stable dataset/series identity, measurement unit and source geography namespace; geographic codes, type and boundary version are not interchangeable.
- One active published release per dataset, not per global ZIP; publication row and event changes are transactionally consistent.
- A `DatasetRelease` has **many immutable artifact references** via `ReleaseArtifact`; do not reintroduce the old mandatory single raw CSV pointer.
- Each nonmissing observation is `(release, series, reference_date)` unique and has source-defined unit/frequency and historical period bounds. Typed Decimal storage must reject non-finite values.
- Same-dataset rule for observation release vs series and active publication vs release (model/service guards plus DB-level enforcement if warranted).
- Preserve source-published timestamp (nullable), retrieval timestamp, pipeline preparation version, import timestamp and Northstar publication timestamp as *different facts*.
- `MarketObservation` includes typed or bounded supplementary metadata for ACS MOE, FHFA standard error, suppressed/sentinel codes, and source adjustments; never replace source definitions.
- Current local application geography (county/city/ZIP/ZCTA) is separate from metro research or national benchmark scopes. Display suitability is not an exact address boundary.
- Keep private customer models independent; avoid unnecessary cross-domain FKs.

## Tests and gate

Run `makemigrations --check`, `migrate`, `check`, PostgreSQL constraint/unique/FK tests, proper `on_delete` handling, Decimal/date validation, historical release retention, and concurrency design review. Migrations must work from a clean volume and an existing migrated volume. No imported datasets or fake production market records.
