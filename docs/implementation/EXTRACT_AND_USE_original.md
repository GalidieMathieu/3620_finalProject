# Single-extraction setup

This combined ZIP has one top-level `Northstar/` directory. It contains both the implementation handoff **and the complete extracted verified market-data pipeline** at `Northstar/data/`. You no longer need to find or add the earlier ~204 MB ZIP separately.

## If root does not yet exist

Extract this ZIP in the directory where you want the project. Open the resulting `Northstar/` directory in VS Code.

## If your root exists

Extract to a temporary directory, then merge the **contents** of the new `Northstar/` into the actual project root. Preserve any existing frontend/backend/Git files, compare overlapping specs, and do not delete existing working sources.

## Next steps for Codex

Start with `IMPLEMENTATION_START_HERE.md`, `data_pipeline/README.md`, and `docs/implementation/prompts/01_ROOT_FOUNDATION.md`. Follow the phase gates. **The source data and pipeline are already here; do not download again.** F0 should build and test the app shell, not transform the datasets. The compatible v1 export is a targeted later step, not a reason to redo collection.

## Repositories and Docker

A root `.gitignore` is supplied. Do not force-add raw or prepared third-party data to Git or Docker images. Ensure `compose.yaml` contexts don't include the `data_pipeline` dataset folder in app image builds. Preserve named DB volumes across ordinary restarts.
