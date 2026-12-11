# Engineering framework validation — 2026-11-29

Local checks used Codex 0.171.0-alpha.13, Node 24.13.0, npm 11.7.0, Python
3.14.7 and Django 5.2.19. The original Builder source was unavailable. The
repository's dashboard and configuration screenshots informed the theme.

| Check | Result | Evidence |
| --- | --- | --- |
| Framework | PASS | `python scripts/validate_agent_setup.py` checked 17 custom skills, 5 reviewer files, configuration and inline references. `python -m unittest discover -s scripts/tests -v` passed 7 tests. |
| Static and security | PASS | Source safety guard, scoped Ruff and Bandit passed. `pip-audit` found no known vulnerabilities in the backend requirements. `npm audit --audit-level=high` reported zero frontend advisories. |
| Frontend | PASS | `npm run check` passed TypeScript, ESLint, Prettier, token/catalog checks, 7 Vitest tests and Vite production build. Gallery markers were absent from production assets. |
| Browser | PASS | `npm run test:browser` passed 5 Chromium tests for decimal form controls, modal keyboard behavior and automated accessibility/reflow at 1440/390/320px. Inspected the 390px image. Local screenshots are in `frontend/test-results/`. |
| Finance | PASS | From `backend/`, `python -m unittest discover -s apps/simulation/tests -p 'test*engine.py' -v` passed 19 tests. |
| Docker/PostGIS | PASS | Django `check`, `makemigrations --check --dry-run`, and `test config apps.simulation --noinput -v 1` passed in project `northstar-framework-check-20261129` (37 tests). Used a memory-limited tmpfs database and read-only code/contract mounts. Removed the test stack afterward. |
| Independent review | PASS | Reviewed framework safeguards. Corrected test working directory, extra-skill validation and Bandit test fixture handling. No remaining High/Critical findings in reviewed scope. |
| Codex discovery | PASS | Installed VS Code extension binary returned all 23 repository skills from both repository root and `frontend/` via `skills/list`. Strict startup check exited successfully. The app server saw the project TOML layer but reported it disabled in this context. |
| Hosted workflow, live imports and deployment | NOT RUN | GitHub Actions will execute after the workflow reaches GitHub. No retained volumes were mounted for testing. |
| VS Code manual skill selection, role invocation and screen reader verification | NOT VERIFIED | Discovery and accessibility evidence came from the app server and Chromium. |

Initial checks caught a color-check regex error and an overly strict native-dialog
test that counted browser chrome as an escape into page content. Both checks were
corrected and rerun. The reference validator checks authored inline file paths and
selected repository discovery roots. It does not check Markdown anchors or external
references. See [token optimization](TOKEN_OPTIMIZATION.md) for catalog measurements.
