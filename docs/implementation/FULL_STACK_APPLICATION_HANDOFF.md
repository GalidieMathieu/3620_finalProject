# Northstar full-stack application handoff

Northstar runs as one React/Vite application, one Django 5.2/DRF modular monolith, and PostgreSQL/PostGIS. Customer owns authentication, the profile and household facts. Simulation owns Decimal calculations, saved scenarios and frozen comparison runs. Market-data owns publication, permitted-use and geographic eligibility. The external acquisition and preparation pipeline stays outside requests and startup.

The implementation reuses the Simulator editor, charts, API client, scenario revision services and Market-data read services. It reuses the shared fields, dialogs, feedback and theme tokens. Builder's AppShell informed the workspace navigation. Its Onboarding, Finances, Goals and Housing screens informed the planning sequence and organization. The local-storage fixtures and Express service were excluded from the application.

## Routes

| Route | Behavior |
| --- | --- |
| `/`, `/about`, `/privacy`, `/terms` | Public information and account entry. Privacy and terms text is pending owner and legal review. |
| `/signup`, `/login` | Create a Django account and profile together, or sign in by username. Protected navigation preserves a valid workspace destination. |
| `/forgot-password`, `/reset-password#<id>/<token>` | Deliver a reset link using the configured email backend. The page captures the token and removes it from browser history. |
| `/app`, `/app/onboarding` | Household snapshot and resumable seven-step setup. Financial forms save directly to Customer APIs. |
| `/app/finances`, `/app/goals` | User-owned records and goals. Goal progress is a user-entered amount. Primary selection applies to an active goal. |
| `/app/simulator`, `/app/saved` | Manual or Customer baseline, editable alternatives, purchase timing, a three-month income-interruption stress case, frozen revisions and saved comparisons. |
| `/app/housing` | Search and compare eligible home-value and rent series, inspect observations and provenance, or send a reference to the Simulator. |
| `/app/profile`, `/app/settings`, `/app/security` | Display name, preference and account information, projection defaults, password change, export and confirmed erasure. |

Legacy workspace deep links redirect to the matching protected route.

## Customer contracts

Paths are relative to `/api/customer/`. Currency and money fields use USD and Decimal strings for this workspace. Collection reads page at 25 records. Item operations derive ownership from the current Django session. The optional session-user header guards against a stale browser workspace after an account switch.

| Path | Methods and behavior |
| --- | --- |
| `session/` | GET bootstraps a CSRF token and reports the session. POST signs in. DELETE invalidates the session. |
| `register/` | POST with username, email, preferred name, password and confirmation. |
| `password/request/`, `password/reset/`, `password/change/` | POST recovery request, reset confirmation and authenticated password change. |
| `profile/`, `onboarding/` | GET/PATCH profile. PUT saves an onboarding position or completes the final step. |
| `income/`, `expenses/`, `accounts/`, `balances/`, `liabilities/`, `properties/`, `goals/` | GET/POST collection and GET/PATCH/DELETE detail. A liability's item identifier is its account ID. |
| `goals/{id}/primary/` | POST selects an active goal. |
| `dashboard/`, `simulation-baseline/` | GET returns a dated Decimal summary or an editable projection starting point with review notes. |
| `export/`, `delete/` | POST requires the current password. Export returns an attachment of owned structured data with an 8 MiB interactive limit. Erasure removes the private account and its workspace rows. Accounts that retain external evidence or admin privileges require assisted handling. |

The export omits credentials, sessions, uploaded evidence and storage locator rows. Database deletion and infrastructure backup retention are separate. A deleted user can no longer authenticate against a cached session. Production backup retention and a purge/restoration policy need operational verification.

## Session, cookie and origin controls

- The existing Django case-sensitive username is the login identifier. Recovery requires its matching email. Email is deliberately non-unique to preserve older Django records and username uniqueness is database-enforced.
- Account mutations including anonymous login, registration and recovery enforce CSRF. Private DRF operations use session authentication and CSRF checks on unsafe methods. The client bootstraps the masked token from a no-store JSON response and sends it in a header.
- Session and CSRF cookies are HttpOnly and SameSite=Lax. Browser sessions expire after eight hours. Login, logout and password changes rotate session or CSRF material where applicable. Reset tokens expire after one hour and a password reset invalidates the token and old sessions.
- Vite proxies `/api` locally. Production should use a trusted HTTPS reverse proxy and the same origin for UI and API. When proxy scheme handling is enabled, restrict direct backend access and have the proxy strip and set the forwarded scheme header.
- Authentication throttles key on the connection source and, for login, a secret-derived identifier key. The local limits use Django's per-process cache. Multi-worker production needs shared edge enforcement for authentication, recovery, sensitive operations and expensive simulations. Restrict and rate-limit Django admin independently.
- Recovery returns the same response for a valid username/email pair or an unknown pair. Matching accounts still invoke email synchronously, so production SMTP timing can disclose a difference until there is an asynchronous delivery boundary.

[Django 5.2 deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) · [Django CSRF documentation](https://docs.djangoproject.com/en/5.2/ref/csrf/) · [OWASP password recovery guidance](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)

## Database and calculation conventions

Customer migration `0005_workspace_preferences_and_goal_progress` adds a nullable goal progress amount, an empty-default free-text location, and a non-negative check for recorded progress. PostgreSQL 16 can add the constant-default column without a table rewrite. Adding the check validates existing Goal rows while the ALTER TABLE lock is held. No data backfill or Market-data migration is part of this change.

The dashboard uses the profile's local date, matching active USD schedules, annual cadence factors divided by twelve, and each account's latest dated balance. Same-day statement balances take precedence over manual entries and estimates. Totals show partial valuation when some accounts lack usable balances. Known zeroes are preserved. Ambiguous older negative liability balances remain stored and need user review before they can contribute to debt totals.

Simulation starts in the next month after the Customer snapshot. It rounds inputs to cents for the existing engine, which may round each pay stream separately from the dashboard's monthly average. The handoff separates rent from other expenses. If existing debt-payment expenses and candidate debt records overlap without a link, the handoff keeps the expenses and leaves detailed debt modeling to the user. Existing mortgages, property, unclassified balances, uncommon loan conventions and future schedule changes require review before a projection. Goal progress is reported independently and does not add opening cash.

The Django engine evaluates projections, comparisons, purchase dates and stress cases synchronously under existing input and timeline bounds. React renders the returned timelines and compares monthly and plan-year-end balances. A saved scenario seals the submitted editable input and the effective provenance and result at save time. A saved comparison freezes an ordered set of runs at save time. Opening a comparison uses those snapshots. A user can explicitly compare again with the current draft. Saving again can resolve an updated market publication.

## Query configuration and privacy

The session query uses `['auth', 'session']`, revalidates on focus/reconnect, and polls once a minute while the workspace is open. Customer queries key on owner, resource and optional page. Saved-plan keys use owner, item or view, revision and page. Market history keys include series, geography, release, comparison and dates, with a five-minute stale interval. Requests consume TanStack Query's cancellation signal.

Customer writes invalidate the current account's profile, list and dashboard queries. Saved-plan writes invalidate its saved lists and detail keys. Logout and login transitions cancel active requests and remove existing private results. A same-origin broadcast carries only a session-change signal and prompts other tabs to clear results and revalidate. Private data and calculation drafts live in React memory without browser-storage persistence. Rejected 401 and 403 responses trigger session revalidation. Server failures use a general error message. Safe reads retry once for network/5xx failures. Mutations and computations do not retry automatically.

## Market-data availability

Housing discovery searches the reviewed display geography name or identifier within bounded cursor pages. History preserves the measurement definition, source and release identity. The UI shows unavailable states when eligible observations or matched comparison dates are absent. Regional series are area references. Manual Simulation remains usable without a published dataset. The retained-volume review reports no active customer publications. Release status, rights and geography were exercised with synthetic fixtures.

## Startup and verification commands

Create a local `.env` from `.env.example` and set local-only database and Django secrets. Configure `NORTHSTAR_PUBLIC_ORIGIN` to the browser address used for recovery, and use `DJANGO_DEBUG=true` for local development.

```powershell
docker compose up --build -d db migrate api frontend
docker compose logs migrate
Invoke-RestMethod http://localhost:8000/api/ready/
```

Open `http://localhost:5173`. The migration service applies schema updates before the API. In local debug mode the API writes recovery mail under `/tmp/northstar-email` by default. Use `docker compose exec api ls /tmp/northstar-email` to find the message and open it inside the API container. Treat reset links as credentials. A browser-visible origin other than the default requires updating the trusted development origin.

The isolated test Compose manifest uses a dedicated project, named test volumes and synthetic credentials. It mounts no retained database volumes. Use the following checks from the repository root.

```powershell
docker compose -f compose.database-test.yaml -p northstar-fullstack-test --profile tools run --rm backend python manage.py test config apps.customer apps.simulation apps.market_data.tests.test_customer_use apps.market_data.tests.test_analytics --noinput
npm run check --prefix frontend
npm run test:browser --prefix frontend
```

For the full browser suite, expose the isolated API on `127.0.0.1:8018`, with `DJANGO_DEBUG=true`, `FRONTEND_PORT=5178`, and `NORTHSTAR_PUBLIC_ORIGIN=http://127.0.0.1:5178`. Bind a disposable host mail directory to the API's file mailbox and set `NORTHSTAR_E2E_MAIL_DIR` to its host path. Run `npm run test:e2e --prefix frontend`. The reset-email journey requires that directory. Playwright writes local evidence under `frontend/test-results`.

```powershell
$testMail = New-Item -ItemType Directory -Path audit_outputs/northstar-fullstack-mail -Force
docker compose -f compose.database-test.yaml -p northstar-fullstack-test --profile tools run --rm -p 127.0.0.1:8018:8000 -v "$($testMail.FullName):/tmp/northstar-email" -e DJANGO_DEBUG=true -e FRONTEND_PORT=5178 -e NORTHSTAR_PUBLIC_ORIGIN=http://127.0.0.1:5178 backend sh -c 'python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000'
```

In a second terminal, run the browser suite.

```powershell
$env:NORTHSTAR_E2E_MAIL_DIR = (Resolve-Path audit_outputs/northstar-fullstack-mail).Path
npm run test:e2e --prefix frontend
```

## Performance

A warm isolated Linux/Docker run used synthetic inputs and included Decimal calculation and JSON conversion. Across five sequential samples, a three-strategy, 30-year comparison took a median of 139 ms and at most 169 ms. A 12-candidate, 30-year purchase-timing run took a median of 280 ms and at most 332 ms. A separate traced run peaked at 15.01 MiB and 5.30 MiB of Python allocations respectively. These measurements exclude HTTP, database reads for published assumptions and concurrent users.

## Deployment requirements

Before public use, configure `DJANGO_DEBUG=false`, `DJANGO_HTTPS_ONLY=true`, a matching HTTPS `NORTHSTAR_PUBLIC_ORIGIN`, restricted `DJANGO_ALLOWED_HOSTS`, and exact `DJANGO_CSRF_TRUSTED_ORIGINS` if the proxy rewrites Host. Set `DJANGO_TRUST_PROXY_HTTPS` only behind a correctly configured proxy. Configure SMTP through `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_EMAIL_USE_TLS` and `DJANGO_DEFAULT_FROM_EMAIL`. Use deployment-managed secrets and a WSGI/ASGI server. Verify shared throttling, asynchronous recovery delivery, mail delivery, HSTS and a compatible CSP, secure logging, retention, and backup and restore in the intended environment.

## Acceptance checklist

| Gate | Result | Evidence |
| --- | --- | --- |
| Django/PostGIS schema and application | PASS | Django system checks and migration drift checks passed. Migration 0005 applied on isolated PostGIS. 61 backend tests passed, including Customer validation, CSRF, owner denial, exact household balances, Simulation replay and synthetic Market-data eligibility. |
| Normal Docker Compose startup | PASS | The regular images built and the database, API and frontend became healthy in a separate Compose project. The homepage returned 200 and proxied database readiness passed. A CSRF-protected same-origin login request with invalid credentials reached Django and returned 401 on a custom frontend port. |
| Frontend quality | PASS | Type checking, ESLint, Prettier scope, design-token checks, eight unit tests and Vite build passed. |
| Browser journeys A–G | PASS | Two Playwright tests on isolated PostGIS covered signup/onboarding, persisted profile, income/expense and account updates, goal edits, simulation run/save/reopen, recovery email and cross-user denial. They also covered comparison save/reopen, stress, same-browser cross-tab logout, download and confirmed account erasure using disposable users. |
| Browser accessibility and responsive evidence | PASS | Five component-browser tests covered keyboard focus, Escape and WCAG-tagged axe scans/reflow at 1440, 390 and 320 px. The application journey checked homepage axe results and mobile dashboard reflow. Full manual accessibility and screen-reader behavior are NOT VERIFIED. |
| Security review and static checks | PASS | Independent read-only reviews covered session/recovery, Customer ownership, erasure and finance handoff. Source safety, Ruff, Bandit and seven framework regressions passed. npm and pip advisory checks reported no known vulnerabilities at the time of the run. This is not an ASVS certification. |
| Production SMTP and recovery timing | NOT VERIFIED | Local file delivery passed. Matching recovery requests still send mail synchronously, which can expose a timing difference. |
| Retained publication and public deployment | NOT VERIFIED | The isolated run exercised eligibility with synthetic releases. The retained volume and production-like HTTPS, admin lockdown, shared throttling, backup/restore and operational security were outside the executed verification. |
| Queued financial calculations | NOT APPLICABLE | Bounded calculations use the synchronous Django path. No financial worker services were introduced. |
