# 10 - Evidence, traceability and boundaries of certainty

## Material used to prepare this specification

1. **Latest user architecture request** in the current conversation: requested exact Market-data schema/pipeline/module/interface/roadmap/testing specification. It is authoritative for what this deliverable should cover.
2. **Previous assistant's technical design report** in the conversation: reorganized into the preceding README files, originally including a 12-table model, release snapshots, validation gates, Django modules, seven-phase roadmap (0-6), and test matrix; these details were revised in this archive for an external prepared-data pipeline, 13 entities, and phases 0-7.
3. **User-supplied `Northstar_README_GitHub_Links(2).pdf`**, 12 pages, adapted from the project's README: used as background to establish intended product responsibilities and to distinguish implemented prototype from planned backend features.
4. **User-reported earlier ZHVI analysis** in the conversation: four metro regions, 321 monthly dates, 1,219 populated cells and 65 leading missing observations.

No actual source repository or full Zillow CSV was provided in the current handoff ZIP; neither was programmatically inspected here. Do not interpret this architecture design as verification of existing code or of the source's current live release format.

## PDF content cross-reference

| PDF pages | What the PDF establishes | Where represented |
|---|---|---|
| 1-2 | Product goals, user flow, Utah focus, example UI and eventual simulator | `00_Project_Context`, `01_Recommended_Architecture` |
| 3-4 | Simulator prototype and shared monthly-calculation approach | `00_Project_Context`, out-of-scope boundary |
| 5 | Three logical Django domains; PostgreSQL; separate Python CLI; schema still proposed | `01_Recommended_Architecture`, `03_Django_Module_Structure` |
| 6 | Zillow/FHFA/FRED/PMMS/ACS/Utah sources and important interpretive limits | `00_Project_Context`, `02_PostgreSQL_Schema` |
| 7 | Geographic specificity, appropriate scraping, raw retention, validation, revision/freshness timing | `04_ETL_Validation_Workflow`, `08_Design_Decisions_and_Open_Questions` |
| 8-9 | Financial calculations, assumptions, net worth, rent/buy comparison | Deferred from this Market-data-only phase |
| 9-10 | Forecast targets, model-ready data, simple baseline methods, training cutoffs | `05_Simulation_Interfaces` (future distinctions only) |
| 11 | Forecast backtesting principles and privacy/data-quality tests | `07_Tests_and_Acceptance` (source integrity); model training deferred |
| 12 | Privacy, project files and documentation structure | `00_Project_Context`, `08_Design_Decisions_and_Open_Questions` |

The PDF says the interface screens use example values and that data collection/model predictions were **planned** rather than completed. It also says the database schema/ER diagram had not yet been finalized when written. The files here are therefore proposed target implementation details unless independently confirmed by the real repository.

## Interpretation distinctions that must survive edits

- **Observed data:** Actual source historical values (not a personal housing quote).
- **Calculated historical indicator:** Formula-derived quantity from observations.
- **User assumption:** Chosen scenario input, not measured historical truth.
- **Evaluated forecast:** Future model estimate with training/evaluation provenance; **not built here**.
- **Reference period:** When an economic observation applies.
- **Source publication:** When its original publisher made it available, if known.
- **Retrieval:** When Northstar downloaded/received it.
- **Publication:** When Northstar selected the validated release for use.
- **Geographic label:** Human-readable name.
- **Geographic identity:** Namespace/source code/boundary version; necessary to avoid false equivalence.

## Source/metric caveats carried forward

- ZHVI measures Zillow's typical home-value estimate for a specifically defined area/segment/methodology, not a guaranteed house sale price.
- ZORI measures a particular rent series, not one user's lease or the ACS rent definition.
- FHFA HPI and CPI are indexes, not individual USD amounts.
- PMMS is a benchmark mortgage rate, not a specific loan offer.
- ACS can include estimates, margins of error and multi-year windows; future ingestion must account for these.
- Utah wages, tax and assistance rules require specific geographic/effective-date context; data source permissions must be verified.
- Different geographic definitions are not automatically interchangeable, even when names are similar.

## Proposed versus confirmed requirements

### Confirmed as user requirements

- Market-data emphasis; preserve Django modular monolith and existing compatible Compose services.
- Use PostgreSQL for observations, provenance and source metadata.
- Idempotent import, validation, revisions, safe failure and no CSV access during simulation.
- Clear Market-data/Simulation boundary; no forecasting model implementation yet.
- Accurate initial dataset-quality report counts.

### Proposed by this technical design

- Proposed revised 13-entity schema, with DataArtifact and ReleaseArtifact to support many inputs per prepared release.
- Exact app/file names, service types and management-command CLI.
- Immutable full release snapshots and one active release per dataset.
- Exact validation status enums, issue codes and test IDs.
- Source adapters are owned by the separate GPT-6/Work preparation pipeline; Django owns prepared-data importer.

### Must be verified from actual repository or source bytes

- Existing code/file paths, models, packages, migrations and Docker services.
- Original CSV checksum and actual Zillow region IDs.
- Prior unusual-change exploratory threshold.
- Official dataset release metadata and terms.
- Practical completeness/availability policies when future incremental providers are integrated.

## New user decisions that supersede the older PDF

- Include Weber, Davis, Salt Lake and Morgan counties fully plus northern Utah County through Provo. This is **not** stated in the original older PDF; it is a later scope update.
- GPT-6/ChatGPT Work handles actual source collection and Python preparation; backend consumes final prepared files and reports. Do not reimplement a Django Zillow downloader.
- Add Docker Compose startup, persistent named volumes, separate migration job, idempotent prepared-data sync on each supported start, and manual refresh without restart. These are newer **architecture requirements**, not claims about implemented repository code.

## Editing rules for any future documentation organizer

Keep the above categories separate. If reducing redundancy, do not drop a requirement simply because it appears in several READMEs; consolidate it into a canonical place and cross-link it. If correcting an error or changing the proposal, record the reason in a change log instead of silently overwriting design decisions.
