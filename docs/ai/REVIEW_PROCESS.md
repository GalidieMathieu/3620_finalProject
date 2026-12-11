# Review process

Review the diff with owning contracts and callers. Fix substantive findings, rerun
affected checks and report residual limitations. Use Critical/High/Medium/Low plus
file/line, evidence, consequence, precise fix and confidence. “No findings” still
lists untested paths. Separate existing defects from regressions.

Use architect for boundaries, frontend-reviewer for UI, security-reviewer for trust
and privacy, finance-reviewer for arithmetic/provenance, qa-reviewer for evidence.
Use a matching reviewer when requested or when a material risk merits independent
judgment. A small styling or prose edit needs focused checks. A React feature may
need frontend review if it changes interaction or API behavior. Choose security
for authentication, finance for calculation changes, architecture for structural
changes, and QA for significant verification gaps. A release may need more than
one role with distinct evidence. Keep review tasks scoped to avoid repeated reads.

Custom agent TOML deliberately omits model/effort settings. The current documented
schema inherits parent permissions and does not accept per-agent sandbox overrides.
Supported apps/plugins/memories/request-permissions capabilities are disabled here;
shell inspection remains available. Those switches do not remove every write tool.
No-edit instructions are behavioral, not a sandbox guarantee.

For enforced read-only review, select a read-only parent session (CLI equivalent:
`codex --sandbox read-only`) before spawning a reviewer. In a coding session reviewers
must only inspect; let the parent run tests that write artifacts. No change to global
permissions, model choice or MCP configuration is needed. Runtime tool restrictions
depend on the installed client and managed policy; inspect them rather than assume.

Review order for risky work: scope/contracts → authorization/data safety → arithmetic
or component behavior → regression evidence → deployment implications. Publication
and deployment require their own existing approvals; passing review is not approval.
