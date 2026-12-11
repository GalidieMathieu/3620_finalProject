# Codex engineering workflows

Use Codex in VS Code from this repository. Model and reasoning selection remain
personal choices. No paid integration or additional MCP server is required.
See [initial audit](INITIAL_AUDIT.md), [validation evidence](VALIDATION.md),
[token optimization and routing examples](TOKEN_OPTIMIZATION.md), and
[verified sources](REFERENCE_SOURCES.md).

## First use

Install development dependencies: `python -m pip install -r requirements-dev.txt`
(Python 3.11+) and `npm ci --prefix frontend` (Node 22.12+).
Run `python scripts/validate_agent_setup.py` and `npm run check --prefix frontend`.
The Python script validates our supported configuration subset and internal references;
it does not prove the VS Code client loaded them.

Trust the project only after reviewing its instructions/configuration. Open a new
Codex conversation in the repository; use the skill selector or type
`$northstar-ui-design-system`. If it is missing, restart the extension and inspect
workspace trust and the ancestor .agents/skills path. See VALIDATION.md for actual
client discovery evidence versus manual steps still unverified.

## Standard development

Inspect git status, the owning module and relevant tests. Start with one matching
workflow. Add another only when the change crosses its boundary. For small edits,
the existing component or service and a focused check are often enough. Open the
linked architecture, design or security reference only for the matching task.

| Task | Skill(s) |
| --- | --- |
| UI foundation or new pattern | northstar-ui-design-system |
| Builder ZIP/source/screenshot | builder-ui-integration |
| Visual consistency review | northstar-ui-review |
| React boundaries/state | frontend-architecture |
| Keyboard/focus/contrast | frontend-accessibility |
| Measured slow interaction | react-performance |
| Django API wiring | frontend-api-integration |
| Endpoint/session hardening | django-api-security |
| Private data/owner access | authorization-privacy |
| Threat review | security-review |
| Domain/service decisions | architecture-review |
| Schema/index/data operations | database-migration-safety |
| Release/measurement/geography | market-data-integrity |
| Financial calculations | financial-math-review |
| Behavioral regression | test-driven-development |
| Diff review | code-review |
| Deployment gate | production-readiness |

Northstar skills in .agents/skills describe activation, boundaries, procedure and
verification. Invoke only applicable skills. Example: “Use $financial-math-review
to review this amortization diff; do not edit files.”

The external skills remain installed. For complex composition or a measured
performance problem, read only the relevant Vercel rule compatible with React 18
and Vite. Use differential-review for a security-sensitive diff when its change
history and blast-radius procedure adds value. Northstar guidance controls local
architecture, theme and safety boundaries.

## Ownership

AGENTS.md contains permanent invariants; skills contain procedures; architecture
documents contain technical decisions; design-system docs define visuals; CI enforces
mechanical checks. Reviewer agents provide independent judgment. Significant changes
get an ADR in [decisions](decisions/0001-engineering-framework.md).

The five roles are architect, frontend-reviewer, security-reviewer, finance-reviewer
and qa-reviewer. Ask for one matching the risk; keep review-only work free of edits.
See [review process](REVIEW_PROCESS.md), [quality commands](CODE_QUALITY.md),
[security model](SECURITY_MODEL.md) and [release checklist](RELEASE_CHECKLIST.md).
