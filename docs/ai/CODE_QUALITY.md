# Quality commands

Commands below start at the root unless a working directory is stated. Use the
existing virtual environment or an isolated development environment. No full market
import, provider network fetch or retained database reset belongs in routine checks.

| Gate | Command | Meaning |
| --- | --- | --- |
| Framework | `python scripts/validate_agent_setup.py` | Metadata, references, TOML subset, required inventory |
| Guard regressions | `python -m unittest discover -s scripts/tests -v` | Reject unsafe/malformed framework fixtures |
| Source safety | `python scripts/check_source_safety.py` | Narrow secret/config/data checks; not a security audit |
| Python static | `python -m ruff check backend scripts/validate_agent_setup.py scripts/check_source_safety.py scripts/tests` | Fatal/undefined-name baseline; no auto-fix |
| Common security patterns | `python -m bandit -c pyproject.toml -r backend -q` | Focused high-signal checks |
| Frontend | `npm run check --prefix frontend` | Types, lint, formatting, design gate, unit tests, build |
| Browser components | `npm run test:browser --prefix frontend` | Chromium interactions, axe and responsive gallery |
| Python dependencies | `python -m pip_audit -r backend/requirements.txt` | Live advisory query; network required |
| JS dependencies | `npm audit --prefix frontend --audit-level=high` | Live advisory query, includes development tools |

Install browser once: `npx --prefix frontend playwright install chromium` or run
`npx playwright install chromium` from frontend. Browser tests use one worker and
a loopback Vite server, synthetic values and no Django/database connection.
Screenshots are review artifacts; no automatically approved visual baseline exists.

Formatting applies to the newly shared UI, gallery, tokens and test/config files.
Legacy App/Editor/Results formatting is intentionally outside this initial formatter
gate; lint/types still cover them. Python Ruff starts with E9/F63/F7/F82 to avoid an
unrelated style rewrite. Broaden rules as separately reviewed changes. Backend type
checking is deferred: the large dynamic Django model layer has no established typing
baseline; explicit annotations plus tests remain the current approach.

For a behavior fix with a reproducible failure, run the smallest useful regression
before the fix, then rerun it and nearby cases. Demonstrate an observable failure
rather than a collection error. For measured frontend latency, compare the same
bounded fixture, browser and build before and after. Profile renders, canvas work,
request timing or bundle size as appropriate. Use client-side Vercel references
selectively and preserve React 18/Vite behavior.

## Backend runtime

Pure financial tests need no Django database:
From backend: `python -m unittest discover -s apps/simulation/tests -p "test*engine.py" -v`.
With Django/PostGIS native dependencies and ephemeral environment variables available:
`python backend/manage.py check`. Never echo secrets or copy production credentials
into a report. Windows GIS setup may be unavailable; use the container workflow.

CI provisions a disposable PostGIS service and synthetic credentials, runs Django
checks, migration drift detection and config/Simulation tests. It does not mount
retained volumes or local datasets. For broader local integration use the existing
isolated compose.database-test.yaml with a unique project name; inspect its mounts
and resource limits first. Do not run the canonical importer as a test prerequisite.

## Design and exceptions

`npm run check:design --prefix frontend` rejects literal color functions/hex outside
tokens.css, undefined token references and undocumented shared exported components.
It checks known button variants and reports repeated long class strings for review.
It cannot establish visual equivalence or detect all semantic duplication. Dynamic
canvas colors resolve CSS tokens. Named transparent/currentColor are allowed.
Any future third-party/vendor exception must specify exact path, reason and owner
in the checker; do not add blanket source-folder exclusions.

Treat a failed dependency audit as a failure requiring triage, not automatic upgrades.
Use narrow documented advisories with expiry only after review. CI never rewrites
code. See VALIDATION.md for what was actually run in this implementation.
