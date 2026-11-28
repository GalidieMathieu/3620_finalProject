# Market-data database and prepared importer — through Phase B2

This app implements the approved 13-entity schema from
[`docs/architecture/market_data/02_PostgreSQL_Schema/README.md`](../../../docs/architecture/market_data/02_PostgreSQL_Schema/README.md).
The B2 importer verifies local prepared bundles, stages complete releases and
publishes them atomically. Detailed operations, validation policy and recovery are
in [IMPORTER.md](IMPORTER.md). Provider acquisition and prepared-data conversion
remain in the independent Python pipeline. Market-data HTTP endpoints and financial
calculations are not implemented.

## Schema and lifecycle

- `DataSource`, `MarketDataset`: stable provider/product identity, URLs,
  configuration and checking metadata; dataset codes are unique within source.
- `Geography`, `MarketMetric`, `MarketSeries`: independent source geography
  namespaces/boundary versions, explicit units and unique source/semantic series.
  ZIP/ZCTA and metro/city remain distinct. Geography metadata does not infer parcel
  eligibility, local allowlist inclusion, or approval of Logan research for display.
- `DataArtifact`, `DatasetRelease`, `ReleaseArtifact`: SHA-256 byte identity,
  immutable private-store keys, preparation/contract versions, release fingerprint,
  and multiple ordered source/prepared/manifest/report references per release.
- `MarketObservation`: unique `(release, series, reference_date)`, finite
  `NUMERIC(34,18)`, optional source period bounds/row location and bounded JSONB
  supplementary metadata. Missing observations produce no rows; explicit zero
  values remain valid source values.
- `ImportRun`, `ValidationIssue`: per-attempt status, counts, timings and diagnostics,
  independent of immutable releases, recorded by the synchronization command.
- `DatasetPublication`, `PublicationEvent`: one active release per dataset,
  retained historical releases, atomic pointer/event changes and append-only history.

All relationships use `PROTECT`, including optional audit references. Identity
fields cannot be retargeted after creation. Units/boundaries/preparation identity
changes require new corresponding identities, not reinterpretation of old rows.
Source publication, artifact retrieval, first receipt, validation, import and
activation timestamps are stored separately without inferred publisher dates.

New releases start `pending`. Stage observations and all artifact associations
before finalization. A transition to `validated` requires `validated_at` plus
manifest/prepared associations with matching artifact kinds. Rejected and validated
releases are final: their descriptors, observations and associations cannot change.
Artifact rows and release records are retained; published historical observations
remain immutable even after another release becomes active. Transaction rollback
still discards an uncommitted candidate normally.

## Importer integration contract

Ordinary `save()` calls run Django `full_clean()`. Bulk operations bypass Python
validation, so PostgreSQL also enforces uniqueness, choices, JSON object/size,
finite values, periods, foreign keys, cross-dataset consistency and immutability.
Private store keys use canonical relative POSIX paths. No artifact files are copied
or source URLs fetched by these models. JSON metadata/configuration is capped at
16 KiB; Python validation additionally limits nesting to eight levels and rejects
credential keys. Large manifests/QA outputs belong in artifact storage.

The B2 importer independently verifies the unchanged
`northstar-prepared-data/v1` and 19-column `market-observations/v1` contracts, checksums,
actual bytes/path containment, geographical allowlists, completeness, source-specific
quality and eligibility. Database state `validated` is not a replacement for that
verification. An incomplete/blocked Utah tax source must never pass that future
quality gate. No real tax or other research dataset was seeded in B1. B2 actual
research-data results are in `docs/implementation/B2_VALIDATION.md` at the root.

The publication service follows this contract:

1. Enter `transaction.atomic()` and lock the existing `MarketDataset` row with
   `select_for_update()` before inspecting/creating its publication pointer.
2. Select a fully staged, validated candidate from the same dataset. Compute
   release fingerprints and identify idempotent/no-op attempts before publication.
3. Insert/update `DatasetPublication` and append `PublicationEvent` in that same
   transaction, using the **same `activated_at`** value. Either write order is supported.
4. The event's previous release must equal the latest event's new release; initial
   publication uses `reason=initial` and no previous release. Later updates/rollbacks
   retain history and cannot change the pointer to a pending/rejected candidate.
5. Commit. Deferred constraint triggers reject missing/mismatched pointer/history
   pairs. Triggers also serialize on the dataset for concurrent first publication.

The example caller in `tests/helpers.py` exists only for B1 tests. The B2 service
is `services/publication.py`; importing is `prepared_import/`, exposed through
`market_sync_prepared` / `market_import_prepared` and `market_status`. There is no
automatic rollback command. Failed candidates preserve the active release.

## Migrations and tests

- `0001_initial`: all tables, foreign keys, checks, unique constraints and indexes.
- `0002_integrity_guards`: 19 PostgreSQL triggers backed by eight functions, including
  cross-dataset guards, staging locks and deferred publication/history checks.
- `0003_exact_observation_precision`: widen the existing observation value column
  from `(24,8)` to `(34,18)` to preserve exact B1.5 decimals; refuse lossy reversal.

From the project root:

```bash
docker compose run --rm migrate
docker compose exec -T api python manage.py check
docker compose exec -T api python manage.py makemigrations --check --dry-run
docker compose exec -T api python manage.py test --noinput -v 2
```

Tests use synthetic fixtures in Django's separate `test_northstar` database.
They verify fresh migrations, existing-row preservation when reversing/reapplying
guards, schema introspection, direct SQL/bulk violations, historical immutability,
actual deferred commit failure and concurrent first publication. Do not substitute
SQLite for these PostgreSQL checks or point the test database at application data.
