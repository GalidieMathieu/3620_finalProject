# Docker / integration adaptation templates

Copy **and adapt** these templates into the **real** project after Codex Phase 0 audits the repository. They are not a second project and have not been executed against the user's repository. Paths `./backend`, `./frontend`, and Dockerfile dependency managers are illustrative. `python manage.py market_sync_prepared` does not exist until Codex Phase 5.

Target file placement after adaptation:

```text
<existing repo root>/
  compose.yaml
  .env               # local secret, gitignored; create from .env.example
  docker/backend.Dockerfile
  docker/frontend.Dockerfile
  scripts/start.sh
  scripts/start.ps1
  market_import_drop/ # real prepared ZIP contents after extraction, gitignored
```

Both shell scripts run `docker compose up -d --build` and then `docker compose run --rm --no-deps market-sync` so the **same stored data can be checked on every supported start**. They allow the site to continue running when sync fails, while printing a warning. Until Phase 5, a pending `market-sync` command is expected to fail and must be reported as not implemented, not as a successful import.

Do not place `.env`, source provider keys, private user records, raw ZIPs or `market_import_drop/` into Git. The website starts without prepared data. On a real deployment, replace the dev Django/Vite commands with the repository's production process and HTTPS configuration.
