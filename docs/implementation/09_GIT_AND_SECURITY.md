# 09 — Git, environment and operational security

## Reconstructing root safely

- Inspect whether a Git root already exists and whether `frontend/` and `backend/` are separate repos. Do not remove `.git` or overwrite working code.
- If a new monorepo is truly necessary, propose and execute a **non-destructive** merge/import preserving history where practical. If preserving full separate history is out of scope for F0, clearly document a migration option rather than deleting history.
- Keep the `docs/architecture/market_data/` documentation as a reference at root. Avoid having two contradictory root READMEs; this package's root README is a handoff until Codex writes the actual application README.

## Sensitive data handling

- `.env` ignored, `.env.example` committed with placeholders; no real DB passwords, FRED/Census keys or personal customer data in repo, screenshots or generated archives.
- pgAdmin dev only; localhost-bound; do not open DB or pgAdmin to public interfaces by default.
- Source archived PDFs/data can have licensing constraints; keep raw external data outside Git and don't expose downloads publicly without review.
- Use fixed- or version-pinned dependencies, not a blind unbounded `latest` in final implementation. Record exact tested Python and Node versions.
- Importer must enforce path containment and a controlled artifact root, not arbitrary user file paths or links.
- No destructive reset commands in standard run scripts. Make backup/restore for DB and artifact storage an explicit later operations task.
