# Northstar — Revised Market-data and Docker Architecture

**Revision:** 2026-11-08 · **Status:** Implementation specification; NOT a deployed application.

## What changed

This replaces the 2026-11-08 Market-data specification's internal downloader/parser with a **prepared-data importer**. A separate GPT-6 / ChatGPT Work workflow already owns collecting original sources, Python parsing, geographic filtering, validation and producing a `Northstar_Market_Data` ZIP. Django must **not reimplement** that collection pipeline.

The application runs under **Docker Compose** with PostgreSQL, a migration job, Django API, and React frontend. A repeatable `market-sync` job checks every delivered prepared dataset **at every supported startup** and imports only new/changed, validated versions. It can also be run manually while the application is online. Raw acquisition from the internet remains a separate, optional operation; the application must start without internet.

> The package is a **design + adaptation templates**. The user's actual Django/React repository was not attached and was **not inspected**. Docker templates, module paths, Python/Django versions, and commands require Codex Phase 0/1 adaptation before they can run. No deployment or real database import is claimed.

## Geographic scope — latest requirement

- Full **Weber, Davis, Salt Lake, and Morgan counties**.
- **Northern Utah County through the complete Provo area**, including Lehi, American Fork, Pleasant Grove, Lindon, Orem and Provo, plus other approved communities in that corridor. Do **not** treat all Utah County as covered; use a versioned official-boundary allowlist rather than an arbitrary latitude alone.
- National series (CPI/mortgage rates) are permitted as clearly identified **national benchmarks**.
- The four existing Zillow metro research histories—Salt Lake City, Ogden, Provo, Logan—remain research fixtures. **Logan metro does not mean Cache County is in the customer-facing local coverage.** A metro is never an exact city/ZIP estimate.

## Read in this order

| Order | File | Role |
|---|---|---|
| 00 | [Project context](00_Project_Context/README.md) | Source facts and scope |
| 01 | [Architecture](01_Recommended_Architecture/README.md) | Domains, data paths and lifecycle |
| 02 | [PostgreSQL schema](02_PostgreSQL_Schema/README.md) | 13 proposed entities, release/artifact model |
| 03 | [Django modules](03_Django_Module_Structure/README.md) | Importer, publisher, query service |
| 04 | [Prepared-data ingestion](04_ETL_Validation_Workflow/README.md) | Manifest checks, staging, import, sync |
| 05 | [Simulation interfaces](05_Simulation_Interfaces/README.md) | Published data reads only |
| 06 | [Implementation roadmap](06_Implementation_Roadmap/README.md) | Phase-by-phase Codex tasks |
| 07 | [Tests and acceptance](07_Tests_and_Acceptance/README.md) | Evidence-driven gates |
| 08 | [Decisions/open questions](08_Design_Decisions_and_Open_Questions/README.md) | Locked and pending choices |
| 09 | [Codex handoff](09_Codex_Handoff/README.md) | Prompts to start work now |
| 10 | [Traceability](10_References_and_Traceability/README.md) | Original product PDF versus proposed design |
| 11 | [Docker operations](11_Docker_Startup_and_Operations/README.md) | Startup, volumes, retry/refresh |
| 12 | [Prepared-data contract](12_Prepared_Data_Contract/README.md) | Exact handoff with GPT-6 dataset ZIP |
| — | [Change log](CHANGELOG.md) | Changes from initial architecture |

## Key decisions

1. **One PostgreSQL database**, one Django modular monolith. No ClickHouse, broker or microservice.
2. **External pipeline owns:** downloads, scraping where permitted, raw-source storage, transformations, source-specific data-quality reports and prepared exports.
3. **Django owns:** independent import verification, artifact checksums, geographic/metric consistency, immutable release storage, atomic publication and reads. It does not fetch providers during HTTP requests, migrations or backend startup.
4. **Every startup:** `scripts/start.sh` or `scripts/start.ps1` starts Compose services, runs migrations, then triggers one off-line prepared-data sync. Repeated imports must be no-ops. Invalid candidates **must not displace** the last good published version. The application can start even when import fails; the operator gets a warning.
5. **Refresh without restart:** `docker compose run --rm market-sync` imports every ready dataset currently in the configured import directory.
6. **Never assume the dataset ZIP is already available.** Empty startup is allowed with a clear `not_ready` market-data status; no fake observations.
7. **Metadata matters:** separate observation date, source published date (nullable), retrieval date, preparation version, import date and publication date.
8. **No implicit transformations:** never convert invalid or missing observations to zero, or equate metros with city/ZIP values.

## Designed startup

```text
scripts/start.sh OR scripts/start.ps1
  docker compose up -d --build
    db [healthcheck] ---> migrate [one-shot, required] ---> api + frontend
  docker compose run --rm market-sync [one-shot; independent of app readiness]
    --> discover /imports/manifest.json
    --> validate hashes + schema + geographic scope + release completeness
    --> stage -> compare -> publish valid new release(s)
    --> audit/log report; unchanged=NOOP; failure=preserve active version
```

Only **already prepared files** are checked on startup. Refreshing Zillow/FRED/Census on the network is an explicitly separate operation using the external pipeline, then another `market-sync` run.

## Implementation starting point

1. **Codex Phase 0:** inspect real repository and reconcile this spec with actual app/Compose paths, dependency versions and existing tables. No coding yet.
2. **Codex Phase 1:** adapt `integration_templates/` into the existing Docker setup; make DB + migrations + current Django/React boot from volumes; verify restarts **without** market data.
3. **Codex Phase 2:** implement Market-data schema and migrations, independent of incoming ZIP.
4. **Codex Phase 3+:** implement contract verification, staging/publication, startup sync and query services. Test using small **labeled synthetic fixtures only for tests**, never market data claimed to be real.

See the exact prompts in [`09_Codex_Handoff/README.md`](09_Codex_Handoff/README.md).

## Reference

The original product PDF remains included unchanged in `source_documents/` for traceability, but may reflect older geography and an earlier ETL design. The **latest user instructions and this revision take precedence** for implementation.
