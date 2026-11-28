# 10 — Locked decisions vs details Codex must inspect

## Locked for implementation

- Entire monorepo root and local Docker infrastructure first; backend implementation priority after minimal frontend shell.
- Single Django 5.2 modular monolith, DRF, one PostgreSQL DB, React/TypeScript/Vite frontend, pgAdmin development console.
- Logical Customer, Simulation and Market-data domains; frontend financial features can wait.
- External source preparation remains outside Django; Django ingests **only prepared data** via protected, validated, versioned importer.
- Geographic scope: Weber, Davis, Salt Lake, Morgan counties fully; northern Utah County through Provo; Logan metropolitan historical data research-only.
- Immutable prepared artifacts, 13-entity Market-data schema, per-dataset active publication, multiple artifacts/release, idempotent refresh, non-blocking app startup.
- Preserve source units, publisher definitions, missingness, independent observation/source/retrieval/publication timestamps; no fabricated history.
- Current source ZIP not yet import-ready; exact 19-column v1 contract is already chosen.
- Property-specific tax is blocked; financial engine should accept explicit user estimates until verified inputs exist.

## Inspect before selecting specific implementation

- Existing Git repos and file layout; version pins based on actual working code.
- Python dependency management (requirements vs pyproject), `apps/` namespace conventions, Django settings structure.
- Exact package manager and Vite config of surviving React UI.
- Compose host port collisions and Windows/WSL volume paths.
- Practical validation of Django `db` service health, separate `migrate` job, permissions of persistent artifact volume.
- Whether pgAdmin service is in dev profile or always-on local dev; either acceptable if documented and first-use setup is clear.
- Exact importer discovery convention (`/imports/manifest.json` vs `/imports/Northstar_Market_Data/manifest.json`) and asset copy/retention policy. Choose one and test it; don't silently accept ambiguous unrelated manifests.
- What geography version and precise per-city display approval asset the revised pipeline supplies. An address crosswalk is separate.

Record any nontrivial choice as an ADR. Don't invent that the latest source ZIP already has revised exports.
