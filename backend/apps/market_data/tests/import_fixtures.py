"""Small synthetic v1 bundles. These are used only in isolated test databases."""

import copy
import csv
import hashlib
import json
from pathlib import Path

from django.conf import settings


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Bundle:
    def __init__(self, root, codes=('fred_mortgage30us',)):
        self.root = Path(root)
        self.root.mkdir(parents=True)
        self.columns = (
            (Path(settings.MARKET_CONTRACT_ROOT) / 'observations.columns.txt')
            .read_text()
            .strip()
            .split(',')
        )
        self.geography = {
            'namespace': 'nation',
            'code': 'US',
            'name': 'United States',
            'level': 'nation',
            'boundary_version': 'not_applicable',
            'property_address_eligible': False,
            'market_data_display_eligible': True,
            'research_only': False,
        }
        self.rows, self.entries, self.qualities = {}, {}, {}
        for code in codes:
            cpi = code == 'fred_cpiaucsl'
            self.rows[code] = [
                {
                    'source_code': 'fred',
                    'dataset_code': code,
                    'series_key': 'fixture-cpi-US' if cpi else 'fixture-rate-US',
                    'metric_code': (
                        'cpi_u_sa_1982_84_100' if cpi else 'pmms_30y_fixed_rate_percent'
                    ),
                    'geography_namespace': 'nation',
                    'geography_code': 'US',
                    'geography_name': 'United States',
                    'geography_level': 'nation',
                    'boundary_version': 'not_applicable',
                    'reference_date': '2024-01-01' if cpi else '2024-01-04',
                    'period_start': '2024-01-01' if cpi else '',
                    'period_end': '2024-01-31' if cpi else '',
                    'value': '300.123' if cpi else '6.1234567890123',
                    'unit': (
                        'index_1982_84_equals_100' if cpi else 'percent_not_fraction'
                    ),
                    'frequency': 'monthly' if cpi else 'weekly',
                    'segment_code': 'not_applicable',
                    'seasonal_adjustment': (
                        'seasonally_adjusted' if cpi else 'not_adjusted'
                    ),
                    'methodology_code': (
                        'fred_CPIAUCSL_published_series'
                        if cpi
                        else 'fred_MORTGAGE30US_published_series'
                    ),
                    'observation_metadata_json': json.dumps(
                        {'fixture_only': True, 'geography': self.geography}
                    ),
                }
            ]
            self.qualities[code] = {
                'status': 'validated',
                'publishable_contract_candidate': True,
                'reconciliation': {
                    'research_records': 1,
                    'exported_records': 1,
                    'excluded_records': 0,
                    'invalid_observations': 0,
                    'missing_observations': 0,
                },
            }
            self.entries[code] = {
                'source_code': 'fred',
                'dataset_code': code,
                'scope_id': 'national_benchmarks_v1',
                'status': 'validated',
                'snapshot_type': 'complete',
                'preparation_version': 'synthetic-fixture/v1',
                'contract_schema': 'market-observations/v1',
                'expected_observations': 1,
                'retrieved_at': None,
                'source_published_at': None,
            }
        self.generated_at = '2026-11-11T00:00:00Z'
        self.extra = []
        self.write()

    def write(self):
        geo = self.root / 'geography.json'
        geo.write_text(json.dumps({'geographies': [self.geography]}))
        for code, rows in self.rows.items():
            folder = self.root / code
            folder.mkdir(exist_ok=True)
            prepared = folder / 'observations.csv'
            with prepared.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.DictWriter(stream, self.columns, lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            quality = folder / 'quality.json'
            self.qualities[code]['reconciliation'].update(
                research_records=len(rows), exported_records=len(rows)
            )
            quality.write_text(json.dumps(self.qualities[code]))
            source = folder / 'source.txt'
            source.write_text(
                f'SYNTHETIC fixture source for {code}; not downloaded provider data'
            )
            self.entries[code].update(
                prepared_file=f'{code}/observations.csv',
                prepared_sha256=digest(prepared),
                quality_report=f'{code}/quality.json',
                quality_sha256=digest(quality),
                expected_observations=len(rows),
                geography_mapping_file='geography.json',
                geography_mapping_sha256=digest(geo),
                input_artifacts=[
                    {
                        'relative_path': f'{code}/source.txt',
                        'sha256': digest(source),
                        'role': 'source_input',
                        'source_url': 'https://fred.stlouisfed.org/',
                        'notes': 'Synthetic fixture bytes, not official source bytes',
                    }
                ],
            )
        self.write_manifest()

    def write_manifest(self):
        self.manifest = {
            'contract_version': 'northstar-prepared-data/v1',
            'generated_at': self.generated_at,
            'datasets': [*self.entries.values(), *self.extra],
        }
        (self.root / 'manifest.json').write_text(json.dumps(self.manifest))

    def corrected(self, code='fred_mortgage30us', value='7.1234567890123'):
        self.rows[code][0]['value'] = value
        self.write()
