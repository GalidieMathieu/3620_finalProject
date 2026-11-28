"""Source-defined scalar observations; exact Decimals, native dates and explicit exclusions."""

from collections import Counter, defaultdict
import calendar
import csv
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from northstar_data.export_bridge.common import (
    ExportError,
    json_text,
    number_kind,
    sha256,
    write_json,
    write_rows,
)
from .audit import load
from .insurance_html import Tables

COUNTIES = {
    "Weber": "49057",
    "Davis": "49011",
    "Salt Lake": "49035",
    "Morgan": "49029",
    "Utah": "49049",
    "Cache": "49005",
    "Rich": "49033",
    "Summit": "49043",
    "Juab": "49023",
    "Millard": "49027",
    "Sanpete": "49039",
    "Box Elder": "49003",
    "Wasatch": "49051",
}
PRIMARY = {"49057", "49011", "49035", "49029"}
BEDROOMS = ["Efficiency", "One-Bedroom", "Two-Bedroom", "Three-Bedroom", "Four-Bedroom"]


def decimal_value(text):
    kind, value = number_kind(
        str(text).replace("$", "").replace(",", "") if text is not None else ""
    )
    if kind == "invalid":
        raise ExportError("Malformed or nonfinite numerical source value")
    return value


def metric_slug(text):
    return re.sub("[^a-z0-9]+", "_", text.lower()).strip("_")


def observation(
    source,
    dataset,
    metric,
    namespace,
    code,
    name,
    level,
    start,
    end,
    value,
    unit,
    frequency,
    segment,
    adjustment,
    metadata,
    boundary="source_boundary_version_unspecified",
    method=None,
    reference=None,
):
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ExportError("Only finite Decimal values may be exported")
    identity = [
        source,
        dataset,
        metric,
        namespace,
        code,
        boundary,
        frequency,
        segment,
        adjustment,
        method or source + "_publisher_methodology",
    ]
    key = hashlib.sha256(json_text(identity).encode()).hexdigest()
    return dict(
        source_code=source,
        dataset_code=dataset,
        series_key=key,
        metric_code=metric,
        geography_namespace=namespace,
        geography_code=code,
        geography_name=name,
        geography_level=level,
        boundary_version=boundary,
        reference_date=reference or end,
        period_start=start,
        period_end=end,
        value=format(value, "f"),
        unit=unit,
        frequency=frequency,
        segment_code=segment,
        seasonal_adjustment=adjustment,
        methodology_code=identity[-1],
        observation_metadata_json=json_text(metadata),
    )


class NumericalWriter:
    def __init__(self, root, output, columns):
        self.root, self.output, self.columns = Path(root), Path(output), columns
        self.entries = []

    def write(self, key, rows, source_ids, missing=None, excluded=None, candidate=True):
        path = self.output / "numerical/research" / f"{key}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        local = self.output / "numerical/approved_scope_candidates" / f"{key}.csv"
        local.parent.mkdir(parents=True, exist_ok=True)
        seen = set()
        series = defaultdict(set)
        series_definitions = {}
        count = local_count = 0
        geos = set()
        min_date = max_date = None
        with (
            path.open("w", encoding="utf-8", newline="") as stream,
            local.open("w", encoding="utf-8", newline="") as target,
        ):
            writer = csv.DictWriter(stream, self.columns, lineterminator="\n")
            writer.writeheader()
            subset = csv.DictWriter(target, self.columns, lineterminator="\n")
            subset.writeheader()
            for row in rows:
                identity = (row["series_key"], row["reference_date"])
                if identity in seen:
                    raise ExportError("Duplicate numerical series/date: " + key)
                seen.add(identity)
                series[row["series_key"]].add(row["reference_date"])
                series_definitions[row['series_key']] = {
                    field: row[field]
                    for field in [
                        'metric_code',
                        'geography_namespace',
                        'geography_code',
                        'unit',
                        'frequency',
                        'segment_code',
                        'seasonal_adjustment',
                    ]
                }
                metadata = json.loads(row["observation_metadata_json"])
                if len(row["observation_metadata_json"].encode()) > 16384:
                    raise ExportError("Observation metadata exceeds contract bound")
                writer.writerow(row)
                count += 1
                geos.add((row["geography_namespace"], row["geography_code"]))
                min_date = (
                    row["reference_date"]
                    if min_date is None
                    else min(min_date, row["reference_date"])
                )
                max_date = (
                    row["reference_date"]
                    if max_date is None
                    else max(max_date, row["reference_date"])
                )
                if candidate and (
                    metadata.get("county_fips") in PRIMARY
                    or row["geography_level"] == "metro"
                ):
                    subset.writerow(row)
                    local_count += 1
        coverage = []
        for series_key, dates in sorted(series.items()):
            missing_periods = []
            definition = series_definitions[series_key]
            if definition['frequency'] == 'monthly':
                first, last = date.fromisoformat(min(dates)), date.fromisoformat(
                    max(dates)
                )
                year, month = first.year, first.month
                while (year, month) <= (last.year, last.month):
                    label = str(date(year, month, calendar.monthrange(year, month)[1]))
                    if label not in dates:
                        missing_periods.append(label)
                    year, month = (year + 1, 1) if month == 12 else (year, month + 1)
            coverage.append(
                dict(
                    series_key=series_key,
                    **definition,
                    observations=len(dates),
                    first_reference_date=min(dates),
                    last_reference_date=max(dates),
                    missing_months_inside_observed_span=missing_periods,
                )
            )
        coverage_path = self.output / 'quality' / f'{key}.series_coverage.json'
        write_json(coverage_path, coverage)
        quality = dict(
            status="pending",
            preparation_status="verified_file_export",
            expected_observations=count,
            approved_scope_candidate_observations=local_count,
            series=len(series),
            geographies=len(geos),
            minimum_reference_date=min_date,
            maximum_reference_date=max_date,
            missing_values=dict(missing or {}),
            excluded_values=dict(excluded or {}),
            duplicate_series_dates=0,
            series_coverage_file=coverage_path.relative_to(self.root).as_posix(),
            series_coverage_sha256=sha256(coverage_path),
            missing_months_inside_observed_spans=sum(
                len(row['missing_months_inside_observed_span']) for row in coverage
            ),
            publication_approved=False,
            reason="Independent audit and backend metric/geography policy support are pending; research rows do not expand customer coverage.",
        )
        report = self.output / "quality" / f"{key}.json"
        write_json(report, quality)
        entry = dict(
            dataset_code=key,
            research_file=path.relative_to(self.root).as_posix(),
            research_sha256=sha256(path),
            quality_report=report.relative_to(self.root).as_posix(),
            quality_sha256=sha256(report),
            input_sources=source_ids,
            **quality,
        )
        if local_count:
            entry.update(
                candidate_file=local.relative_to(self.root).as_posix(),
                candidate_sha256=sha256(local),
            )
        self.entries.append(entry)
        print(
            "NUMERICAL",
            key,
            count,
            "research rows;",
            local_count,
            "approved-scope candidates",
            flush=True,
        )
        return entry


def redfin_rows(path, key, level, counters):
    metrics = {
        "HOMES SOLD": "count",
        "MEDIAN SALE PRICE NSA ($)": "USD",
        "MEDIAN DAYS ON MARKET (DAYS)": "days",
        "NEW LISTINGS": "count",
        "ACTIVE LISTINGS": "count",
        "INVENTORY": "count",
        "PENDING SALES": "count",
        "MEDIAN NEW LISTING PRICE ($)": "USD",
        "MEDIAN NEW LISTING PRICE PER SQ.FT. ($)": "USD/square_foot",
        "MEDIAN SALE PRICE PER SQ.FT. ($)": "USD/square_foot",
        "MONTHS OF SUPPLY": "months",
        "AVERAGE SALE TO LIST RATIO (%)": "percent",
        "AVERAGE SALE TO ORIGINAL LIST RATIO (%)": "percent",
        "AGE OF INVENTORY (DAYS)": "days",
        "INVENTORY OVER 60 DAYS": "count",
        "OFF MARKET IN ONE WEEK": "count",
        "OFF MARKET IN TWO WEEKS": "count",
    }
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {
            "PERIOD BEGIN",
            "PERIOD END",
            "REGION ID",
            "REGION TYPE",
            "REGION NAME",
            "IS SEASONALLY ADJUSTED",
            "FREQUENCY",
            "LAST UPDATED",
        }
        if not required.issubset(reader.fieldnames or []):
            raise ExportError("Redfin schema missing required columns")
        if "price_drops" in key:
            selected = {
                name: ("percent" if "(%)" in name else "count")
                for name in reader.fieldnames
                if "PRICE DROP" in name
                and not any(tag in name for tag in ["MOM", "YOY", "WOW"])
            }
        else:
            selected = {
                name: unit
                for name, unit in metrics.items()
                if name in reader.fieldnames
            }
            selected.update(
                {
                    name: "percent"
                    for name in reader.fieldnames
                    if "(%)" in name
                    and any(
                        tag in name
                        for tag in [
                            "SHARE SOLD",
                            "PERCENT OFF MARKET",
                            "PERCENT INVENTORY",
                        ]
                    )
                    and not any(tag in name for tag in ["MOM", "YOY", "WOW"])
                }
            )
        if not selected:
            raise ExportError("No approved Redfin level metrics in source")
        counters["metrics"].update(selected)
        for number, row in enumerate(reader, 2):
            county = (
                next(
                    (
                        name
                        for name in COUNTIES
                        if row["REGION NAME"] == name + " County, UT"
                    ),
                    None,
                )
                if level == "county"
                else None
            )
            if level == "county" and county is None:
                continue
            if level == "metro" and not re.fullmatch(
                r"(Salt Lake City|Ogden(?:-Clearfield)?|Provo(?:-Orem)?|Logan), UT(?:-ID)?(?: metro area)?",
                row["REGION NAME"],
            ):
                continue
            if row["REGION TYPE"].lower() != level:
                raise ExportError("Redfin source geography type mismatch")
            begin, end = date.fromisoformat(row["PERIOD BEGIN"]), date.fromisoformat(
                row["PERIOD END"]
            )
            if (
                row["FREQUENCY"] != "Monthly"
                or begin.day != 1
                or (begin.year, begin.month) != (end.year, end.month)
                or end.day != calendar.monthrange(end.year, end.month)[1]
            ):
                raise ExportError(
                    "Redfin monthly period is not a complete source month"
                )
            if row["IS SEASONALLY ADJUSTED"] not in {"true", "false"}:
                raise ExportError("Unknown Redfin seasonal flag")
            counters["source_rows"] += 1
            for column, unit in selected.items():
                value = decimal_value(row[column])
                if value is None:
                    counters["missing"][column] += 1
                    continue
                if value < 0:
                    counters["excluded"][
                        "negative_adjusted_or_invalid_level_value"
                    ] += 1
                    counters["quarantine"].append(
                        dict(
                            source_row=number,
                            source_region_id=row["REGION ID"],
                            period_end=row["PERIOD END"],
                            metric=column,
                            value=row[column],
                            reason="negative_level_preserved_in_raw_excluded_from_observations",
                        )
                    )
                    continue
                adjustment = (
                    "not_seasonally_adjusted"
                    if " NSA " in column or row["IS SEASONALLY ADJUSTED"] == "false"
                    else "seasonally_adjusted"
                )
                metadata = dict(
                    source_row=number,
                    source_column=column,
                    source_value_text=row[column],
                    source_region_type=row["REGION TYPE"],
                    source_last_updated=row["LAST UPDATED"],
                    source_row_seasonally_adjusted=row["IS SEASONALLY ADJUSTED"],
                    county_fips=COUNTIES[county] if county else None,
                    customer_geography_approved=bool(
                        county and COUNTIES[county] in PRIMARY
                    ),
                    research_only=not county or COUNTIES[county] not in PRIMARY,
                    property_specific_use_approved=False,
                    measurement=(
                        "transaction_statistic"
                        if any(tag in column for tag in ["SALE", "SOLD"])
                        else "published_listing_or_inventory_statistic"
                    ),
                    percent_storage=(
                        "publisher_percent_100_means_100_percent"
                        if unit == "percent"
                        else None
                    ),
                )
                segment = (
                    row.get("PROPERTY TYPE") or "publisher_property_type_not_supplied"
                )
                # NSA metrics repeated in both source adjustment rows are distinct
                # source-defined series, even when their measurement itself is NSA.
                segment += "|source_adjustment=" + row["IS SEASONALLY ADJUSTED"]
                yield observation(
                    "redfin",
                    key,
                    "redfin_" + metric_slug(column),
                    "redfin_" + level,
                    row["REGION ID"],
                    row["REGION NAME"],
                    level,
                    str(begin),
                    str(end),
                    value,
                    unit,
                    "monthly",
                    segment,
                    adjustment,
                    metadata,
                )


def hud_rows(raw, family):
    folder = Path(raw) / "01_downloads/rental_benchmarks/hud_api"
    for county, fips in COUNTIES.items():
        document = load(
            folder / f'hud_{"fmr" if family=="fmr" else "il"}_{fips}_latest.json'
        )["data"]
        if not document["county_name"].startswith(county + " County"):
            raise ExportError("HUD county reference mismatch")
        data = document["basicdata"] if family == "fmr" else document
        year = int(data["year"])
        start = f"{year-1}-10-01" if family == "fmr" else ""
        end = f"{year}-09-30" if family == "fmr" else ""
        metadata = dict(
            county_fips=fips,
            hud_entity_id=fips + "99999",
            hud_area=document.get("area_name"),
            source_year=year,
            customer_geography_approved=fips in PRIMARY,
            property_specific_use_approved=False,
            period_is_fiscal_year_label=family == "fmr",
            income_year_label_not_assumed_effective_date=family != "fmr",
            measurement=(
                "gross_policy_rent_not_asking_rent_or_lease"
                if family == "fmr"
                else "policy_income_threshold_not_observed_household_income"
            ),
        )
        if family == "fmr":
            for bedroom, key in enumerate(
                [
                    "Efficiency",
                    "One-Bedroom",
                    "Two-Bedroom",
                    "Three-Bedroom",
                    "Four-Bedroom",
                ]
            ):
                value = decimal_value(data[key])
                if value is None or value <= 0:
                    raise ExportError("Missing/nonpositive HUD FMR value")
                yield observation(
                    "hud",
                    "hud_fmr_fy2027",
                    "hud_gross_monthly_fmr_usd",
                    "hud_county",
                    fips,
                    county + " County",
                    "county",
                    start,
                    end,
                    value,
                    "USD/month",
                    "annual",
                    f"bedrooms_{bedroom}",
                    "not_applicable",
                    metadata | {"bedrooms": bedroom},
                    boundary="hud_fmr_area_fy" + str(year),
                )
        else:
            for category, prefix in [
                ("extremely_low", "il30"),
                ("very_low", "il50"),
                ("low", "il80"),
            ]:
                for size in range(1, 9):
                    value = decimal_value(data[category][f"{prefix}_p{size}"])
                    if value is None or value < 0:
                        raise ExportError("Missing/invalid HUD income threshold")
                    yield observation(
                        "hud",
                        "hud_income_limits_fy2026",
                        "hud_annual_income_limit_usd",
                        "hud_county",
                        fips,
                        county + " County",
                        "county",
                        start,
                        end,
                        value,
                        "USD/year",
                        "annual",
                        f"{category}_household_{size}",
                        "not_applicable",
                        metadata | {"household_size": size, "limit_category": category},
                        boundary="hud_income_area_" + str(year),
                        reference=f"{year}-01-01",
                    )
            value = decimal_value(data["median_income"])
            if value is None or value <= 0:
                raise ExportError("Missing HUD median family income")
            yield observation(
                "hud",
                "hud_income_limits_fy2026",
                "hud_area_median_family_income_usd",
                "hud_county",
                fips,
                county + " County",
                "county",
                start,
                end,
                value,
                "USD/year",
                "annual",
                "area_median_family_income",
                "not_applicable",
                metadata,
                boundary="hud_income_area_" + str(year),
                reference=f"{year}-01-01",
            )


def tax_rows(rows, components=False):
    dataset = "utah_tax_components_2025" if components else "utah_tax_area_rates_2025"
    for row in rows:
        for field in ["certified_rate", "proposed_rate", "adopted_rate"]:
            value = decimal_value(row[field])
            if value is None:
                continue
            code = ":".join(
                [row["county_number"], row["tax_area_id"], row["tax_area_extension"]]
            )
            meta = {
                k: v
                for k, v in row.items()
                if k not in ["certified_rate", "proposed_rate", "adopted_rate"]
            }
            meta.update(
                customer_geography_approved=row["county_fips"] in PRIMARY,
                property_specific_use_approved=False,
                rate_units="decimal_tax_fraction_of_taxable_assessed_value",
                source_rate_column=field,
                county_ordinal_distinct_from_fips=True,
                official_rate_report_date="2026-01-05",
                tax_year=2025,
            )
            yield observation(
                "utah_tax_commission",
                dataset,
                "utah_tax_" + field,
                "utah_tax_area",
                code,
                row["county_name"] + " tax area " + code,
                "tax_area",
                "2025-01-01",
                "2025-12-31",
                value,
                "tax_fraction",
                "annual",
                "tax_entity_" + row["entity_code"] if components else "area_total",
                "not_applicable",
                meta,
                boundary="tax_year_2025_identifiers_geometry_not_assumed",
            )


def insurance_rows(path, counters):
    parser = Tables()
    parser.feed(Path(path).read_text(encoding="utf-8"))
    tables = [
        table
        for table in parser.tables
        if table["rows"] and any("Dwelling" in cell for cell in table["rows"][0])
    ]
    if len(tables) != 4:
        raise ExportError("Incomplete four-scenario insurance source")
    for table in tables:
        match = re.search(r"\b\d{5}\b", table["heading"])
        if not match:
            raise ExportError("Insurance scenario lacks ZIP")
        for cells in table["rows"][1:]:
            if len(cells) != len(table["rows"][0]):
                raise ExportError("Insurance column mismatch")
            for i in range(1, 5):
                value = decimal_value(cells[i])
                counters["cells"] += 1
                if value is None:
                    counters["missing"]["unoffered_insurer_scenario"] += 1
                    continue
                segment = json_text([cells[0], table["rows"][0][i]])
                metadata = dict(
                    insurer=cells[0],
                    coverage_scenario=table["rows"][0][i],
                    scenario_zip=match.group(),
                    hypothetical=True,
                    scenario_terms="2025 one-year hypothetical 10-year-old dwelling; HO3 $450K, liability $300K, medical $1K; deductible $1K except Bear River $2.5K; no special discounts. Renters $50K and condo $100K coverage differ.",
                    not_regional_average_or_personal_quote=True,
                    property_specific_use_approved=False,
                    customer_geography_approved=False,
                )
                yield observation(
                    "utah_insurance_department",
                    "insurance_hypothetical_2025",
                    "hypothetical_annual_insurance_premium_usd",
                    "postal_zip",
                    match.group(),
                    table["heading"],
                    "zip",
                    "",
                    "",
                    value,
                    "USD/year",
                    "annual",
                    segment,
                    "not_applicable",
                    metadata | {"reference_date_is_scenario_year_label": True},
                    boundary="hypothetical_scenario_postal_zip_not_zcta",
                    reference="2025-01-01",
                )
