# Phase F0 validation — 2026-11-09

Follow-up 2026-11-10: the Windows ZIP-path issue recorded below is resolved;
all 46 pipeline tests now pass on Windows and Linux. See the
[pipeline cleanup and B1 recheck](PIPELINE_CLEANUP_AND_B1_RECHECK.md).
The original results below remain a historical record of F0 execution.

F0 application foundation is implemented and the Docker acceptance gates passed.
The existing repository layout, approved architecture, v1 contracts, research data
and external Python pipeline were retained. Work stops before B1.

## Tested environment

- Windows host: Python 3.14.7, Node 24.13.0, npm 11.7.0.
- Docker Desktop 4.26.1, Engine 24.0.7, Compose v2.23.3-desktop.2; Linux/amd64 containers.
- Containers: Python 3.12.16, Node 22.23.4, PostgreSQL 16.15, pgAdmin 9.10.
- Application: Django 5.2.19, DRF 3.18.3, psycopg 3.3.8, React 18.3.1,
  Vite 7.3.7, TypeScript 5.9.3.
- Application dependencies are locked; Python/Node/PostgreSQL/pgAdmin images use
  the tested immutable digests in Dockerfiles/Compose.

## Architecture reconciliation

The earlier standalone `Northstar_Market_Data_Architecture_Revised/` directory is
not present in this organized extraction. Its approved documentation is already
under `docs/architecture/market_data/`, as specified by the current root instructions.
No architecture directory was moved, overwritten or deleted.

Existing root/backend/frontend starter files were adapted in place. Unlike the
historical templates, build contexts use this root with explicit application-only
COPY instructions. The F0 specification adds pgAdmin and explicitly postpones the
importer. The optional ops service therefore reports `SYNC_NOT_IMPLEMENTED` and
never invokes the future management command. Supported wrappers do the same after
waiting for application health. Core startup works with no import directory.

The approved 13-entity schema and dependencies were reviewed: sources/datasets,
metrics/geographies/series, releases/artifacts and their join, observations,
import validation/auditing, and publication pointers/events. No domain models or
domain migrations were implemented. Only Django built-in tables were migrated.
Future prepared bundles still use the unchanged v1 manifest/19-column contracts,
external preparation, independent dataset releases and immutable artifact volume.
No collector, export bridge, importer, market API or simulator was added.

## Actual acceptance results

Commands below were executed from the project root unless stated otherwise.
PASS means executed successfully, not inferred from file inspection.

| Status | Command / check | Actual evidence |
| --- | --- | --- |
| PASS | `docker compose config --quiet` | Exit 0 with local `.env`; final digest-pinned configuration validated. |
| PASS | `docker compose build` | Backend/migrate/frontend images built; frontend uses `npm ci`. |
| PASS | `./scripts/start.ps1` | Exit 0; migrations completed and long-running services healthy; `SYNC_NOT_IMPLEMENTED`. |
| PASS | `bash -n scripts/start.sh`, `bash scripts/start.sh` via installed Git Bash | Exit 0; repeat startup successful, no attempted import; `SYNC_NOT_IMPLEMENTED`. |
| PASS | `docker compose exec -T db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'` | PostgreSQL accepting connections. No host DB port is published. |
| PASS | `docker compose exec -T api python manage.py check` | No issues. Also passed on Windows host with `.env` loaded into process environment. |
| PASS | `docker compose exec -T api python manage.py test -v 2` | 5/5 pass on Python 3.12; also 5/5 on Windows/Python 3.14. SQL is forbidden in the liveness unit tests. |
| PASS | `docker compose run --rm migrate` | Built-in migrations applied on first start; repeat run: `No migrations to apply`. |
| PASS | `docker compose exec -T api python manage.py migrate --check` | Exit 0 against actual PostgreSQL. |
| PASS | `docker compose exec -T api python manage.py makemigrations --check --dry-run` | `No changes detected`; empty domain skeletons remain model-free. |
| PASS | `docker compose exec -T api python -m pip check`; `.venv/Scripts/python.exe -m pip check` | No broken requirements, container and host. |
| PASS | `npm ci --no-audit --no-fund`, in `frontend/` | Clean lockfile installation succeeded. |
| PASS | `npm run typecheck`, in `frontend/`; `docker compose exec -T frontend npm run typecheck` | Both exit 0. |
| PASS | `npm run build`, in `frontend/`; `docker compose exec -T frontend npm run build` | Both exit 0; Vite built 26 modules. |
| PASS | `npm audit --audit-level=low`, in `frontend/` | 0 vulnerabilities at execution time. |
| PASS | `python scripts/check_f0.py` | HTTP 200 from API health/readiness, frontend HTML, frontend `/api/health/`, pgAdmin ping and login page. JSON health payloads checked. |
| PASS | pgAdmin connection, in `check_f0.py` | Preconfigured `db` server exists in pgAdmin's persistent registry; pgAdmin container's psycopg client authenticates to PostgreSQL and checks `current_database()`. |
| PASS | `python scripts/check_f0.py --restart-persistence` | Unique scratch row and artifact survived actual `docker compose down` / `up -d --wait --pull never`; probes removed afterward. HTTP and pgAdmin checks passed again after restart. |
| PASS | Start without datasets/import drop | Core has no research-data mounts; `market_import_drop/` absent during starts. Backend image also returned health JSON with `docker run --network none`, no database or source mounts. |
| PASS | Image isolation | Unmounted backend/frontend image checks found no `.env`, `.git`, `data/`, `data_pipeline/`, `docs/`, `contracts/` or `market_import_drop/` under `/app`; build contexts transferred kilobytes rather than research files. |
| PASS | `python scripts/verify_packaged_data.py` before/after work | 107 preserved files match original hashes; 4 documented incomplete fragments excluded; 0 failures. |
| PASS | Contract comparison | `contracts/v1/manifest.schema.json` and `observations.columns.txt` are byte-identical to architecture section 12. |
| PASS | Local credential/source scan | Generated local DB/Django/pgAdmin secret values absent from 152 source/config/documentation files; `.env` and research/import ignore rules present. |
| PASS | Preserved pipeline, Linux/Python 3.12 | `python -m pytest -q -p no:cacheprovider`: 46 passed in 1.93s in disposable container with read-only pipeline/data mounts. |
| FAIL | Preserved pipeline, Windows/Python 3.14 | Same pytest command: 45 passed, 1 failed. Existing `test_zip_packager_verifies_crc_and_member_hashes` uses a backslash-containing manifest path when reading slash-separated ZIP members. Pipeline code/data left unchanged. |
| NOT RUN | Git status/remotes/branch, tracked-file secret/data checks | Commands attempted and report `not a git repository`; this extraction has no root or nested `.git`. No new Git repository/history was created. Ignore rules and application source were checked separately. |
| NOT RUN | Dedicated JS unit tests / static lint | No standalone JS test suite or lint command configured. TypeScript, build, audit and live proxy checks ran. |
| NOT RUN | Browser-driven UI automation | HTTP routes and live Vite proxy verified; no browser automation or screenshots claimed. |

Linux pipeline test command used (PowerShell):

```powershell
docker run --rm `
  --mount "type=bind,source=$((Get-Location).Path)/data_pipeline,target=/pipeline,readonly" `
  --mount "type=bind,source=$((Get-Location).Path)/data,target=/data,readonly" `
  --workdir /pipeline --env PYTHONDONTWRITEBYTECODE=1 `
  python:3.12-slim-bookworm `
  sh -c 'python -m pip install --quiet -r requirements.txt && python -m pytest -q -p no:cacheprovider'
```

## Defects resolved during verification

- Replaced ranged application dependencies/unlocked npm installation with exact
  Python pins, a frontend lockfile and `npm ci`. Updated the starter's Vite 5 to
  Vite 7 with compatible React plugin; retained React 18 and the minimal shell.
- Replaced pgAdmin `latest` and moving runtime images with tested digest pins.
- Corrected `admin@example.test` to `admin@example.com`: pgAdmin's actual startup
  rejected the reserved `.test` domain. Added an explicit pgAdmin HTTP health check
  so wrappers wait for its real availability.
- Added database readiness with sanitized 503 failures, API/frontend health checks,
  and startup waiting. Health remains independent of database/data availability.
- Removed nonexistent importer probing/invocation from F0 startup and optional ops.
- Restricted Docker build inputs to application files; excluded local build caches
  and secrets and preserved future artifact/import mount boundaries.

Initial host dependency downloads and Docker configuration access were blocked
by the sandbox, then succeeded with tool-approved access. The first host Vite
build also hit an esbuild parent-directory access restriction; it passed when
executed with the required filesystem access, and passed inside Docker. These
environment failures are resolved for validation and were not worked around with
application changes.

## Files created or modified

- Root: `.dockerignore`, `.env.example`, `.gitattributes` (new), `.gitignore`,
  `README.md`, `compose.yaml`.
- Backend: `backend/README.md`, `backend/requirements.txt`,
  `backend/config/settings.py`, `backend/config/urls.py`,
  `backend/config/views.py` (new), `backend/config/tests.py` (new).
- Frontend: `frontend/README.md`, `frontend/package.json`,
  `frontend/package-lock.json` (new), `frontend/vite.config.ts`.
- Docker: `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`,
  `docker/pgadmin-servers.json` (new).
- Scripts: `scripts/start.ps1`, `scripts/start.sh`, `scripts/check_f0.py` (new).
- Evidence: `docs/implementation/F0_VALIDATION.md` (this file, new).

A private local `.env` with random development credentials was created, alongside
ignored `.venv/`, `frontend/node_modules/`, frontend build outputs and `.f0/`
validation scratch scripts. Secret values are not printed here. Docker volumes
contain built-in Django tables, pgAdmin settings and the reserved artifact store;
the temporary persistence probes were deleted.

## Remaining boundary

F0 Docker gates F0-A through F0-E passed. The application foundation is ready for
a separately authorized B1 implementation. The pre-existing Windows-only pipeline
test failure and missing Git metadata remain explicitly recorded above. No B1 work
was started. Research-to-v1 conversion, the missing Utah tax source and exact parcel
eligibility remain later-phase/external concerns as documented in the approved specs.
