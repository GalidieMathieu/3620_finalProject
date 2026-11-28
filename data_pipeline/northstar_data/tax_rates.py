"""Conservative extraction of total 2025 tax-area rates; preserve all rate columns."""

import re
from pathlib import Path
import pandas as pd
from .normalize import SchemaError
from .layout import resolve_existing_path

COUNTIES = {'WEBER', 'DAVIS', 'SALT LAKE', 'MORGAN', 'UTAH'}
TOTAL_RE = re.compile(
    r'^Total for Tax Area\s+([A-Z0-9]+)\s*-\s*([A-Z0-9]+)\s+([0-9]+\.[0-9]{6})\s+([0-9]+\.[0-9]{6})\s+([0-9]+\.[0-9]{6})$'
)


def tax_rates_2025_pdf(path):
    import pdfplumber

    rows = []
    county = None
    with pdfplumber.open(resolve_existing_path(path)) as doc:
        for pageno, page in enumerate(doc.pages, 1):
            text = page.extract_text(x_tolerance=1) or ''
            for line in text.splitlines():
                line = ' '.join(line.strip().split())
                if line.endswith(' COUNTY'):
                    # Reset when entering an OUT-OF-SCOPE county. Otherwise, its tax
                    # areas could be silently mislabeled as the prior in-scope county.
                    candidate = line[:-7].strip()
                    county = candidate if candidate in COUNTIES else None
                m = TOTAL_RE.match(line)
                if m and county in COUNTIES:
                    area1, area2, certified, proposed, final = m.groups()
                    rows.append(
                        {
                            'source_id': 'tax_area_2025',
                            'county_name': county.title(),
                            'tax_year': 2025,
                            'tax_area_code': f'{area1} - {area2}',
                            'rate_certified': float(certified),
                            'rate_proposed': float(proposed),
                            'rate_final_adopted': float(final),
                            'source_pdf_page': pageno,
                            'rate_unit': 'fraction_of_taxable_value',
                        }
                    )
    if not rows:
        raise SchemaError('No tax-area totals parsed: do not use unverified extract')
    out = pd.DataFrame(rows)
    if out.duplicated(['county_name', 'tax_year', 'tax_area_code']).any():
        raise SchemaError('Duplicate tax areas; manual verification required')
    if (~out['rate_final_adopted'].between(0, 0.2)).any():
        raise SchemaError('Tax rates outside plausibility limits')
    return out


def normalize_tax_excerpt(source_path):
    """Only for the human-verified partial page-143 excerpt, not all of 2025."""
    import csv
    from io import StringIO

    text = resolve_existing_path(source_path).read_text(encoding='utf-8')
    table = text.split('BEGIN_EXCERPT_CSV\n', 1)[1].split('\nEND_EXCERPT_CSV', 1)[0]
    df = pd.read_csv(StringIO(table), dtype={'tax_area_code': str})
    return df
