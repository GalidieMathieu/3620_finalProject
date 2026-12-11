# Reference sources

Verified 2026-11-29 through official web pages. The shell manual downloader could not
connect; its failure is not evidence that the published documentation was unavailable.
No third-party skill collection or assistant integration was installed.

| Source | Applied decision |
| --- | --- |
| [Codex skills](https://developers.openai.com/codex/skills) | Repository .agents/skills, SKILL.md frontmatter, automatic discovery and explicit invocation |
| [AGENTS.md](https://developers.openai.com/codex/guides/agents-md) | Root invariants and scoped directory guidance |
| [Codex config](https://developers.openai.com/codex/config-basic) | Trusted project defaults, on-request approval, workspace sandbox |
| [Custom agents](https://developers.openai.com/codex/multi-agent) | Standalone name/description/developer_instructions; parent permissions; capability reductions |
| [Agent Skills specification](https://agentskills.io/specification) | YAML name/description constraints and progressive disclosure |
| [Django 5.2 security](https://docs.djangoproject.com/en/5.2/topics/security/) | CSRF, sessions, untrusted inputs and environment hardening |
| [OWASP API object authorization](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/) | Ownership is checked separately from login |
| [WCAG overview](https://www.w3.org/WAI/standards-guidelines/wcag/) | Relevant WCAG 2.2 AA checks plus manual evidence |
| [ESLint configuration](https://eslint.org/docs/latest/use/configure/configuration-files) | Flat configuration and targeted scopes |
| [Vitest guide](https://vitest.dev/guide/) | Vite-compatible small unit tests |
| [Playwright configuration](https://playwright.dev/docs/test-configuration) | One-worker browser checks with isolated dev server |

The validator enforces a deliberately small reviewed subset, not every valid key in
future Codex releases. Before expanding it, verify official schema and installed
client support. Syntax validation, actual discovery and VS Code UI selection are
different evidence levels. Models remain user-selected.

Other public skill collections listed in the assignment are optional research
material; none were copied or claimed as reviewed.
