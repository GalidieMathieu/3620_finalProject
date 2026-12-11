# Northstar skill context audit

Measured on November 29, 2026. Codex discovered **23 enabled repository skills** before and after the edits: 17 Northstar and six external. The proposed catalog has **15** (12 Northstar, three external). All 23 remain installed and enabled pending approval. SHA-256 comparison confirmed all 120 files inside the six external skill directories retained their original bytes.

## Context cost

The character counts below come from the actual files with normalized line endings. Approximate tokens use four characters per token, rounded. A tokenizer was unavailable. These estimates exclude Codex's prompt wrapper, discovery paths, global skills, system instructions, conversation history, caching and tool output. They do not measure usage or billing.

| Context category | Before, characters (~tokens) | After, characters (~tokens) | Reduction |
| --- | ---: | ---: | ---: |
| Discovery names and descriptions, all 23 | 4,392 (~1,098) | 4,101 (~1,025) | 7% |
| Discovery names and descriptions, custom 17 | 2,280 (~570) | 1,989 (~497) | 13% |
| Root guidance | 4,750 (~1,188) | 2,738 (~685) | 42% |
| Root + frontend | 5,737 (~1,434) | 3,367 (~842) | 41% |
| Root + backend (Customer) | 5,480 (~1,370) | 3,208 (~802) | 41% |
| Root + backend + Simulation | 6,299 (~1,575) | 3,684 (~921) | 42% |
| Root + backend + Market-data | 6,300 (~1,575) | 3,780 (~945) | 40% |
| Root + data pipeline | 5,471 (~1,368) | 3,222 (~806) | 41% |
| Custom skill bodies, total if all opened | 22,531 (~5,633) | 12,164 (~3,041) | 46% |
| Five reviewer TOML files, total inventory | 4,945 (~1,236) | 3,418 (~855) | 31% |

The scoped guidance rows show alternative working paths. Skill bodies are loaded when selected and references only when needed. The five reviewer files are an inventory measure. An actual reviewer may receive its role, instructions, skill metadata, selected bodies and diff evidence separately, so unnecessary delegation can repeat setup and evidence reads plus reviewer output. Savings depend on which roles, files and history a session actually uses. The retained concurrency cap limits simultaneous reviewers to two.

After all proposed removals, the 15 names and descriptions would total 2,602 characters (~651 tokens), 41% below the initial repository discovery text. That is a projection. The enabled catalog currently saves 291 characters (~73 tokens) of discovery text.

External body outliers are shadcn (20,847 characters), frontend-design (9,074), Vercel React Best Practices (6,805) and differential-review (6,769). Their supporting Markdown is conditional. Vercel's performance directory has 74 Markdown files besides `SKILL.md`, totaling 222,129 characters across rules, compiled guidance and README. Across all external skills, those supporting files total 416,812 characters including overlapping compiled material. Read one relevant rule or reference. The upstream `AGENTS.md` files inside two Vercel skills do not apply to routine app work outside their directories.

## What changed

Root guidance now routes by change type. The unconditional list of historical phase documents and repeated test, privacy and data-handling prose moved to the applicable domain or workflow. The canonical ERDs, data preservation, publication approval, owner scoping and financial correctness rules remain in the instruction chain. Custom skill bodies no longer echo their frontmatter or direct every task to the root and quality guide. Reviewer prompts load only the workflow that fits the finding. Release verification, regression testing and measured performance guidance have focused documentation.

## Decisions for all 23 skills

MERGE indicates that durable guidance has a destination and retirement is proposed. The standalone skill still works until the owner approves removing it from discovery. RECOMMEND REMOVAL applies to external skills whose coverage is redundant or outside the current frontend stack.

| Skill | Decision | Scope or proposed replacement |
| --- | --- | --- |
| northstar-ui-design-system | REFOCUS | Canonical tokens and reuse. Include visual checklist only for substantive changes. |
| builder-ui-integration | REFOCUS | Supplied exports/screens. Pair with the design system and add API guidance only for live wiring. |
| northstar-ui-review | MERGE | Reuse and visual checks live in the design system and UI checklist. |
| frontend-architecture | MERGE | Local ownership in architecture rules and API skill. Use Vercel composition for specific React patterns. |
| frontend-accessibility | REFOCUS | Focus, names, contrast, reflow and accessible charts. Distinct manual verification. |
| react-performance | MERGE | Keep measurement workflow in quality commands and use applicable Vercel client rules. |
| frontend-api-integration | REFOCUS | Typed Django endpoints, decimal transport, sessions, CSRF and private cache boundaries. |
| django-api-security | MERGE | Endpoint hardening in the security model. Review in security-review and owner checks in authorization-privacy. |
| authorization-privacy | REFOCUS | Private resource ownership, retention, exports and negative tests. |
| security-review | REFOCUS | Trust boundaries and evidence. Add owner or differential workflows only as relevant. |
| architecture-review | REFOCUS | Domain boundaries, dependencies and versioned contracts. |
| database-migration-safety | REFOCUS | Schema evolution, SQL review, bounded operations and recovery. |
| market-data-integrity | REFOCUS | Provenance, geographic meaning, measurement, rights and publication. |
| financial-math-review | REFOCUS | Independent reference arithmetic and ledger invariants. |
| test-driven-development | MERGE | Regression procedure in quality commands and evidence standard in code-review. |
| code-review | REFOCUS | Requested diff review and test gaps. |
| production-readiness | REFOCUS | Evidence for a release candidate and its environment. |
| differential-review | KEEP | Security-sensitive diff analysis with history and blast-radius checks. |
| frontend-design | RECOMMEND REMOVAL | Generic greenfield direction overlaps Northstar's established design system. |
| shadcn | RECOMMEND REMOVAL | The app currently uses native controls and plain CSS. Reconsider for a justified shadcn project. |
| vercel-composition-patterns | KEEP | Targeted composition/state rules. Skip React 19-specific advice on React 18. |
| vercel-react-best-practices | KEEP | Targeted client rendering, bundle and waterfall rules. Skip Next.js/server-specific guidance. |
| web-design-guidelines | RECOMMEND REMOVAL | Northstar's visual/a11y workflows cover ordinary reviews. The external workflow can fetch additional guidance. |

Approval is needed to retire the five merged custom entries and three recommended external entries. No files were moved, disabled or removed. Changing the required inventory and validating discovery would be part of an approved retirement.

## Selection exercises

Expected routes from the rewritten descriptions and scoped instructions. App-server discovery verified availability. Actual model selection and review dispatch depend on the task, client and session and were not exercised.

| Representative request | Always applicable repository guidance | Start with | Usually skip | Independent reviewer |
| --- | --- | --- | --- | --- |
| Change padding on an existing dashboard card | Root + frontend | Existing component and spacing token. Design skill if selecting a new shared token. | Builder, accessibility audit, architecture, security, database and finance | None |
| Import a Builder.io financial results screen | Root + frontend | Builder integration + design system. Add API or accessibility only for changed data or interaction. | Financial math, database and general Vercel guidance unless needed | Frontend if the imported interactions or responsive changes are substantial |
| Implement a Django financial-profile endpoint | Root + backend | Authorization/privacy. Add Django API security for request/session controls and a focused negative test. | Visual, frontend API absent React work, finance and migration absent schema work | Security for the new private-data boundary |
| Fix mortgage amortization | Root + backend + Simulation | Financial math and focused numerical regression. Test-first if it helps reproduce the bug. | UI, Builder, DB and market skills absent corresponding changes | Finance for material calculation impact |
| Update a PostgreSQL market-data migration | Root + backend + Market-data | Migration safety. Add market integrity if release/provenance or geography is affected. | UI, React, Builder, and financial math absent changed assumptions | Architecture for material schema/contract risk |
| Conduct a security review | Root + targeted subtrees | Security review. Add privacy for ownership or differential-review for a risky diff. | UI, finance, migrations and release readiness unless directly implicated | Security when independent review is requested or warranted |
| Review a production deployment | Root + relevant touched subtrees | Production readiness. Use security, migration or market workflows for concrete release gates. | Builder, generic UI, composition and performance advice absent corresponding evidence | QA for evidence and a domain reviewer for a distinct material risk |

## Verification and limits

- PASS — YAML/TOML validation, repository links, inventory and validator regressions. The validator checks the supported project subset from [Codex configuration and agent references](REFERENCE_SOURCES.md).
- PASS — Strict app-server startup check, workflow YAML parsing, Ruff and `git diff --check`. See [framework validation](VALIDATION.md) for the earlier runtime and browser checks.
- PASS — Installed Codex 0.171.0-alpha.13 app server returned 23 enabled repository skills from both root and `frontend/`, with no discovery errors before or after the edits.
- PASS — App-server `config/read` found the project layer and the expected on-request, workspace-write and two-reviewer defaults. The server reported the layer disabled in this client context. The inspected values are the file defaults. Effective project settings and actual custom role invocation remain NOT VERIFIED. No trust settings were changed.
- NOT RUN — live model prompts across the seven scenarios, VS Code UI selection and measured billing/token logs. The routing table is a task-to-skill evaluation, not a claim of automatic activation.

The largest measured recurring reduction is the shorter root/path guidance. Narrower descriptions and conditional references also reduce the reasons to read another workflow. Model routing, repeated context across reviewers and cached-token accounting remain client-dependent.
