# ADR 0003. Classroom examples and quicker financial entry

Date 2026-12-03. Status accepted for local implementation.

The home page opens a public classroom example with three comparisons. The
example fixture comes from the Django Simulation engine through
`scripts/generate_classroom_examples.py`. The route uses static synthetic inputs
and outputs, so opening it makes no API calls. Signed-in users can load the same
inputs into an editable Simulator draft. Saved personal records stay separate.

The optional seeded classroom workspace can open directly from the sign-in page.
Django allows the shortcut in debug mode for a local frontend origin, with CSRF
and a rate limit. The server picks the active, unprivileged account marked by
the seed command. An authenticated session must sign out first. The browser
receives a regular session and opens the owner's saved scenarios.

Customer keeps start and end dates for effective schedules. Migration 0006 adds a
nullable monthly day to income and expenses. The day records when a monthly
amount normally arrives or is due. The dashboard and projections still summarize
recurring amounts at monthly resolution. Existing dates remain intact and
existing rows have no inferred monthly day. One-time records keep a calendar
date. The migration adds nullable columns and range checks and has no backfill.

The accounts form uses the existing Customer accounts endpoint. Optional nested
balance and loan terms are validated and written in the same transaction as the
account. Amounts remain decimal strings. Balance history retains the original
date and source, with same-day edits updating the row for that date and source.
Reads and writes remain scoped to the signed-in account owner. Profile and
settings share one screen. Preferred-city suggestions are place names and do not
determine market eligibility.

Housing discovery uses the existing published-series endpoint, including the
reviewed display geography. The workspace omits the Explorer link after
discovery reports an empty catalog. A user may explicitly use an observed
home value or rent as an editable planning estimate. The interface identifies
the source and period, and the draft carries the series and geography for
Simulation's existing as-of reference lookup.
