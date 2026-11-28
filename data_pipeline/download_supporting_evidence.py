"""Archive official source documentation and API schemas without credentials."""

from pathlib import Path
from northstar_data.layout import data_dir, resolve_legacy_path
import datetime, hashlib, json, requests, concurrent.futures
from northstar_data.config import SOURCES

root = Path(__file__).resolve().parents[1]
folder = data_dir(root, '01_raw_data') / 'source_documentation'
folder.mkdir(exist_ok=True)
urls = {
    'fhfa_specifications.xlsx': 'https://www.fhfa.gov/document/d/hpi/hpi_specifications.xlsx',
    'fhfa_faq.html': 'https://www.fhfa.gov/faqs/hpi',
    'zillow_metrics_terms.html': 'https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/',
    'zillow_terms.html': 'https://www.zillow.com/corporate/terms-of-use/',
    'zillow_data_definitions.html': 'https://www.zillow.com/research/data/',
    'fred_mortgage_definition.html': 'https://fred.stlouisfed.org/series/MORTGAGE30US',
    'fred_cpi_definition.html': 'https://fred.stlouisfed.org/series/CPIAUCSL',
    'tax_area_landing.html': 'https://tax.utah.gov/propertytax/rates/area-rates/',
    'tax_crosswalk_landing.html': 'https://tax.utah.gov/propertytax/rates/nomenclature/',
    'acs_DP03.json': 'https://api.census.gov/data/2024/acs/acs5/profile/groups/DP03.json',
    'acs_DP04.json': 'https://api.census.gov/data/2024/acs/acs5/profile/groups/DP04.json',
    **{
        k + '_metadata.json': SOURCES[k].url + '?f=pjson'
        for k in ['gis_counties', 'gis_municipal', 'gis_zips']
    },
}


def get(item):
    name, url = item
    record = {'name': name, 'url': url}
    try:
        r = requests.get(url, timeout=40)
        record.update(
            status_code=r.status_code,
            content_type=r.headers.get('Content-Type'),
            retrieved_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        )
        if r.status_code == 200:
            (folder / name).write_bytes(r.content)
            record.update(
                raw_path=str((folder / name).relative_to(root)),
                bytes=len(r.content),
                sha256=hashlib.sha256(r.content).hexdigest(),
            )
    except Exception as e:
        record['error_type'] = type(e).__name__
    return record


with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(get, urls.items()))
(root / '03_quality_reports/documentation_provenance.json').write_text(
    json.dumps(records, indent=2)
)
print([(r['name'], r.get('status_code', r.get('error_type'))) for r in records])
