# 02 — Foundation Phase F0: root + Django + React shell + PostgreSQL + pgAdmin + Docker

## Preflight (required before changing code)

- `pwd`, `git status`, repository remotes/branches; identify existing frontend/backend projects and old `.git` histories.
- Locate and read `docs/architecture/market_data/README.md`, section 11, integration templates, section 12 and this handoff.
- Inspect existing package managers and Python dependency files, Dockerfiles and Compose; preserve proven working code, don't blindly overwrite.
- Explain file ownership and non-destructive migration if the intended root does not yet exist. When uncertain, choose clean root scaffolding without destroying source.

## Implementation checklist

1. Create root README documenting exact prerequisites (Docker Desktop/Compose on Windows), start/stop, environment setup and known services.
2. Create `backend/` Django 5.2 LTS project with compatible DRF; wire PostgreSQL from environment, not SQLite fallback in normal execution; keep DB credentials private. A separate SQLite test setup is allowed only if explicitly isolated and not substituted for PostgreSQL integration tests.
3. Minimal `/api/health/` JSON route, independent of market data. Add deterministic health-endpoint unit test; `/api/ready/` optional if actual DB health is checked correctly.
4. Register Customer, Simulation and Market-data namespaces as **empty domain skeletons** without business models, migrations beyond Django built-ins, or fake observations.
5. Minimal React/TypeScript/Vite project; Vite listens `0.0.0.0`, uses a container-friendly dev server, browser fetch `/api/health/` via `api:8000` Vite proxy; minimal UI with a health result.
6. Dockerfiles for backend/frontend with reproducible package installation and correctly pinned compatible runtime versions. Adapt paths to actual source; no orphan build contexts. Use `.dockerignore`.
7. Compose: `db` PostgreSQL 16, persistent volume `postgres_data`, `pg_isready` healthcheck; `migrate` one-shot after DB health; `api` starts only after migration success; `frontend` only after API starts; `pgadmin` with persistent state, development-only localhost binding, DB connectivity.
8. Reserved `market_artifacts` volume and read-only future `market_import_drop/` mount. The future market-sync command must not run until implemented; explicit `SYNC_NOT_IMPLEMENTED` notice.
9. `.env.example` includes `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` for service context, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `PGADMIN_DEFAULT_EMAIL`, `PGADMIN_DEFAULT_PASSWORD`, service ports. Never include actual secrets or commit `.env`.
10. `scripts/start.sh` + `.ps1` must be repeatable and distinguish Compose startup success from market import status; `refresh-data` scripts may be reserved until importer exists, but must report not implemented, not lie about completion.
11. No external dataset downloads on startup and **no requirement for market files to exist**. `docker compose down` preserves DB; avoid `down -v` except an explicitly manual destructive troubleshooting operation.
12. If prior repositories exist, bring in their code without destroying functionality, record any history-preserving strategy, and avoid duplicating Git repositories unless intentionally retaining them as historical references.

## Validation gate — must be attempted, not inferred

- `docker compose config` passes; note if environment variables are missing because .env not created.
- Docker images build; containers run if Docker is accessible.
- PostgreSQL healthy and Django DB connection proven.
- Migrations run and are repeatable; no migration race in API container startup.
- `/api/health/` returns expected JSON, independent of market data.
- Vite responds on 5173 and successfully calls Django through `/api`.
- pgAdmin reachable on 5050, can reach `db` from its own container; actually verify DB connection if possible.
- Create a test row in a scratch table or appropriate disposable database, `docker compose down`, restart and verify persistence. **Do not mutate unknown user data.**
- Run Python/JS tests, Django checks, Vite TypeScript build, static lint where configured.
- Run `git status` and secret scan of tracked files, verify `.env` ignored.

## Report at phase completion

Provide files created/modified, exact run commands, tests classified PASS/FAIL/NOT RUN, screenshots/logs only if actually produced, blockers, and proposed B1 next step. **Stop after F0.**
