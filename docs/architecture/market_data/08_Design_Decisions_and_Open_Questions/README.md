# 08 — Locked decisions, unresolved questions and risks

## Accepted architecture directions

| Choice | Direction |
|---|---|
| Database | One PostgreSQL instance; existing Django modular monolith; no ClickHouse |
| External data pipeline | GPT-6/ChatGPT Work builds collection, permitted scraping, Python transformation, source quality reports and final ZIP |
| Django Market-data | Imports **prepared**, checks hashes and contract, stages/publishes/releases, audit and read service |
| Docker | PostgreSQL DB, one-shot migrate, Django API and React frontend; one-off prepared-data sync |
| Startup | Always available without external network or data; startup scripts run every available local bundle through an idempotent sync |
| Refresh | Dedicated `docker compose run --rm market-sync` operation; provider download separate |
| Geographic scope | All Weber/Davis/Salt Lake/Morgan counties + northern Utah County through Provo, official boundaries/allowlist |
| Historical metro research | Four Zillow metros includes Logan, but does not authorize Cache County for local product |
| Provenance | Persistent immutable artifacts, source hashes, prepared version, DatasetRelease and publication events |
| Import safety | Complete snapshot per dataset, validation gate, atomic publication, previous release retained on error |
| Metrics | Explicit units, seasonality, vintage, segment, geography, observation period |

## Changes relative to previous 12-table plan

- Replace `RawArtifact` with `DataArtifact` (raw, prepared, report, manifest) and add `ReleaseArtifact` many-to-many link; 13 entities proposed.
- `DatasetRelease` no longer assumes one raw file; it uses a fingerprint that includes prepared content and preparation version.
- Remove Django's `downloader.py`, `zillow_zhvi.py` adapter and normalization ownership. Their true home is the external Python pipeline.
- Shift initial Codex order: Docker foundation early, then DB schema and prepared-bundle importer, then running sync on supported app startups.
- Update approved geographies; no blanket Utah state filter.

## Questions Phase 0/contract audit must resolve

1. **Existing repository:** Actual Django project root, installed app names, versions, database settings, Python dependency manager, React directory, scripts and Docker files. None were supplied in this request.
2. **Actual prepared ZIP:** Has the GPT-6 pipeline emitted the required `manifest.json`, per-dataset paths and sha256 metadata? If not, add a thin packaging/export conversion to the external pipeline, rather than duplicating source parsing in Django.
3. **Official boundary definition:** Confirm approved northern Utah County municipalities/partial ZIPs through Provo and boundaries. A city can straddle counties; do not infer boundary inclusion from display names alone.
4. **Artifact retention:** Whether to retain all original raw bytes permanently or keep hashes+source metadata for sources with storage/licensing limits. Default: keep when permitted; no unbounded dumps.
5. **Prepared format:** Support strict CSV initially; Parquet optional when `pyarrow` is available and repository supports it. Do not let optional Parquet prevent startup.
6. **Model integrity:** Whether existing migrations already define overlapping source/geography/market-data models. Integrate rather than duplicate.
7. **Startup UI:** Exact API readiness endpoint and frontend handling when market-data absent (e.g. `not_ready`, per-dataset `stale`).
8. **Bulk release size:** Snapshot duplication is acceptable at current scale; revisit only if measured need arises.
9. **Local credentials:** Existing environment/secrets conventions for Postgres, Django and external pipeline; never package secrets in ZIP.
10. **Source use terms:** Noncommercial does not automatically authorize scraping, redistribution or rehosting; follow source-specific access terms.

## Key hazards and protections

- **One-off importer blocks web:** Do not make `api` depend on successful market-sync; only on successful migrations.
- **Docker startup repeated:** `docker compose up` alone does not guarantee rerun of an exited one-shot sync when app is already running. Use `scripts/start.*` wrappers plus `run --rm market-sync`.
- **Dataset ZIP changes while reading:** Write extracts to a staging directory, fsync/atomic rename when possible; importer operates against immutable input snapshot and validates checksum.
- **Partial source feed overwrites full snapshot:** Disallow partial replacement; pipeline must assemble a complete dataset version or a future explicitly scoped release policy.
- **Source changed but values unchanged:** Retain relevant artifact provenance, avoid unnecessary publication-pointer churn, and document the chosen release identity policy.
- **Source historical revisions:** Northstar acquisition dates cannot reconstruct earlier provider vintages that were never archived.
- **Local geography mismatch:** Do not turn metro-level observation into exact Provo ZIP value; require explicit labeled fallback if allowed.
- **Multi-dataset ZIP:** Each dataset publishes independently. An all-or-nothing cross-dataset batch is not currently promised.
- **Data storage:** `docker compose down -v` destroys named volumes; maintain backups and never use it in routine restart scripts.

## Change control

If repo evidence contradicts planned paths or configuration, record the concrete conflict in Phase 0 and modify the spec narrowly. If data ZIP differs from section 12, update its **external export contract** first; do not silently alter semantic units, geography or source-methodology fields. Record ADRs when changing release granularity, publication gate, source vintages or rollback policy.
