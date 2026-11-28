"""Offline county-qualified nomenclature extraction; D1 parser with explicit paths."""

import re
import pdfplumber
from .tax_pdf import county_reference, county_on_page


def identifier_candidates(value, county_number, known):
    """Exact county-qualified strings first; normalization is only a review candidate."""
    value = str(value).strip()
    exact = (county_number, value, "0000")
    if exact in known:
        return "EXACT_IDENTIFIER", [exact]
    parts = re.fullmatch(r"([A-Za-z0-9]+)\s*-\s*([A-Za-z0-9]+)", value)
    if parts and (county_number, parts[1], parts[2]) in known:
        return "EXACT_AREA_EXTENSION", [(county_number, parts[1], parts[2])]
    candidates = []
    if value.isdigit() and len(value) < 3:
        key = (county_number, value.zfill(3), "0000")
        if key in known:
            candidates.append(key)
    if candidates:
        return "NORMALIZED_REVIEW_CANDIDATE", candidates
    return "UNMATCHED", []


def nomenclature(pdf, county_file):
    reference = county_reference(county_file)
    rows = []
    page_info = []
    with pdfplumber.open(pdf) as document:
        for index, page in enumerate(document.pages, 1):
            text = page.extract_text()
            county = county_on_page(text, reference)
            words = page.extract_words(x_tolerance=2)
            ext_headers = [w for w in words if w["text"] == "EXT" and w["top"] < 180]
            ext_center = ext_headers[0]["x0"] if ext_headers else None
            count = 0
            for word in words:
                if (
                    word["text"] != reference[county]["county_number"]
                    or word["x0"] >= 160
                    or word["top"] < 60
                ):
                    continue
                line = sorted(
                    [w for w in words if abs(w["top"] - word["top"]) < 2],
                    key=lambda w: w["x0"],
                )
                if not line or line[0] != word or len(line) < 3:
                    continue
                if not re.fullmatch("[A-Za-z0-9]{1,12}", line[1]["text"]):
                    continue
                extension = [
                    w
                    for w in line[2:]
                    if ext_center is not None
                    and ext_center - 25 <= w["x0"] < ext_center + 30
                ]
                ext = "".join(w["text"] for w in extension) if extension else "0000"
                description = " ".join(
                    w["text"] for w in line[2:] if w not in extension
                )
                rows.append(
                    dict(
                        tax_year=2025,
                        county_name=county,
                        **reference[county],
                        tax_area_id=line[1]["text"],
                        tax_area_extension=ext,
                        nomenclature=description,
                        source_page=index,
                    )
                )
                count += 1
            page_info.append(
                dict(
                    page=index,
                    county=county,
                    text_characters=len(text),
                    parsed_area_rows=count,
                )
            )
            if index % 25 == 0:
                print(f"NOMENCLATURE QA {index}/{len(document.pages)}", flush=True)
    return rows, page_info
