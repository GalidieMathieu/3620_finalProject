# 01 — Recommended architecture (revised)

## Decision

Keep the existing **Django modular monolith, React frontend and one PostgreSQL database**. Do not deploy a second service/database just because the market-data preparation is a distinct responsibility. The GPT-6 dataset workflow runs as an **offline Python project**; it hands Django a versioned prepared-data bundle.

```text
OFFLINE / ON-DEMAND                                              RUNNING APP (DOCKER COMPOSE)
Official sources -> external Python pipeline                           React + TypeScript
                    |                                                        |
              collected raw files                                         Django REST API
                    |                                                        |
              validated prepared data ---> mounted /imports ----> Market-data import service
                    |                                            |         |
              source/quality manifest                             |         +--> DatasetRelease
                                                                 |               observations
                                                                check             |
                                                       source/hash/schema/geo   atomic publish
                                                                          |      |
                                                                    PostgreSQL <--+
                                                                          |
                                        Customer domain ------------> Simulation domain
                                                                          |
                                                                market query service
```

## Ownership boundaries

| Component | Owns | Does not own |
|---|---|---|
| External Python pipeline (GPT-6/Work output) | download, permitted scraping, source adapters, geographic filtering, metric-specific cleaning, QA, raw checksums, Parquet/CSV output, manifests | PostgreSQL releases, Django user accounts, HTTP requests |
| `market_data` Django app | prepared-bundle validation, record/series identity, persistent artifact registration, idempotent staging, release management, audit, query service | parsing provider CSV format, network scraping, personal finance data |
| Customer domain | personal profiles, savings, debt, goals, privacy | external market ingestion |
| Simulation domain | financial computation, scenario assumptions and choices | provider-specific source parsing, unpublished data |
| Docker Compose | process startup order, volumes, service health, one-off import orchestration | guarantees about external network source freshness |

## Two lifecycles, intentionally different

**Collection/Preparation (may require external access):** Audit source access and legal restrictions -> retrieve and preserve approved source bytes -> filter the local Utah geography -> normalize with source-specific rules -> generate real quality reports -> export immutable prepared data + manifest -> optionally package ZIP.

**Publication (no internet required):** Detect manifest on shared import mount -> verify hashes/path safety/contract -> register source/series/units/geography identities -> verify dataset completeness & compare prior release -> stage exact values -> apply database quality gates -> atomically activate eligible release -> record outcome. On a failed import, retain the last active release.

## Startup policy: two mutually compatible goals

- **Start anytime:** PostgreSQL + migrated Django + React must start even if prepared data are absent, incomplete, stale, or invalid. API market-read requests return explicit `not_ready` / `stale`, not fabricated fallback values.
- **Sync on each supported start:** the project start scripts run a **one-off import of all available prepared datasets**. It is safe to rerun because bundle/content hashes determine NOOP versus changed release. Running `docker compose up -d` directly starts the services but does **not guarantee a new import if services were already running**; use the documented start scripts for that guarantee.
- **Refresh anytime:** run `docker compose run --rm market-sync` to reprocess a newly copied ZIP/manifest without stopping the app.
- **Network refresh is separate:** invoke the external data pipeline explicitly or on a later scheduled workflow; never make backend readiness depend on Zillow, FRED, Census, etc.

## Release and version semantics

- A `MarketDataset` defines a comparable source product/scope (e.g. Zillow ZHVI middle-tier metro). **Every dataset is versioned independently**; multi-dataset ZIP is not a single atomic cross-source snapshot.
- Each `DatasetRelease` represents one validated **complete prepared snapshot** for that dataset. Snapshot identity includes **manifest/content fingerprint, scope, transform contract and preparation version**, rather than solely the raw CSV hash.
- Each release may cite **several raw/derived artifacts** (a Census dataset can involve multiple requests). `ReleaseArtifact` links them with role and checksum. Do not assume one raw file per release.
- Published observations are immutable. Revisions create a new release. Atomic pointer change with a publication event ensures queries see either the old or new complete dataset.
- Missing data are not zeros; keep missingness diagnostics in quality reports, not synthetic observations.

## Geographic policies

The customer-facing allowlist includes all Weber, Davis, Salt Lake and Morgan counties, plus approved northern Utah County communities through Provo. Preserve the original source geographic namespace and boundary version. The historical four-metro Zillow research baseline includes Logan and is **not** the user-facing geographical allowlist. National indicators are permitted but labeled `nation`.

Do not force city, ZIP, Census ZCTA, CBSA or tax-area identifiers into a common ID. Where spatial overlap is partial, document mapping/coverage and require explicit acceptance of a broader fallback. A metro result must not be silently presented as an exact ZIP result.

## Why PostgreSQL is enough

Only 1,219 populated observations occurred in the prior pinned four-region ZHVI analysis. Even substantially more monthly/annual local records are manageable in PostgreSQL with correct indexes, release scopes and bounded queries. ClickHouse, Kafka, Celery and additional microservices are not justified for this task.

## Operations, security and failure mode

- Docker named volume for PostgreSQL, separate volume for imported immutable artifacts; incoming ZIP directory bind-mounted read-only, never exposed to React.
- `.env` for local runtime configuration, never commit secrets; the import bundle cannot contain API credentials.
- Import command takes **trusted local prepared artifacts only**; reject symlinks, path traversal, unbounded file size and mismatched hashes. Limit resource use.
- Keep migrations separate from import. No network calls in Django startup hooks, signals, `save()`, or API views.
- Candidate failure is audited and cannot remove an active publication. Missing/unavailable datasets do not prevent the website from starting.
- Backups must include both PostgreSQL and registered artifact storage; Compose volumes survive ordinary `down` / `up`, but **`down -v` destroys volumes**.
