# Architecture revision changelog — 2026-11-08

## Requested changes

1. External GPT-6/ChatGPT Work workflow owns **actual data collection and Python preparation**. No duplicate source-specific Django ETL.
2. Add Docker Compose and start/refresh instructions, PostgreSQL and artifact persistence, and repeatable **prepared-data import at each supported startup**.
3. Support all needed data sources from ZIP manifests, not only one Zillow raw CSV.
4. Scope updated to full Weber, Davis, Salt Lake and Morgan counties plus the northern Utah County area through Provo; retain four metro research histories separately.

## Detailed differences from original uploaded specification

| Original | Revised |
|---|---|
| Django download+parse+normalize raw Zillow | External Python pipeline does that; Django validates+imports prepared output |
| 12 tables; mandatory single RawArtifact per release | 13 entities: generic DataArtifact and ReleaseArtifact M:N links; versioned release fingerprint |
| Docker integration deferred to final phase | Docker foundation Phase 1; repeatable sync Phase 5 |
| Only import ZHVI for acceptance | Generic multi-dataset prepared bundle, validate each separately; preserve pinned ZHVI regression |
| Old geographic scope based on Salt Lake–Ogden | Four full counties + northern Utah County through Provo, versioned local allowlist; Logan research only |
| Manual downloader-oriented import CLI | `market_import_prepared`, `market_sync_prepared`, `market_status`, no source HTTP in importer |
| No explicit dataset handoff schema | `northstar-prepared-data/v1` manifest + `market-observations/v1` CSV + quality and source hashes |
| Startup may block on import | Migrations block unsafe schema; market sync never blocks web availability |

## Limits of this artifact

- **This is an updated architecture ZIP, not implementation of Docker, Django migrations or data imports.**
- Actual repository paths and dependencies have not been inspected.
- Actual GPT-6/Work data ZIP has not arrived; contract compatibility is pending.
- The included original project PDF has been preserved unchanged for history; newer instructions override outdated scope statements.
