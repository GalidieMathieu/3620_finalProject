# 05 — Startup, synchronization and durability

## Configuration

- Use one `compose.yaml` at project root, Dockerfile under `docker/` (adapt to source paths).
- Service names `db`, `migrate`, `api`, `frontend`, `pgadmin`, future `market-sync`.
- PostgreSQL `postgres:16` or approved compatible pin, persistent `postgres_data`. Never call `down -v` in startup/shutdown scripts.
- pgAdmin is a development aid, localhost-bound, persistent `pgadmin_data`, private credentials and connectivity via `db:5432`. Don't expose it publicly by default.
- `market_artifacts` named volume retains verified published artifact bytes independent of DB volume. Backups must cover **both** volumes.
- `market_import_drop/` is a gitignored host directory containing the locally generated or separately supplied v1 prepared-data bundle; read-only mounted to `/imports` in the sync container.
- `.env.example` contains placeholders only; actual `.env` is ignored and must be created locally.

## Canonical daily operations

```bash
# local development: Bash on Linux/macOS/WSL
./scripts/start.sh

# Windows PowerShell
./scripts/start.ps1

# start core stack only; does NOT automatically promise a market refresh
docker compose up --build -d

# refresh local prepared packages after importer exists
docker compose run --rm market-sync

# view status
docker compose logs --tail=100 api

# safe shutdown without deleting persisted database/artifacts
docker compose down
```

## Supported start behavior

**Before B2:** start core; print `SYNC_NOT_IMPLEMENTED`. No collector, no importer stub pretending it succeeded.

**After B2:** start core; detect implemented `market-sync`; invoke it once **per supported wrapper invocation** to check every available validated entry. No input = `NO_INPUT`, unchanged = `NOOP`, valid new release = `PUBLISHED`, invalid candidate = `REJECTED`/`FAILED`. An import error must log and warn, preserve prior published records and **not** take down API/frontend.

**Plain Compose:** starts core; unless explicitly wired otherwise, it is not the supported synchronization trigger. Be exact in README so user knows when datasets are checked.

**Internet:** app start must not require internet or access to Zillow/FRED/Census. The separate external collector may update incoming data independently; then run local sync.

## Reliability tests

1. Start without import directory or manifest.
2. Confirm Django/React available; DB healthy; pgAdmin can reach DB.
3. Run twice and check no duplicate imports (only after real importer).
4. Present a wrong checksum; ensure previous release stays active and website stays up.
5. Update one validated dataset; ensure only changed release published and provenance preserved.
6. `docker compose down`/up DB persists; test an independent `market_artifacts` file also persists.
7. Backup/restore drill for both volumes, without executing a destructive test against unknown user data.
