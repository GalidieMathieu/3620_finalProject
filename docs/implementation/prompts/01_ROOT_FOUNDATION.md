# NORTHSTAR — Codex Phase F0: Complete and verify the project foundation

Act as a senior full-stack engineer, Django/DRF developer, PostgreSQL engineer and Docker specialist.
**Implement and test actual project files; do not propose another redesign.**

## Existing workspace (do not reorganize)

I have already extracted one combined package directly to the **Northstar/** root.
The root layout is final and already contains `backend/`, `frontend/`, `data_pipeline/`, `data/`,
`docs/`, `contracts/v1/`, `docker/`, `scripts/`, `compose.yaml`, `.env.example` and `.gitignore`.
**Do not create `Northstar/Northstar/`, rename directories, re-extract a ZIP, or redo data collection.**

Before editing, read:
- `README.md`
- `docs/implementation/START_HERE.md`
- `docs/implementation/02_F0_FOUNDATION_SPEC.md`
- `docs/implementation/05_DOCKER_OPERATIONS.md`
- `docs/architecture/market_data/README.md`
- `docs/architecture/market_data/11_Docker_Startup_and_Operations/README.md`
- `docs/data_pipeline/PATH_MIGRATION.md`
- `data_pipeline/README.md`
- `contracts/v1/README.md`

## Existing verified research data: preserve it

- `data/raw/`: original public-source files, preserved unchanged except excluded incomplete fragments.
- `data/prepared/`: 12 statistical research CSVs, GIS selections, and partial blocked tax excerpt.
- `data/reports/`: quality reports, source hashes, real-data reconciliation evidence.
- `data_pipeline/northstar_data/` and `data_pipeline/tests/`: existing tested Python pipeline.
- `docs/data_pipeline/`: historical source report, provenance, path mapping and review status.

Current data status: 15/16 official sources acquired; 71,501 research rows; 46 previous Python tests;
the Utah tax PDF remains unavailable. Original research exports are **not** the contract-compliant
`market-observations/v1` 19-column files. Preserve missingness. Do not ingest them into PostgreSQL yet.
Do not re-scrape/re-download/replace any verified data. Do not run the collector at application startup.

## Phase F0 responsibility

Finish and verify the entire project root foundation, using existing scaffolds and architectural references:

1. Django 5.2 LTS + Django REST Framework in `backend/`. Use environment variables and connect to PostgreSQL service `db`.
2. Healthy `GET /api/health/`, Django settings, Customer/Simulation/Market-data module foundations, tests.
3. Minimal React + TypeScript + Vite app in `frontend/`, development proxy `/api` to `http://api:8000`.
4. PostgreSQL 16 with a named persistent data volume and a reliable health check.
5. pgAdmin local development UI, persistent settings, `localhost:5050`, connected to service `db`.
6. Root `compose.yaml`, backend/frontend Dockerfiles, one-off `migrate` service, API and frontend services.
7. `scripts/start.sh` and `scripts/start.ps1` that start the application safely. If the importer doesn't exist,
   print `SYNC_NOT_IMPLEMENTED` and do not run a nonexistent `market-sync` command.
8. Safe `.env.example`, `.gitignore`, `.dockerignore`; do not check in credentials or copy raw data to Docker images.
9. Update root README with real startup/stop/migration/test steps without modifying source provenance records.

Keep database data through ordinary restarts; never run `docker compose down -v` in normal scripts.
Core services must start without market-data imports or internet provider access.

## Restrictions: F0 only

Do NOT implement the 13 Market-data database entities, offline export adapter, importer, market-data
API, financial simulator, forecasting, or actual customer UI yet. Those have subsequent prompts under
`docs/implementation/prompts/`.

Do NOT make a second data pipeline or modify already verified research files.

## Acceptance checks

Verify `docker compose config`, image builds, PostgreSQL readiness, Django migration and system checks,
Django `/api/health/`, React build/proxy, pgAdmin access/connectivity, normal-restart persistence,
and startup without datasets. Check source-research data is not copied into Docker images or Git.
For every check report PASS, FAIL, or NOT RUN with actual commands/evidence; never claim an unavailable
Docker/runtime check succeeded.

## Deliverable

Modify the actual workspace. Report all files modified, commands tested, results, deviations,
and readiness for B1. **Stop after F0.**
