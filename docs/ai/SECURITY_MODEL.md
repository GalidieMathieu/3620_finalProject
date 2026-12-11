# Security model

This is a threat model and review standard, not a production certification.
Observed controls are in config/settings.py, apps/customer/session.py,
apps/simulation/views.py and Market-data import/publication services.

| Asset / boundary | Threat | Required control and evidence |
| --- | --- | --- |
| Browser → session endpoint | Forged login/mutation, credential disclosure | CSRF, same-origin credentials, input limits, no secret logs; session tests |
| Authenticated user → scenarios/revisions/runs | Cross-account ID substitution or mass assignment | Owner-scoped lookup and server-owned owner field; two-user read/write/replay/delete tests |
| Public market discovery → services | Unbounded scans or restricted-source exposure | Bounded inputs/pagination, throttle and rights/geography predicates; unavailable responses |
| Prepared file → importer | Path traversal, tampering, oversized/malformed content | Existing path/hash/schema/size checks; hostile small fixtures |
| Imported research → publication | Rights or geographic misrepresentation | Independent approval/use/validation/coverage gates; active release preserved on failure |
| Saved configuration → engine | Resource exhaustion or invalid arithmetic | Serializer bounds, finite decimal inputs, horizon limits and regression tests |
| Logs/exports/backups → operators | Financial or credential disclosure | Minimal redacted logging, least privilege, retention and verified deletion/restore |
| Dependency/CI → build | Supply chain or secret exposure | Locks, audits, read-only CI permissions, no secrets on untrusted PRs |

Existing middleware includes SecurityMiddleware, CSRF, session/authentication and
clickjacking protection. Simulation private views explicitly require session
authentication; public market views intentionally allow anonymous use with throttling.
These observations are starting points for tests, not proof every endpoint is safe.

When changing a Django API control, inspect the affected permissions, serializer,
allowed methods, request bounds and sanitized responses. Verify session and CSRF
behavior, CORS/origins, throttling, file handling and relevant settings. Add a
negative regression with synthetic inputs and run Django system checks. Add the
owner-isolation workflow only when the changed resource is private.

Deployment gaps to verify: HTTPS termination, secure session/CSRF cookies, HSTS,
allowed hosts/origins, DEBUG disabled, protected admin, login abuse controls,
shared throttling where multiple workers run, monitoring, backup restoration,
retention/export/erasure implementation and secret rotation. Do not suppress
`check --deploy` warnings to declare readiness. No production settings change is
implied by this framework assignment.

Review authorization separately from authentication. Never test against real customer
records or print .env. Use synthetic users and small fixtures. A finding names an
actual file/path, reachable input, consequence and confidence; speculation remains
a question. Review-only agents do not remediate code.
