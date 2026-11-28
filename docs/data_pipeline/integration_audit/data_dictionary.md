> Historical input document. Current executed results, schema corrections and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`.

# Data dictionary and unit-of-analysis contracts

## Generic time-series CSVs

Column | Description
--- | ---
`source_id` | Stable collector ID (e.g., `zhvi_metro`, `fred_cpiaucsl`).
`source` | Publisher/source family.
`metric` | Explicit measurement definition. Do not merge unlike metrics.
`geo_id` | Native source ID preserved as **text**; Zillow RegionID is not Census GEOID.
`geo_name` | Human-readable original source geography label.
`geography_level` | `national`, `state`, `metro`, `city`, `zip`, `county`, or `place` (meaning differs by source).
`geographic_precision` | Source-specific caution or geographic identity quality.
`customer_coverage` | Customer-facing coverage eligibility from verified source/geographic scope; metro/US and entire Utah County ACS aggregates are false. A cross-boundary city or ZIP is not automatically approved.
`boundary_review_required` | Zillow city/ZIP records whose inclusion cannot be certified without reviewing the official boundary overlap; true never means the series is absent or deleted.
`research_only` | True for Logan Zillow metropolitan series.
`date` | Source observation/reference period. FRED weekly dates remain original; Zillow dates remain original, not imputed; FHFA quarter ends, ACS survey 2020–2024 is represented by an explicit 2024 reference date **with survey_vintage**.
`value` | Numeric observation; missing stays null/blank, never zero.
`unit` | Native unit, e.g. `percent_not_fraction`, `usd_home_value`, `usd_monthly_rent`, `index_1982_84_equals_100`, `index_FHFA_base_period_verify_layout`.
`time_frequency` | `weekly`, `monthly`, `quarterly`, `five_year_survey`.
`housing_category` | Sample definition or housing type; retained to prevent invalid comparisons.
`seasonal_adjustment` | NSA, SA or smoothed per publisher.
`margin_of_error_90pct` | For ACS only: 90% confidence MOE, same unit as estimate, never silently dropped.
`survey_vintage` | 2020–2024 ACS five-year period; from publisher.
`survey_reference_year` | 2024, the terminal vintage year; **not an annually measured point**.

## Approved geographies

`approved_municipalities.csv` contains official municipal names and coordinates of internal representative points; the inclusion test is whether that point falls in the approved county/corridor union. Cross-boundary municipalities are flagged for review. `customer_coverage.geojson` contains four entire counties plus Utah County clipped at the southernmost latitude of Provo's municipality, a **disclosed approximate** interpretation of the user's southern boundary. This does not guarantee every unincorporated district/census place has been properly matched. A human must review a map after first live download.

`approved_zip_candidates.csv` uses Utah UGRC's **approximate postal ZIP polygons**, never Census ZCTAs. ZIP overlap fractions are computed in longitude/latitude degree coordinates (not surveyed acreage). A ZIP whose geometry intersects the approved corridor is preserved as a research candidate; a ZIP with any meaningful cross-boundary overlap is **flagged and not automatically marked customer eligible**. City boundary crossings are handled similarly. Keep the historical observations, but do not treat an entire cross-boundary ZIP/city aggregate as exact coverage without review.

## Property-tax sample and eventual full extraction

`tax_area_code` | `007 - 0000`-style full tax-area code **as text**; do not collapse to integer.
`county_name` | Morgan (for sample), verified from official report's page header.
`tax_year` | 2025, not publication year 2026.
`rate_certified` | Auditor's certified decimal rate.
`rate_proposed` | Proposed decimal rate.
`rate_final_adopted` | Final adopted decimal rate. **This** is the relevant rate category for property modeling, subject to mapping the property to the correct tax area, exemptions and assessed value rules.
`source_pdf_page` | Printed page 143 for the browser excerpt; full parser returns actual 1-based PDF page number.
`rate_unit` | Fraction of taxable value (0.008298 = 0.8298%); NOT annual bill amount.

Only 4 Morgan tax areas are present in the actual excerpt. Full 2025 statewide/approved-region compilation is pending the original PDF download and parser validation.
