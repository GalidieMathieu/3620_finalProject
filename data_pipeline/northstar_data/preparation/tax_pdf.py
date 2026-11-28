"""D1-verified physical-column tax PDF parsers, adapted to explicit offline inputs.

Primary PDFium extraction and independent pdfplumber totals must reconcile.
No staging imports, global paths, database access or network calls.
"""

from decimal import Decimal
import json
from pathlib import Path
import re
import pdfplumber
import pypdfium2 as pdfium

RATE = re.compile(r"(?<![\d.])[+-]?\d+\.\d{6}(?!\d)")
AREA = re.compile(r"Tax Area\s+([A-Za-z0-9]{1,12})\s*-\s*([A-Za-z0-9]{1,12})")


def county_reference(county_file):
    document = json.loads(Path(county_file).read_text())
    return {
        x["properties"]["NAME"].upper(): dict(
            county_number=x["properties"]["COUNTYNBR"],
            county_fips=x["properties"]["FIPS_STR"],
        )
        for x in document["features"]
    }


def county_on_page(text, reference):
    for name in reference:
        if re.search(r"^" + re.escape(name) + r" COUNTY\s*$", text, re.M):
            return name
    raise AcquisitionError("Unrecognized official county page heading")


def extract_rates(pdf, county_file):
    reference = county_reference(county_file)
    document = pdfium.PdfDocument(pdf)
    rows = []
    components = []
    issues = []
    pages = []
    pending = None
    pending_components = []
    for page_number, page in enumerate(document, 1):
        textpage = page.get_textpage()
        text = textpage.get_text_range()
        county = county_on_page(text, reference)
        if "2025 Tax Rates by Tax Area" not in text:
            issues.append(dict(page=page_number, code="TAX_YEAR_HEADER"))
        if not re.search(rf"Page\s+{page_number}\s+of\s+{len(document)}", text):
            issues.append(dict(page=page_number, code="PAGE_SEQUENCE"))
        events = []
        for match in AREA.finditer(text):
            x, y, _, top = textpage.get_charbox(match.start())
            before = text[max(0, match.start() - 15) : match.start()]
            events.append(
                dict(
                    y=(y + top) / 2,
                    type="total" if "Total for" in before else "area",
                    area=match.groups(),
                )
            )
        for match in re.finditer(r"(?<!\d)\d{4}(?!\d)", text):
            x, y, _, top = textpage.get_charbox(match.start())
            if 86 <= x <= 113.5 and 50 < (y + top) / 2 < 640:
                events.append(
                    dict(y=(y + top) / 2, type="component", entity_code=match.group())
                )
        headers = [event for event in events if event["type"] in {"area", "total"}]
        events = [
            event
            for event in events
            if event["type"] != "component"
            or not any(abs(event["y"] - header["y"]) < 2 for header in headers)
        ]
        for event in events:
            event["rates"] = {
                "certified_rate": None,
                "proposed_rate": None,
                "adopted_rate": None,
            }
        for match in RATE.finditer(text):
            x, y, _, top = textpage.get_charbox(match.start())
            field = (
                "certified_rate"
                if 400 <= x < 459
                else (
                    "proposed_rate"
                    if 459 <= x < 512
                    else "adopted_rate" if 512 <= x < 570 else None
                )
            )
            if field is None:
                issues.append(
                    dict(page=page_number, code="RATE_OUTSIDE_PRINTED_COLUMNS")
                )
                continue
            candidates = [
                event
                for event in events
                if event["type"] in {"total", "component"}
                and abs(event["y"] - (y + top) / 2) < 2
            ]
            if len(candidates) != 1:
                issues.append(dict(page=page_number, code="RATE_ROW_AMBIGUOUS"))
                continue
            event = candidates[0]
            if event["rates"][field] is not None:
                issues.append(dict(page=page_number, code="DUPLICATE_RATE_CELL"))
            event["rates"][field] = match.group()
        totals = 0
        standalone = []
        for event in sorted(events, key=lambda item: -item["y"]):
            if event["type"] == "area":
                key = (county, *event["area"])
                if pending is not None and key != pending:
                    issues.append(
                        dict(
                            page=page_number,
                            code="UNFINISHED_TAX_AREA",
                            area=list(pending),
                        )
                    )
                if pending != key:
                    pending_components = []
                pending = key
                continue
            if event["type"] == "total":
                if (
                    pending != (county, *event["area"])
                    or event["rates"]["adopted_rate"] is None
                ):
                    issues.append(dict(page=page_number, code="TOTAL_SHAPE_OR_ID"))
                    continue
                record = dict(
                    tax_year=2025,
                    county_name=county,
                    **reference[county],
                    tax_area_id=event["area"][0],
                    tax_area_extension=event["area"][1],
                    **event["rates"],
                    unit="tax_fraction_of_taxable_value",
                    source_page=page_number,
                    component_count=len(pending_components),
                )
                for field, value in event["rates"].items():
                    known = sum(
                        (
                            Decimal(c[field])
                            for c in pending_components
                            if c[field] is not None
                        ),
                        Decimal(0),
                    )
                    if value is not None and known != Decimal(value):
                        issues.append(
                            dict(
                                page=page_number,
                                code="COMPONENT_TOTAL_MISMATCH",
                                area=list(pending),
                                field=field,
                                printed=value,
                                computed=str(known),
                            )
                        )
                rows.append(record)
                components.extend(
                    dict(
                        **component,
                        tax_year=2025,
                        county_name=county,
                        **reference[county],
                        tax_area_id=event["area"][0],
                        tax_area_extension=event["area"][1],
                    )
                    for component in pending_components
                )
                totals += 1
                pending = None
                pending_components = []
            else:
                if pending is None:
                    if all(value is None for value in event["rates"].values()):
                        y = event["y"]
                        standalone.append(
                            dict(
                                entity_code=event["entity_code"],
                                entity_name=textpage.get_text_bounded(
                                    left=120, bottom=y - 3, right=405, top=y + 6
                                ).strip(),
                                note="Standalone entity reference outside any tax area; printed without rates",
                            )
                        )
                        continue
                    issues.append(
                        dict(
                            page=page_number,
                            code="COMPONENT_SHAPE",
                            entity_code=event["entity_code"],
                            y=event["y"],
                        )
                    )
                    continue
                y = event["y"]
                name = textpage.get_text_bounded(
                    left=120, bottom=y - 3, right=405, top=y + 6
                ).strip()
                pending_components.append(
                    dict(
                        entity_code=event["entity_code"],
                        entity_name=name,
                        **event["rates"],
                        source_page=page_number,
                    )
                )
        pages.append(
            dict(
                page=page_number,
                county=county,
                totals=totals,
                standalone_entity_references=standalone,
            )
        )
        textpage.close()
        page.close()
    document.close()
    if pending is not None:
        issues.append(dict(code="UNFINISHED_FINAL_AREA"))
    keys = [
        (x["county_number"], x["tax_area_id"], x["tax_area_extension"]) for x in rows
    ]
    if len(keys) != len(set(keys)):
        issues.append(dict(code="DUPLICATE_TAX_AREA"))
    return rows, components, pages, issues


def independent_totals(pdf, county_file):
    result = {}
    issues = []
    reference = county_reference(county_file)
    with pdfplumber.open(pdf) as document:
        for page_number, page in enumerate(document.pages, 1):
            text = page.extract_text(x_tolerance=2)
            county = county_on_page(text, reference)
            words = page.extract_words(x_tolerance=2)
            for word in words:
                if word["text"] != "Total":
                    continue
                group = sorted(
                    [w for w in words if abs(w["top"] - word["top"]) < 2],
                    key=lambda w: w["x0"],
                )
                line = " ".join(w["text"] for w in group)
                if "Total for Tax Area" not in line:
                    continue
                area = AREA.search(line)
                if area is None:
                    issues.append(
                        dict(page=page_number, code="INDEPENDENT_TOTAL_SHAPE")
                    )
                    continue
                fields = dict(
                    certified_rate=None, proposed_rate=None, adopted_rate=None
                )
                for w in group:
                    if RATE.fullmatch(w["text"]):
                        field = (
                            "certified_rate"
                            if 400 <= w["x0"] < 459
                            else (
                                "proposed_rate"
                                if 459 <= w["x0"] < 512
                                else "adopted_rate" if 512 <= w["x0"] < 570 else None
                            )
                        )
                        if field:
                            fields[field] = w["text"]
                key = (reference[county]["county_number"], *area.groups())
                if key in result:
                    issues.append(dict(page=page_number, code="INDEPENDENT_DUPLICATE"))
                result[key] = [
                    fields["proposed_rate"],
                    fields["certified_rate"],
                    fields["adopted_rate"],
                ]
            if page_number % 50 == 0:
                print(
                    f"TAX INDEPENDENT PDF CHECK {page_number}/{len(document.pages)}",
                    flush=True,
                )
    return result, issues
