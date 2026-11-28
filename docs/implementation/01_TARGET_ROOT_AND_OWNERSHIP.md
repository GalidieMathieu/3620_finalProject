# 01 — Target monorepo, ownership and boundaries

The tree below is the **target outcome after F0 and subsequent backend work**, not a claim that files exist today.

```text
Northstar/
├── docs/architecture/market_data/  # retained source documentation
├── data_pipeline/                         # COMPLETE bundled Phase 1–2 source packet; raw data gitignored
├── backend/
│   ├── manage.py
│   ├── config/                            # settings, routes, ASGI/WSGI
│   ├── apps/
│   │   ├── customer/                      # later: auth/onboarding/financial data
│   │   ├── simulation/                    # later: scenario logic/calculations
│   │   └── market_data/                   # later: 13 models/import/query service
│   ├── tests/
│   ├── requirements*.txt OR pyproject.toml (choose one existing convention)
│   └── ...
├── frontend/                              # Vite/React/TS minimal shell in F0
├── docker/
│   ├── backend.Dockerfile
│   └── frontend.Dockerfile
├── scripts/
│   ├── start.sh
│   ├── start.ps1
│   ├── refresh-data.sh                    # after importer exists
│   └── refresh-data.ps1
├── market_import_drop/                   # ignored local input; read-only mount
├── data/
│   └── README.md                          # only lightweight local usage docs
├── docs/
│   ├── implementation/
│   ├── decisions/
│   └── operations/
├── compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

**Do not** create a second project root inside the current one. Do not put Django code inside the architecture folder. Reuse surviving source and Git history where feasible; do not automatically destroy old repositories. Check current repo status before any migration.

## Domain responsibilities

| Domain | Owns | Must not own |
|---|---|---|
| External Python data project | downloads, permitted scraping, source parsing, wide-to-long, source-specific QA and geography reviews, actual source provenance, 19-column export | web request processing or live customer balances |
| Django Market-data | file validation, storage, reference/source registry, releases, imports, atomic publication, version history and historical market reads | web scraping or internet downloads at startup |
| Django Customer | authentication, financial input storage, user preferences, goals, tenant separation | global source historical value ingestion |
| Django Simulation | deterministic scenario evaluation, future assumption handling and saved scenarios, typed market-data consumption | raw CSV parsing or independent data copies |
| React frontend | UI and API consumption; initially bootable minimal shell | secrets, database queries, official data acquisition |
| Docker/Compose | application startup, dependency order, named volumes, logs, local ops | transforming raw sources or treating a startup as source refresh |

## Boot contracts

- Service hostnames: `db`, `migrate`, `api`, `frontend`, `pgadmin`; reserve `market-sync` after importer.
- Development browser endpoints: React `http://localhost:5173`, API `http://localhost:8000`, pgAdmin `http://localhost:5050`.
- Django health: `GET /api/health/` returns JSON without requiring market tables or external APIs.
- React accesses API via relative `/api` and Vite reverse proxy `http://api:8000`, not browser-side `http://api:8000`.
- PostgreSQL is internal `db:5432`, not published on the host by default. pgAdmin connects using hostname `db`.
- Keep Django migration step separate from API webserver process.
- Raw/normalized market bundles live outside Git, are mounted read-only for import; published artifacts in a persistent named volume.

## Minimal React shell versus full frontend

A minimal React TypeScript app in F0 demonstrates the Vite build and API call; no polished dashboard or simulator needed. Complete financial UI and saved-scenario screens are a later phase after backend schemas/endpoints are stable. Do not reimplement mock financial logic on frontend.
