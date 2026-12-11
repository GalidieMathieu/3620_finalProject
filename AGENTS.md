# Northstar engineering rules

Keep one React/TypeScript/Vite frontend, Django 5.2/DRF modular monolith, and
PostgreSQL/PostGIS database in this root. Customer owns private facts and
sessions. Simulation owns Decimal calculations and frozen scenarios. Market-data
owns release validation, publication and reads. The external pipeline acquires
and prepares files. React displays results. Reuse existing components and services.
Preserve unrelated changes. Record major decisions in docs/ai/decisions/.

The November 29 assignments cover Simulation backend integration, justified
migrations, bounded audits, Simulation-facing market APIs, Codex tooling, quality
gates and a limited shared UI foundation. Full onboarding/settings, acquisition,
redesign and deployment require separate scope. Earlier phase prompts are history.

- Preserve retained volumes, publications, unique originals and sealed manifests.
  No resets, volume removal or destructive migrations without explicit approval.
  Verify backup/restore before high-risk work. Use bounded queries and small fixtures
  within the 8 GB development budget.
- Publication requires approval, validation, permitted use and reviewed geography.
  Distinguish display and parcel eligibility, and metro and city/ZIP coverage.
- Reuse completed preparation. Preserve data/raw/<actual-origin>/, data/sql_ready/v1/,
  data/archive/ and market_import_drop/. Resolve old paths through the relocation
  ledger. Do not commit raw/prepared data or include it in images. No provider
  fetches in Django requests, migrations or startup.
- Scope private queries to the authenticated owner and test cross-user denial.
  Keep CSRF/session controls and sensitive data out of logs, source and bundles.
- Preserve exact money/rates, units, timing and provenance. Compare equal starting
  resources and reconcile the ledger. Simulations do not promise returns.

Inspect git status and the owning code/tests first. Use only relevant references:

| Change | Reference |
| --- | --- |
| Substantial unfamiliar work | README.md and docs/implementation/START_HERE.md |
| Domain boundary | docs/ai/ARCHITECTURE_RULES.md |
| Schema | docs/architecture/postgre/README.md and its canonical ERDs |
| Calculation/API | docs/architecture/simulation/README.md |
| Market import or use | docs/architecture/market_data/README.md and contracts/v1/README.md |
| Visual or shared UI | docs/architecture/frontend/design-system/DESIGN_SYSTEM.md |
| Sensitive data or auth | docs/ai/SECURITY_MODEL.md |

Choose matching skills and checks using docs/ai/README.md and CODE_QUALITY.md.
Report PASS, FAIL or NOT RUN with actual evidence. Use a reviewer only for material
risk or a requested review. Reviewers inspect without edits.
