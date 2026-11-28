# 11 — Docker Compose startup, data sync and operations

## What is included

`integration_templates/` contains concrete starter files for Docker Compose, Dockerfiles, `.env.example`, and Bash/PowerShell startup scripts. **They are not connected to the actual repository yet.** Phase 0 must inspect current directories and versions, then Codex adapts these examples. `market_sync_prepared` is a required **future Django management command**; it is not implemented by this documentation archive.

## Target services

| Compose service | Lifecycle | Volume/mount | Responsibility |
|---|---|---|---|
| `db` | long-running | `postgres_data` | PostgreSQL, healthcheck, persisted DB |
| `migrate` | one-shot | none | `python manage.py migrate --noinput`; must succeed before API |
| `api` | long-running | `market_artifacts` (private) | Django/DRF, typed market queries; no raw downloading |
| `frontend` | long-running | none | React/Vite dev server or repo's existing frontend process |
| `market-sync` | one-shot, ops profile | `/imports:ro`, `market_artifacts:rw` | Verify + import + publish **all validated prepared datasets**; never download providers |

`db` healthcheck and `migrate` completion are Compose startup dependencies. Per Docker official docs `depends_on.condition: service_healthy` and `service_completed_successfully` can enforce them. **Do not make `api` depend on successful market-sync** or a bad external bundle can make the site unavailable.

## Supported startup command (important)

```bash
# Linux / macOS / Git Bash:
./scripts/start.sh

# PowerShell (Windows):
./scripts/start.ps1
```

The script runs the base Compose application and **then** executes `docker compose run --rm market-sync`. This guarantees a sync attempt each time the user runs the script, even if services were already running. Plain `docker compose up -d` is fine for booting existing services, but does not promise an import attempt every time if nothing changes.

- Before Phase 5, Codex should ship a start script that gracefully indicates `market-sync` is **not implemented yet**, without falsely claiming an import.
- After Phase 5, the same script must invoke `market-sync` and report `PUBLISHED`, `NOOP`, `NO_INPUT`, `REJECTED`, or `FAILED` outcomes.
- A sync failure does **not** shut down `api`. The last published release remains queryable, and the script prints a warning.

## Initial empty start

The site must boot when `market_import_drop/` is empty. If `manifest.json` does not exist, the import command reports `NO_INPUT`; no source data are invented. Market-data service exposes `not_ready` for missing series. Once the prepared ZIP arrives, extract to the mount and run the sync command. Never put ZIP contents or source credentials into frontend public assets.

## Refreshing data without restarting

```bash
# Place fully prepared ZIP contents (manifest + referenced files) in market_import_drop/
docker compose run --rm market-sync

docker compose exec api python manage.py market_status --all
```

This re-validates **all dataset entries**. Already published unchanged data are no-op. Each new complete validated dataset gets its own immutable release and publication. Import failure on one dataset can be reported independently of valid others.

For a *new* Zillow/FRED/Census release, the separate external Python pipeline downloads, prepares and packages it first. There must be **no mandatory internet calls in the Docker startup path**.

## Persistence and shutdown

- `postgres_data` is a Docker named volume that persists normal `docker compose down` / `up` cycles.
- `market_artifacts` stores immutable registered raw/prepared artifacts and must also persist.
- `market_import_drop/` is a **host bind mount** containing the latest supplied prepared bundle, read-only in `market-sync`. It can be empty or unavailable; active DB data still remain.
- **Never run `docker compose down -v` as a normal restart:** it destroys the named volumes. Backup PostgreSQL and market artifacts together; test restoration.

## Failure policy

| Situation | Application behavior |
|---|---|
| No ZIP yet | Start normally; market data `not_ready` |
| ZIP exists, unchanged | Import NOOP, app stays online |
| Valid new ZIP | Import and atomically swap each dataset's active pointer |
| Corrupt CSV/hash/unit/geography | Reject candidate, retain last published version; site stays online |
| No source internet | No effect on startup; refresh original sources independently later |
| DB unavailable | `api` waits for DB readiness/migration; health reports failure if DB cannot recover |
| Migration fails | Block API startup, preserve DB for operator to repair (correctness over serving broken schema) |
| Prepared data stale | Continue serving clearly labeled last known validated data unless policy forbids, expose freshness warning |

## Security / provenance

- `.env` is excluded from version control and final data archives. Use official credential/secret mechanisms if deployed beyond local dev.
- Imports accept only trusted operator-provided bundles; reject path traversal, symlinks, invalid checksums, suspiciously large ZIPs and unsupported schemas.
- Private market-artifact storage must not be served directly via Nginx public routes.
- Remote downloads and permitted scraping occur only in external pipeline; noncommercial purpose does not override source terms.

## Commands and verification

```bash
# Compose interpolation/config check (does not start the app)
docker compose config

# Start core services without market sync (useful during Phase 1)
docker compose up -d --build

# Once Phase 5 is complete, run startup-synchronized flow
./scripts/start.sh

# Import all prepared datasets again any time
docker compose run --rm market-sync

# Market-data status after implementation
docker compose exec api python manage.py market_status --all

# Stop without deleting named volumes
docker compose down
```

## Repository adaptation points

1. Change build context paths `./backend`, `./frontend` to actual repo paths.
2. Match Python, Node, dependency manager, Django WSGI/ASGI settings and existing Compose service names. Do not create a duplicate frontend/backend if already defined.
3. Verify Django settings read `POSTGRES_*`/`DATABASE_URL` as configured, and that `market_artifacts` path matches `MARKET_ARTIFACT_ROOT`.
4. Implement management command names before enabling `market-sync` in the start script.
5. Avoid dev `runserver` in deployment; adapt to actual repo's Gunicorn/Uvicorn runner.
6. Run true Docker checks when Docker is available; this package itself contains **only static templates**.
