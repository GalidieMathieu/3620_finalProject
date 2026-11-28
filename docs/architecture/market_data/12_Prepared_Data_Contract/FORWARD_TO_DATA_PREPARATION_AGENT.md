# Forward this to the ChatGPT preparing Northstar's data

The Django application architecture now consumes a **prepared bundle**; it does NOT download/parse provider CSVs. Please adapt your existing data exporter minimally (do not redo downloads) so the final ZIP contains a top-level `manifest.json` conforming to `12_Prepared_Data_Contract/manifest.schema.json` (`northstar-prepared-data/v1`) and normalized per-dataset `market-observations/v1` files using `observations.columns.txt`.

- Include actual SHA-256 for all prepared/quality/raw artifacts referenced and a verified preparation version.
- Include actual executed quality report per dataset; mark unavailable datasets pending/blocked, not fabricated.
- Allow the app scope: all Weber, Davis, Salt Lake and Morgan counties plus northern Utah County through Provo, including Lehi, American Fork, Pleasant Grove, Lindon and Orem. Do not assume the entire Utah County is supported.
- Preserve the previous Salt Lake City/Ogden/Provo/Logan **metro research** set separately. Logan is research-only for customer geographic coverage.
- Label national CPI and mortgage-rate benchmarks as national.
- Preserve source's original units, frequency, geo namespace, survey period/MOE where applicable, data vintages and null publication time if unavailable.
- Include `01_raw_data`, `02_prepared_data`, `03_quality_reports`, Python pipeline and handoff documentation as already planned.
- Remove all API keys/secrets. The ZIP should be ready for a strictly offline Django importer.

If the current data-preparation output differs from the new contract, please add an exporter/adaptation script at the end rather than rewriting the completed collection and transformation pipeline.
