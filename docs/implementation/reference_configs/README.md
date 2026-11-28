# Non-executable-until-adapted infrastructure references

Use these files only as **candidate templates** to implement the actual root. The package does not yet include real Django or React code or pinned app dependencies. Codex must inspect the repository, select tested image/runtime versions, adapt commands and paths, execute Docker builds, and prove health before claiming the stack is operational.

`compose.reference.yaml` contains PostgreSQL, migrate, api, minimal frontend, pgAdmin, and future market-sync profile. It deliberately reserves (does not claim working) the future Django management command. `scripts/start.*` must be adjusted and tested against the real Compose file. Real `.env` belongs at project root but must not be committed.

The approved historical templates are also preserved unchanged inside `docs/architecture/market_data/integration_templates/`.
