# Codex implementation prompt — B1: PostgreSQL Market-data model foundation

Continue **the existing, verified F0 Northstar repository**. Read `docs/implementation/03_B1_SCHEMA_SPEC.md` and `docs/architecture/market_data/02_PostgreSQL_Schema/README.md`. Inspect current migrations and models before editing.

Implement **exactly the approved 13 Market-data entities** (DataSource, MarketDataset, Geography, MarketMetric, MarketSeries, DataArtifact, DatasetRelease, ReleaseArtifact, MarketObservation, ImportRun, ValidationIssue, DatasetPublication, PublicationEvent) with PostgreSQL numeric precision, source/provenance metadata, uniqueness, indexes, immutable-release semantics and correct FKs. Include full migrations and meaningful PostgreSQL tests. Preserve Customer/Simulation domains. Do not create collectors or importer yet; do not load current research CSVs. Do not replace missing data with zero. Release supports multiple artifacts, one active published release per dataset, and future locked publication.

Execute Django checks, migration tests from clean and current DB states, constraint tests, and confirm Docker services still start. Report evidence and stop after B1.
