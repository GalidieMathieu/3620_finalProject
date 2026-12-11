# Engineering framework audit — 2026-11-29

Scope: Codex in VS Code, engineering guardrails and a bounded shared UI foundation.
No financial engine rewrite, Customer onboarding, acquisition, import or publication.

| Area | Observed before implementation | Action |
| --- | --- | --- |
| Frontend | React 18.3.1, TS 5.9.3, Vite 7.3.7; only React runtime dependencies | Keep stack; no speculative Tailwind/Radix migration |
| UI | Simulator sidebar, native dialog, canvas charts, shared fields embedded in Editor.tsx; repeated literal colors | Extract used fields/dialog/error; centralize CSS tokens; development gallery |
| Prototype | Four images under docs/screenshots; original Builder ZIP/source unavailable | Use available dashboard/configuration images and owner's brand tokens; no claim to inspect missing source |
| Backend | Django 5.2.19, DRF 3.18.3, PostGIS settings; Customer sessions, Simulation engine/API, Market-data services | Preserve implementations; add bounded static/unit/integration gates |
| Tests | unittest/Django and pipeline pytest; frontend typecheck/build only | Add browser component/accessibility checks and API-client unit tests |
| Security | CSRF middleware and session endpoint; authenticated Simulation views; public throttled market discovery; private owner predicates | Document trust boundaries and negative authorization tests; deployment hardening remains unverified |
| Instructions | One root AGENTS.md with phase restrictions; START_HERE and backend README contain historical statements | Replace root with durable invariants; mark historical entry point; targeted subtree rules |
| CI/config | No .github workflow, repository skills or Codex config | Add validated local skills, reviewer roles and CI |
| Contracts | Simulation README/serializers and frontend integration guide; contracts/v1 plus distinct table/spatial contracts | Preserve version boundaries and canonical PostgreSQL ERDs |

Initial dirty files, preserved: backend/apps/market_data/services/simulation_references.py,
backend/apps/market_data/tests/test_customer_use.py, docs/architecture/simulation/README.md,
and new RETAINED_MARKET_INTEGRATION.md / retained-release-review.json in that directory.

Installed tools: Codex CLI 0.171.0-alpha.13 bundled with VS Code; Node 24.13.0,
npm 11.7.0, host Python 3.14.7 and an existing backend virtual environment.
The Codex manual helper could not reach its URL from the restricted shell;
official pages were read through web browsing. Documentation distinguishes inherited
reviewer permissions from behavioral no-edit instructions.

Implementation sequence: instructions/skills/review roles; tokens/component extraction
and gallery; executable validators/CI; actual checks and independent review.
Storybook is unnecessary for this small native-component inventory. A development-only
gallery exercises the production components with labeled synthetic values.
