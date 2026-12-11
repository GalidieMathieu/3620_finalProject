# Full-stack implementation matrix

The existing React, Django and PostgreSQL/PostGIS application remains the implementation base. BuilderIO.zip provides navigation, onboarding and workspace design references. Its fixture values and server code stay in the archive.

| Area | Existing implementation | Work and acceptance evidence |
| --- | --- | --- |
| Public routes and recovery | React opens the Simulator. Builder supplies workspace screens. | Add public and account routes, validate signup, reset links and return navigation in the browser. |
| Session security | Django username sessions, same-origin proxy and anonymous CSRF bootstrap already exist. | Extend these endpoints with registration and recovery, explicit cookie settings and abuse controls. Verify negative CSRF, credential and token cases. |
| Customer data | Profile, accounts, balances, income, expenses, liability terms, properties, goals and allocations have models and migrations. | Add allowlisted owner-scoped APIs and integration tests. Review migrations separately if constraints need to change. |
| Onboarding and dashboard | Profile already stores onboarding state and answers. Builder screens use fixture values. | Persist resumable steps and compute dated Decimal aggregates from owned data. Verify completion, retries and empty states. |
| React server state | Existing typed Simulation API and component tests. React manages server state locally. | Set up TanStack Query, migrate session and feature requests, verify cancellation and account isolation. |
| Simulator and saved scenarios | Django engine, previews, purchase timing and private revision routes are live in the tree. | Reuse the engine and current result UI, connect the Customer baseline and verify save, reopen and replay. |
| Market data | Simulation-facing references and release guards exist. Retained evidence reports no active publication. | Expose supported bounded reads with provenance and keep manual planning available. Verify eligibility with synthetic releases. |
| Verification | CI, component browser tests, Simulation suites and isolated PostGIS Compose are present. | Add Customer and end-to-end coverage. Run against disposable records and report each unverified gate. |

Implementation order follows the brief. Session security comes first, followed by Customer APIs, workspace integration, Simulation and market wiring, then end-to-end verification.
