"""Reuse prepared records to project the canonical public schema; never import."""

import calendar
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import struct

from .storage import dump, sha, source_for, SOURCES, write_csv

VERSION = 'northstar-schema-files/1.0.0'
NULL = '\\N'


def identity(table, key):
    """Stable export-local bigint, not an assertion about live database IDs."""
    return (
        int(hashlib.sha256((table + ':' + str(key)).encode()).hexdigest()[:15], 16) + 1
    )


def exact_numeric(value, precision=34, scale=18):
    try:
        d = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not d.is_finite():
        return None
    text = format(d, 'f')
    whole, _, frac = text.lstrip('-+').partition('.')
    if len(whole.lstrip('0')) > precision - scale or len(frac.rstrip('0')) > scale:
        return None
    return text


def read_csv(path):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


class Export:
    def __init__(self, root):
        csv.field_size_limit(2**31 - 1)
        self.root = root
        self.out = root / 'data/sql_ready/v1'
        self.catalog = json.loads(
            (root / 'docs/architecture/postgre/SCHEMA_CATALOG.json').read_text()
        )
        self.tables = {t['name']: t for t in self.catalog['tables']}
        self.index = json.loads((root / 'data/relocation_index.json').read_text())
        self.files = {}
        self.counts = Counter()
        self.dimension = defaultdict(dict)
        self.observations = {}
        self.statistics = defaultdict(Counter)
        self.dispositions = {}
        self.issues = []
        self.now = datetime.now(timezone.utc).isoformat()
        self.dataset_releases = {}
        self.feature_ids = {}
        self.layer_ids = {}
        self.instruments = {}
        self.instrument_series = set()
        self.source_rows = list(
            csv.DictReader(
                (root / 'docs/data/DATA_RELOCATION_MANIFEST.csv').open(encoding='utf-8')
            )
        )
        self.by_old = {x['original_path']: x for x in self.source_rows}

    def resolve(self, path):
        path = str(path).replace('\\', '/')
        return self.root / self.index['paths'].get(path, path)

    def emit(self, table, row):
        columns = [c['name'] for c in self.tables[table]['columns']]
        if set(row) != set(columns):
            raise ValueError(f'{table}: wrong columns {set(row) ^ set(columns)}')
        if table not in self.files:
            path = self.out / 'public' / (table + '.csv.gz')
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = path.open('wb')
            gz = gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0)
            text = io.TextIOWrapper(gz, encoding='utf-8', newline='')
            writer = csv.writer(text, lineterminator='\n')
            writer.writerow(columns)
            self.files[table] = (path, raw, text, writer)

        def cell(x):
            if x is None:
                return NULL
            if isinstance(x, bool):
                return str(x).lower()
            if isinstance(x, (dict, list)):
                return json.dumps(
                    x, separators=(',', ':'), ensure_ascii=True, allow_nan=False
                )
            return x

        self.files[table][3].writerow([cell(row[k]) for k in columns])
        self.counts[table] += 1

    def dim(self, table, key, row):
        if key in self.dimension[table]:
            return self.dimension[table][key]
        ident = identity(table, key)
        self.emit(table, {'id': ident, **row})
        self.dimension[table][key] = ident
        return ident

    def artifact(self, path, kind='prepared'):
        rel = self.index['paths'].get(
            str(path).replace('\\', '/'), str(path).replace('\\', '/')
        )
        p = self.root / rel
        h = sha(p)
        return self.dim(
            'market_data_dataartifact',
            h,
            {
                'sha256': h,
                'storage_path': rel,
                'kind': kind,
                'content_type': 'application/octet-stream',
                'size_bytes': p.stat().st_size,
                'original_filename': p.name,
                'source_url': None,
                'first_seen_at': self.now,
                'retrieved_at': None,
                'metadata': {
                    'content_identity': 'sha256',
                    'local_retention_only': True,
                    'original_locations_index': 'docs/data/DATA_RELOCATION_MANIFEST.csv',
                    'acquisition_date_unknown_unless_receipt': True,
                },
            },
        )

    def geo(self, namespace, code, name, level, version, state=None):
        key = (namespace, code, version)
        return self.dim(
            'market_data_geography',
            str(key),
            {
                'namespace': namespace,
                'external_code': code,
                'name': name,
                'level': level,
                'state_code': state,
                'boundary_version': version,
                'metadata': {'property_eligible': False, 'version_not_inferred': True},
            },
        )

    def dataset(
        self,
        code,
        path,
        source=None,
        kind='numerical',
        rights='SOURCE_SPECIFIC_NO_PUBLICATION_APPROVAL',
        definition='',
    ):
        if code in self.dataset_releases:
            return self.dataset_releases[code]
        source = source or source_for(str(path))
        publisher, home = SOURCES.get(source, (source, ''))
        sid = self.dim(
            'market_data_datasource',
            source,
            {
                'code': source,
                'name': publisher,
                'homepage_url': home,
                'documentation_url': None,
                'terms_url': None,
                'access_method': 'local',
                'created_at': self.now,
            },
        )
        did = self.dim(
            'market_data_marketdataset',
            code,
            {
                'source_id': sid,
                'code': code,
                'name': code.replace('_', ' '),
                'description': definition,
                'source_url': None,
                'methodology_url': None,
                'configuration': {
                    'rights': rights,
                    'publication_approved': False,
                    'file_export_only': True,
                },
                'active': True,
                'last_checked_at': None,
                'payload_kind': kind,
            },
        )
        h = sha(self.resolve(path))
        fingerprint = hashlib.sha256((code + h + VERSION).encode()).hexdigest()
        rid = self.dim(
            'market_data_datasetrelease',
            code,
            {
                'dataset_id': did,
                'release_fingerprint': fingerprint,
                'contract_version': 'northstar-table-files/v1',
                'preparation_version': VERSION,
                'source_version_label': h,
                'source_published_at': None,
                'first_seen_at': self.now,
                'validation_state': 'pending',
                'validation_summary': {
                    'file_contract': 'validated separately in manifest',
                    'publication_approved': False,
                },
                'validated_at': None,
                'created_at': self.now,
            },
        )
        aid = self.artifact(path)
        self.emit(
            'market_data_releaseartifact',
            {
                'id': identity('market_data_releaseartifact', (rid, aid)),
                'release_id': rid,
                'artifact_id': aid,
                'role': 'source_input',
                'position': 0,
            },
        )
        self.dataset_releases[code] = (did, rid)
        self.dispositions[code] = {
            'dataset': code,
            'prepared_input': str(path),
            'prepared_sha256': h,
            'target_tables': 'market_data_marketdataset|market_data_datasetrelease|market_data_dataartifact|market_data_releaseartifact',
            'rights': rights,
            'definition': definition,
            'disposition': 'PRESERVED_RESEARCH_ARTIFACT_UNLESS_RECORDS_PROJECTED',
            'original_count_claim': '',
            'original_records_examined': 0,
        }
        return did, rid

    def observe(
        self,
        code,
        path,
        metric,
        value,
        unit,
        geo,
        start,
        end,
        ref,
        frequency,
        segment='unsegmented',
        source_key=None,
        metadata=None,
        source_row=1,
        seasonal='not_applicable',
        method='preserved_publisher_definition',
    ):
        stat = self.statistics[code]
        stat['candidate_scalar_cells'] += 1
        if value in ('', None, NULL, '\\\\N', '.'):
            stat['missing_cells'] += 1
            return
        if frequency not in ('weekly', 'monthly', 'quarterly', 'annual', 'multi_year'):
            stat['schema_frequency_blocked'] += 1
            return
        numeric = exact_numeric(value)
        if numeric is None:
            stat['numeric_precision_or_nonfinite_blocked'] += 1
            return
        did, rid = self.dataset_releases[code]
        gid = self.geo(*geo)
        mid = self.dim(
            'market_data_marketmetric',
            metric,
            {
                'code': metric,
                'name': metric.replace('_', ' '),
                'definition': 'Native measurement: '
                + metric
                + '. Preserve source dictionary, unit and observation metadata; no conversion inferred.',
                'unit': unit,
                'measurement_type': 'source_defined',
                'metadata': {
                    'native_definition_artifact': self.dispositions[code][
                        'prepared_sha256'
                    ]
                },
            },
        )
        dims = (code, metric, gid, frequency, segment, seasonal, method)
        key = hashlib.sha256(repr(dims).encode()).hexdigest()
        series = self.dim(
            'market_data_marketseries',
            key,
            {
                'dataset_id': did,
                'metric_id': mid,
                'geography_id': gid,
                'source_series_key': source_key or key,
                'frequency': frequency,
                'segment_code': segment,
                'seasonal_adjustment': seasonal,
                'methodology_code': method,
                'description': self.dispositions[code]['definition'],
                'is_active': True,
            },
        )
        instrument = (metadata or {}).get('instrument')
        if instrument in self.instruments and series not in self.instrument_series:
            self.emit(
                'market_data_instrument_series',
                {
                    'series_id': series,
                    'instrument_id': self.instruments[instrument],
                    'return_basis': 'research_proxy',
                    'currency': 'USD',
                    'distribution_treatment': 'native_proxy_definition_not_trade_reconstruction',
                    'price_adjustment': 'vendor_or_factor_proxy_see_observation_metadata',
                    'calendar_code': 'source_reporting_calendar',
                },
            )
            self.instrument_series.add(series)
        obskey = (rid, series, ref)
        if obskey in self.observations:
            if self.observations[obskey] != Decimal(numeric):
                raise ValueError('Conflicting duplicate observation: ' + code)
            # Repeated physical input cannot overwrite an already accepted value.
            stat['duplicate_series_dates_excluded'] += 1
            return
        self.observations[obskey] = Decimal(numeric)
        meta = dict(metadata or {})
        meta.update(
            prepared_sha256=self.dispositions[code]['prepared_sha256'],
            prepared_row=source_row,
            publication_approved=False,
            property_eligibility=False,
        )
        if len(json.dumps(meta, ensure_ascii=True).encode()) > 16000:
            raise ValueError('Metadata exceeds bounded JSON: ' + code)
        self.emit(
            'market_data_marketobservation',
            {
                'id': identity('market_data_marketobservation', obskey),
                'release_id': rid,
                'series_id': series,
                'reference_date': ref,
                'period_start': start or None,
                'period_end': end or None,
                'value': numeric,
                'validation_status': 'warning_accepted',
                'source_row_number': source_row,
                'observation_metadata': meta,
            },
        )
        stat['import_observations'] += 1
        self.dispositions[code]['disposition'] = 'FILE_READY_WITH_DOCUMENTED_USE_LIMITS'
        self.dispositions[code]['target_tables'] += (
            ''
            if 'marketobservation' in self.dispositions[code]['target_tables']
            else '|market_data_marketseries|market_data_marketmetric|market_data_geography|market_data_marketobservation'
        )

    def numerical19(self):
        legacy = json.loads(
            (self.root / 'market_import_drop/manifest.json').read_text()
        )
        paths = [
            ('market_import_drop/' + d['prepared_file'], d['dataset_code'])
            for d in legacy['datasets']
            if d['status'] == 'validated'
        ]
        manifest = json.loads(
            (self.root / 'data/reports/acquired/manifest.json').read_text()
        )
        for d in manifest['numerical_datasets']:
            paths.append((d['research_file'], d['dataset_code']))
        for path, code in paths:
            self.dataset(
                code,
                path,
                definition='Reused verified 19-column preparation; source namespace, native metric/unit/segment and period retained.',
            )
            for i, x in enumerate(read_csv(self.resolve(path)), 1):
                self.dispositions[code]['original_records_examined'] += 1
                meta = json.loads(x.get('observation_metadata_json') or '{}')
                self.observe(
                    code,
                    path,
                    x['metric_code'],
                    x['value'],
                    x['unit'],
                    (
                        x['geography_namespace'],
                        x['geography_code'],
                        x['geography_name'],
                        x['geography_level'],
                        x['boundary_version'],
                    ),
                    x['period_start'],
                    x['period_end'],
                    x['reference_date'],
                    x['frequency'],
                    x['segment_code'],
                    x['series_key'],
                    meta,
                    i,
                    x['seasonal_adjustment'],
                    x['methodology_code'],
                )

    def expansion(self):
        rp = self.root / 'data/reports/acquired/v4-fa705c1c85f0ef84a1f24149'
        inv = list(read_csv(rp / 'PREPARED_DATASET_INVENTORY.csv'))
        instrument_input = next(
            x for x in inv if x['dataset'] == 'investment_instrument_reference'
        )
        for x in read_csv(self.resolve(instrument_input['path'])):
            key = (x['identifier_namespace'], x['instrument_id'])
            ident = self.dim(
                'market_data_instrument',
                str(key),
                {
                    'namespace': key[0],
                    'external_code': key[1],
                    'name': key[1] + ' (source-scoped research identifier)',
                    'asset_class': x['asset_class'],
                    'quote_currency': x['currency'],
                    'source_dataset_id': None,
                    'definition': {
                        'native_classification_note': x['classification_note'],
                        'tradable_source_flag': x['tradable_instrument'],
                        'fees_or_holdings_verified': False,
                        'publication_approved': False,
                    },
                },
            )
            self.instruments[key[1]] = ident
        approved = {
            x['possible_acs2024_place_code']
            for x in read_csv(
                self.resolve(
                    next(
                        x['path']
                        for x in inv
                        if x['dataset'] == 'approved_municipality_reference'
                    )
                )
            )
        }
        dictionaries = {}
        for item in inv:
            if item['dataset'].endswith('table_dictionary'):
                for x in read_csv(self.resolve(item['path'])):
                    if x['src_table_id'].lower() in (
                        'b25002',
                        'b25004',
                        'b25031',
                        'b25141',
                        'b25142',
                        'b25143',
                    ):
                        try:
                            line = int(float(x['src_line']))
                        except ValueError:
                            continue
                        if str(float(line)) == x['src_line']:
                            dictionaries[(x['src_table_id'].lower(), line)] = {
                                k: v for k, v in x.items() if k.startswith('src_')
                            }
        for item in inv:
            code, path = item['dataset'], item['path']
            self.dataset(
                code, path, rights=item['rights'], definition=item['definition']
            )
            self.dispositions[code]['original_count_claim'] = item['rows']
            if item['status'] == 'QUARANTINED':
                self.dispositions[code][
                    'disposition'
                ] = 'QUARANTINED_NEVER_IMPORT_AS_MEASUREMENTS'
                continue
            if code.startswith('acs_2024_') and code.split('_')[-1] in (
                'b25002',
                'b25004',
                'b25031',
                'b25141',
                'b25142',
                'b25143',
            ):
                table = code.split('_')[-1]
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    native = x['src_geo_id']
                    allowed = (
                        native.startswith('1600000US') and native[9:] in approved
                    ) or native in {
                        '0400000US49',
                        '0500000US49057',
                        '0500000US49011',
                        '0500000US49035',
                        '0500000US49029',
                        '0100000US',
                    }
                    if not allowed:
                        self.statistics[code][
                            'native_rows_outside_selected_reference_scope'
                        ] += 1
                        continue
                    self.statistics[code]['native_rows_in_scope'] += 1
                    level = (
                        'city'
                        if native.startswith('160')
                        else (
                            'county'
                            if native.startswith('050')
                            else 'state' if native.startswith('040') else 'nation'
                        )
                    )
                    five = '5year' in code
                    for k, v in x.items():
                        if not k.startswith('src_' + table + '_e'):
                            continue
                        line = int(k[-3:])
                        shell = dictionaries.get((table, line), {})
                        if v.startswith('-'):
                            self.statistics[code][
                                'source_coded_estimate_cells_excluded'
                            ] += 1
                            continue
                        self.observe(
                            code,
                            path,
                            'acs2024_' + table + '_' + k[-3:] + '_estimate',
                            v,
                            (
                                'USD_2024/month'
                                if table in ('b25031', 'b25143')
                                else 'housing_units'
                            ),
                            (
                                'census_geo_id',
                                native,
                                native,
                                level,
                                'acs2024_native_geography',
                            ),
                            '2020-01-01' if five else '2024-01-01',
                            '2024-12-31',
                            '2024-12-31',
                            'multi_year' if five else 'annual',
                            metadata={
                                'native_geo_id': native,
                                'table_shell': shell,
                                'native_moe90': x.get(k.replace('_e', '_m')),
                                'estimate_raw': v,
                                'pool': '2020-2024' if five else '2024',
                            },
                            source_row=i,
                        )
            elif code in (
                'pilot_french_us_market_monthly',
                'pilot_french_ex_us_market_monthly',
            ):
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    name = (
                        'FRENCH_US'
                        if code == 'pilot_french_us_market_monthly'
                        else 'FRENCH_EX_US'
                    )
                    self.observe(
                        code,
                        path,
                        'french_market_total_return_proxy',
                        x['src_total_return_decimal'],
                        'fraction',
                        (
                            'currency_reporting_reference',
                            'US',
                            'US dollar reporting reference; not asset holdings geography',
                            'nation',
                            'reporting_reference_not_holdings',
                        ),
                        x['src_period_start'],
                        x['src_period_end'],
                        x['src_period_end'],
                        'monthly',
                        segment=name,
                        metadata={
                            'instrument': name,
                            'research_universe': x['src_research_universe'],
                            'geography_use': 'USD reporting reference only, not underlying portfolio geography',
                            'research_proxy': True,
                            'value_origin': 'Mkt-RF plus RF',
                            'currency': x['src_currency'],
                            'not_investable_instrument': True,
                        },
                        source_row=i,
                    )
            elif code in (
                'alpha_monthly_adjusted_return_proxies',
                'historical_matched_annual_returns',
                'historical_matched_risk_statistics',
            ):
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    name = x.get('instrument_id', x.get('series_id'))
                    annual = 'annual_return_decimal' in x
                    stats = 'statistic' in x
                    val = x.get(
                        'monthly_return_decimal',
                        x.get('annual_return_decimal', x.get('value_decimal')),
                    )
                    start = x.get('period_start', x.get('window_start'))
                    end = x.get('period_end', x.get('window_end'))
                    self.observe(
                        code,
                        path,
                        'research_'
                        + (
                            x['statistic']
                            if stats
                            else 'annual_return' if annual else 'monthly_return'
                        ),
                        val,
                        'fraction',
                        (
                            'currency_reporting_reference',
                            'US',
                            'US dollar reporting reference; not asset holdings geography',
                            'nation',
                            'reporting_reference_not_holdings',
                        ),
                        start,
                        end,
                        end,
                        'multi_year' if stats else 'annual' if annual else 'monthly',
                        segment=name,
                        metadata={
                            'research_only': True,
                            'native_measurement_basis': x.get(
                                'measurement_basis', 'vendor_adjusted_close_ratio'
                            ),
                            'no_forecast': True,
                            'instrument': name,
                        },
                        source_row=i,
                    )
            elif code == 'bls_state_county_unemployment':
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    self.observe(
                        code,
                        path,
                        'bls_unemployment_rate',
                        x['value_percent'],
                        'percent',
                        (
                            x['geography_namespace'],
                            x['geography_id'],
                            x['geography_id'],
                            (
                                'state'
                                if x['geography_namespace'] == 'us_state_fips'
                                else 'county'
                            ),
                            'bls_native_geography',
                        ),
                        x['period_start'],
                        x['period_end'],
                        x['period_end'],
                        'monthly',
                        seasonal=x['seasonal_adjustment'],
                        source_row=i,
                        metadata={
                            'footnotes_json': x['footnotes_json'],
                            'quality_flags': x['quality_flags'],
                        },
                    )
            elif code == 'fred_macro_reference_observations':
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    d = x['source_date']
                    freq = x['source_frequency'].lower()
                    self.observe(
                        code,
                        path,
                        'fred_' + x['series_id'].lower(),
                        x['value_numeric'],
                        x['source_units'],
                        (
                            'fred_nation',
                            'US',
                            'United States',
                            'nation',
                            'fred_series_native_scope',
                        ),
                        None,
                        None,
                        d,
                        freq,
                        metadata={
                            'measurement_class': x['measurement_class'],
                            'frequency_native': x['source_frequency'],
                            'source_value': x['source_value'],
                            'realtime_start': x['realtime_start'],
                            'realtime_end': x['realtime_end'],
                        },
                        source_row=i,
                        seasonal=x['seasonal_adjustment'],
                    )
            elif code == 'rental_advertised_listing_snapshot':
                for i, x in enumerate(read_csv(self.resolve(path)), 1):
                    self.dispositions[code]['original_records_examined'] += 1
                    if (
                        'garage' in x['property_type_source'].lower()
                        and 'no garage' not in x['property_type_source'].lower()
                    ):
                        self.issues.append(
                            {
                                'dataset': code,
                                'source_artifact_sha256': x['ns_artifact_id'],
                                'source_row': x['ns_source_row'],
                                'reason': 'GARAGE_CATEGORY_NOT_RESIDENTIAL',
                                'action': 'QUARANTINE_FOR_HOUSING_USE; raw and prior releases unchanged',
                            }
                        )
                        self.statistics[code][
                            'garage_offers_excluded_from_housing'
                        ] += 1
                    else:
                        self.statistics[code]['snapshot_frequency_schema_blocked'] += 1
                self.dispositions[code][
                    'disposition'
                ] = 'RESEARCH_ARTIFACT_SNAPSHOT_SCHEMA_MISMATCH; THREE_GARAGE_OFFERS_QUARANTINED'
            elif code.startswith(('treasury_', 'budgetleases_')) or code in (
                'rental_sample_asking_benchmarks',
                'alpha_monthly_instrument_observations',
            ):
                self.dispositions[code][
                    'disposition'
                ] = 'RESEARCH_ARTIFACT_DAILY_OR_SNAPSHOT_FREQUENCY_UNSUPPORTED_BY_CURRENT_SCHEMA'
            elif code.startswith(
                (
                    'sba_',
                    'acs_pums',
                    'pilot_acs',
                    'pilot_bds',
                    'fhfa_appraisal',
                    'fhfa_uad',
                )
            ):
                self.dispositions[code][
                    'disposition'
                ] = 'RESEARCH_NATIVE_GRAIN_NO_LOSSLESS_FACT_TABLE; SOURCE_ARTIFACT_MAPPED'
            elif code in (
                'historical_matched_rolling_returns',
                'historical_negative_months',
                'historical_drawdown_episodes',
            ):
                self.dispositions[code][
                    'disposition'
                ] = 'DERIVED_OVERLAPPING_WINDOW_OR_REPEATED_SUBSET; PRESERVED_NOT_DOUBLE_COUNTED'
            else:
                self.dispositions[code][
                    'disposition'
                ] = 'REFERENCE_OR_RESEARCH_ARTIFACT; EXACT_BYTES_MAPPED'

    def manual(self):
        """Use already transcribed monthly marginals; no fake joint city/type/bedroom cube."""
        selected = {
            'ZUMPER_37_CITIES_BY_EXACT_BEDROOM.csv',
            'ZUMPER_37_CITIES_BY_PROPERTY_TYPE.csv',
            'ZUMPER_CITY_SOURCE_SNAPSHOTS.csv',
            'RESEARCH_ONLY_HISTORICAL_RENTOMETER_PERCENTILES.csv',
        }
        allpaths = sorted(
            set(
                x['final_destination']
                for x in self.source_rows
                if x['source_name'] == 'manual-37-city-package'
            )
        )
        for path in allpaths:
            filename = Path(path).name
            if filename not in selected:
                continue
            code = 'manual_' + Path(filename).stem.lower()
            self.dataset(
                code,
                path,
                source='manual-37-city-package',
                rights='PRIVATE_RESEARCH_ONLY_RIGHTS_UNCONFIRMED',
                definition='User-supplied/manual publisher-page transcription; not a publisher-original download. Separate marginal measurements; no joint-cube inference.',
            )
            for i, x in enumerate(read_csv(self.resolve(path)), 1):
                self.dispositions[code]['original_records_examined'] += 1
                month = x.get(
                    'period',
                    x.get('observed_month', x.get('source_observation_date', '')),
                )
                if len(month) != 7:
                    self.statistics[code]['undecodable_native_period'] += 1
                    continue
                year, m = map(int, month.split('-'))
                start = month + '-01'
                end = f'{month}-{calendar.monthrange(year,m)[1]:02d}'
                segment = json.dumps(
                    {
                        k: x[k]
                        for k in (
                            'property_type',
                            'bedrooms',
                            'bedrooms_exact',
                            'bedroom_category',
                        )
                        if k in x
                    },
                    separators=(',', ':'),
                )
                fields = [
                    k
                    for k in x
                    if k.startswith('reported_')
                    and (
                        k.endswith('_usd')
                        or k.endswith('_usd_month')
                        or k == 'reported_monthly_rent_usd'
                    )
                ]
                for field in fields:
                    self.observe(
                        code,
                        path,
                        'manual_' + field,
                        x[field],
                        'USD/month',
                        (
                            'manual_source_city_label',
                            x['city'] + ',UT',
                            x['city'],
                            'city',
                            'manual_transcription_no_polygon_join',
                        ),
                        start,
                        end,
                        end,
                        'monthly',
                        segment=segment,
                        source_row=i,
                        metadata={
                            'origin': 'USER_SUPPLIED_MANUAL_TRANSCRIPTION',
                            'source_url_locally_documented': x.get('source_url'),
                            'rights': 'PRIVATE_RESEARCH_ONLY_RIGHTS_UNCONFIRMED',
                            'period_label': month,
                            'capture_date_as_supplied': x.get('viewed_date'),
                            'reference_date_is_month_label_not_observation_date': True,
                            'complete_calendar_month_sample_not_claimed': True,
                            'not_joint_type_bedroom_cube': True,
                            'publisher_metric': x.get('metric', 'source_transcribed'),
                        },
                    )

    def spatial(self):
        d2 = json.loads((self.root / 'data/reports/acquired/manifest.json').read_text())
        for layer in d2['spatial_datasets']:
            path = layer['path']
            code = layer['source_id']
            did, rid = self.dataset(
                code,
                path,
                kind='spatial',
                definition='D2 prepared spatial representation; native fields and quality flags retained, no repair or property eligibility upgrade.',
            )
            aid = self.artifact(path)
            lid = identity('market_data_spatial_layer', code)
            self.layer_ids[code] = lid
            p = self.resolve(path)
            con = sqlite3.connect(
                p.resolve().as_uri() + '?mode=ro&immutable=1', uri=True
            )
            name, srid = con.execute(
                'SELECT table_name,srs_id FROM gpkg_contents'
            ).fetchone()
            cur = con.execute('SELECT * FROM "' + name.replace('"', '""') + '"')
            columns = [d[0] for d in cur.description]
            self.emit(
                'market_data_spatial_layer',
                {
                    'id': lid,
                    'release_id': rid,
                    'artifact_id': aid,
                    'source_id': code,
                    'layer_name': name,
                    'layer_kind': {'basic': 'parcel_basic', 'lir': 'parcel_lir'}.get(
                        layer['kind'], layer['kind']
                    ),
                    'native_srid': srid,
                    'geometry_mode': layer['geometry_mode'],
                    'source_vintage_label': None,
                    'feature_count': layer['counts']['features'],
                    'source_identifier_kind': 'ns_record_id',
                    'descriptor': {
                        'input_sha256': layer['sha256'],
                        'quality_flags_retained': True,
                        'analysis_geometry_not_generated': True,
                    },
                },
            )
            n = 0
            for vals in cur:
                x = dict(zip(columns, vals))
                record = x['ns_record_id']
                fid = identity('market_data_spatial_feature', record)
                self.feature_ids[record] = fid
                blob = x.get('geom')
                ewkb = None
                if blob:
                    # GeoPackage envelope header, then unchanged WKB. Set EWKB SRID flag only.
                    flag = blob[3]
                    envelope = (flag >> 1) & 7
                    offset = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[envelope]
                    wkb = blob[offset:]
                    order = '<' if wkb[0] == 1 else '>'
                    typ = struct.unpack(order + 'I', wkb[1:5])[0]
                    ewkb = (
                        wkb[:1]
                        + struct.pack(order + 'I', typ | 0x20000000)
                        + struct.pack(order + 'I', srid)
                        + wkb[5:]
                    ).hex()

                def b(k):
                    return bool(x[k]) if x.get(k) is not None else None

                attrs = {
                    k: v
                    for k, v in x.items()
                    if not k.startswith('ns_') and k != 'geom'
                }
                self.emit(
                    'market_data_spatial_feature',
                    {
                        'id': fid,
                        'layer_id': lid,
                        'source_record_id': record,
                        'source_oid': str(x['ns_source_oid']),
                        'native_srid': srid,
                        'native_geom': ewkb,
                        'analysis_geom': None,
                        'county_fips': x.get('ns_county_fips'),
                        'source_vintage': x.get('ns_source_vintage'),
                        'geometry_missing': b('ns_geometry_missing'),
                        'geometry_valid': b('ns_geometry_valid'),
                        'county_boundary_checked': b('ns_county_boundary_checked'),
                        'outside_source_county': b('ns_outside_source_county'),
                        'crosses_county_boundary': b('ns_crosses_county_boundary'),
                        'display_candidate': b('ns_display_candidate'),
                        'property_eligible': False,
                        'native_attributes': attrs,
                        'quality_details': {
                            'geometry_mode': x.get('ns_geometry_mode'),
                            'coverage_class': x.get('ns_coverage_class'),
                            'source_fid': x.get('ns_fid'),
                            'prepared_geometry_flags_reused': True,
                        },
                    },
                )
                n += 1
            con.close()
            if n != layer['counts']['features']:
                raise ValueError('Spatial row reconciliation failed: ' + code)
            self.dispositions[code].update(
                original_records_examined=n,
                disposition='SPATIAL_FILE_READY_NATIVE_SRID_AND_QUALITY_RETAINED',
                target_tables=self.dispositions[code]['target_tables']
                + '|market_data_spatial_layer|market_data_spatial_feature',
            )
            self.statistics[code]['spatial_features'] = n
            print('Spatial projected:', code, n, flush=True)

    def relationships(self):
        base = 'data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/'
        for filename in (
            'address_parcel_matches.csv',
            'parcel_tax_candidates.csv',
            'zip_to_county.csv',
            'county_to_zip.csv',
            'tax_nomenclature.csv',
        ):
            path = base + filename
            code = 'd2_relation_' + Path(filename).stem
            did, rid = self.dataset(
                code,
                path,
                kind='relations',
                definition='Source relationship outcomes and candidates; not approval of parcel/tax/property use.',
            )
            for i, x in enumerate(read_csv(self.resolve(path)), 1):
                self.dispositions[code]['original_records_examined'] += 1
                if filename == 'address_parcel_matches.csv':
                    mid = identity('market_data_address_parcel_match', (code, i))
                    address = self.feature_ids.get(x['address_record_id'])
                    if address is None:
                        raise ValueError('Missing address feature FK')
                    self.emit(
                        'market_data_address_parcel_match',
                        {
                            'id': mid,
                            'release_id': rid,
                            'address_feature_id': address,
                            'literal_source_parcel_identifier': x[
                                'source_parcel_identifier'
                            ]
                            or None,
                            'classification': x['classification'],
                            'property_specific_use_approved': False,
                        },
                    )
                    for pos, record in enumerate(
                        json.loads(x['spatial_candidate_record_ids_json']), 1
                    ):
                        if record not in self.feature_ids:
                            raise ValueError('Unresolved parcel candidate FK')
                        self.emit(
                            'market_data_address_parcel_candidate',
                            {
                                'id': identity(
                                    'market_data_address_parcel_candidate', (mid, pos)
                                ),
                                'match_id': mid,
                                'parcel_feature_id': self.feature_ids[record],
                                'position': pos,
                            },
                        )
                elif filename == 'parcel_tax_candidates.csv':
                    gid = identity('market_data_parcel_tax_group', (code, i))
                    self.emit(
                        'market_data_parcel_tax_group',
                        {
                            'id': gid,
                            'release_id': rid,
                            'parcel_layer_id': self.layer_ids[x['source_id']],
                            'county_fips': x['county_fips'],
                            'county_ordinal': x['county_ordinal'],
                            'tax_district_source': x['tax_district_source'] or None,
                            'source_asof_vintage': x['source_asof_vintage'] or None,
                            'rate_year': x['rate_year'],
                            'classification': x['classification'],
                            'represented_feature_count': x['parcel_features'],
                            'assessment_year_verified': False,
                            'property_specific_use_approved': False,
                        },
                    )
                    for pos, key in enumerate(
                        json.loads(x['candidate_tax_area_keys_json']), 1
                    ):
                        tax = self.geo(
                            'utah_tax_area',
                            key,
                            key,
                            'tax_area',
                            'tax_year_2025_identifiers_geometry_not_assumed',
                        )
                        self.emit(
                            'market_data_parcel_tax_candidate_key',
                            {
                                'id': identity(
                                    'market_data_parcel_tax_candidate_key', (gid, pos)
                                ),
                                'group_id': gid,
                                'tax_area_geography_id': tax,
                                'position': pos,
                            },
                        )
                elif filename in ('zip_to_county.csv', 'county_to_zip.csv'):
                    z = self.geo(
                        'postal_zip',
                        x['postal_zip'],
                        x['postal_zip'],
                        'zip',
                        'hud_crosswalk_2026q2',
                    )
                    c = self.geo(
                        'us_county_fips',
                        x['county_fips'],
                        x['county_fips'],
                        'county',
                        'hud_crosswalk_2026q2',
                    )
                    self.emit(
                        'market_data_zip_county_crosswalk',
                        {
                            'id': identity(
                                'market_data_zip_county_crosswalk', (code, i)
                            ),
                            'release_id': rid,
                            'postal_zip_geography_id': z,
                            'county_geography_id': c,
                            'direction': x['direction'],
                            'source_year': x['year'],
                            'source_quarter': x['quarter'],
                            'ratio_origin_code': x['ratio_origin_geography'],
                            'res_ratio': x['res_ratio'],
                            'bus_ratio': x['bus_ratio'],
                            'oth_ratio': x['oth_ratio'],
                            'tot_ratio': x['tot_ratio'],
                            'property_specific_use_approved': False,
                        },
                    )
                else:
                    key = (
                        x['county_number']
                        + ':'
                        + x['tax_area_id']
                        + ':'
                        + x['tax_area_extension']
                    )
                    g = self.geo(
                        'utah_tax_area',
                        key,
                        key,
                        'tax_area',
                        'tax_year_2025_identifiers_geometry_not_assumed',
                    )
                    self.emit(
                        'market_data_tax_nomenclature',
                        {
                            'id': identity('market_data_tax_nomenclature', (code, i)),
                            'release_id': rid,
                            'tax_area_geography_id': g,
                            'source_row_number': i,
                            'tax_year': x['tax_year'],
                            'nomenclature': x['nomenclature'],
                            'source_page': x['source_page'],
                        },
                    )
            self.dispositions[code][
                'disposition'
            ] = 'RELATION_FILE_READY_CANDIDATES_NOT_ELIGIBILITY'

    def finish(self):
        for path, raw, text, writer in self.files.values():
            text.close()
            raw.close()
        levels = self.catalog['fk_topological_levels']
        order = [n for level in levels for n in level if n in self.files]
        files = []
        for i, name in enumerate(order, 1):
            p = self.files[name][0]
            files.append(
                {
                    'table': 'public.' + name,
                    'file': p.relative_to(self.root).as_posix(),
                    'sha256': sha(p),
                    'bytes': p.stat().st_size,
                    'records': self.counts[name],
                    'columns': [c['name'] for c in self.tables[name]['columns']],
                    'import_sequence': i,
                    'conflict_handling': 'Stage in isolation; reconcile canonical natural keys and remap export-local IDs; identical file SHA is a NOOP; never overwrite finalized releases',
                    'schema_status': self.tables[name]['status'],
                }
            )
        absent = []
        for t in self.catalog['tables']:
            if t['name'] not in self.files:
                owned = t['owner'] not in ('market_data',)
                absent.append(
                    {
                        'table': 'public.' + t['name'],
                        'disposition': (
                            'APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS'
                            if owned
                            else 'NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED'
                        ),
                        'reason': 'Do not fabricate account, scenario, import-run or publication records; optional projections require verified semantic mapping.',
                    }
                )
        for code, d in self.dispositions.items():
            d.update(self.statistics[code])
        allfields = sorted({k for d in self.dispositions.values() for k in d})
        write_csv(
            self.root / 'docs/data/DATASET_DISPOSITIONS.csv',
            [{k: d.get(k, '') for k in allfields} for d in self.dispositions.values()],
            allfields,
        )
        write_csv(
            self.root / 'data/reports/consolidation/quarantine_records.csv',
            self.issues,
            ['dataset', 'source_artifact_sha256', 'source_row', 'reason', 'action'],
        )
        dump(
            self.out / 'manifest.json',
            {
                'contract_version': 'northstar-table-files/v1',
                'preparation_version': VERSION,
                'created_at': self.now,
                'schema_catalog': 'docs/architecture/postgre/SCHEMA_CATALOG.json',
                'schema_catalog_sha256': sha(
                    self.root / 'docs/architecture/postgre/SCHEMA_CATALOG.json'
                ),
                'database_import_executed': False,
                'publication_approved': False,
                'file_validation_status': 'PENDING',
                'csv': {
                    'encoding': 'UTF-8',
                    'compression': 'gzip',
                    'header': True,
                    'null': NULL,
                    'geometry': 'PostGIS EWKB hex; native SRID embedded; analysis geometry NULL',
                },
                'id_policy': 'Deterministic export-local positive bigints. Isolated staging/natural-key reconciliation and FK remap required for a nonempty database. No direct COPY into active tables.',
                'files': files,
                'tables_without_external_files': absent,
                'raw_source_index': 'data/raw/README.md',
                'dataset_dispositions': 'docs/data/DATASET_DISPOSITIONS.csv',
                'schema_mismatches': [
                    {
                        'code': 'FREQUENCY_DAILY_SNAPSHOT',
                        'required_change_recommendation': 'Review minimal extension of existing MarketSeries.frequency choices to daily and snapshot; no schema/ERD changed. Native Treasury daily and listing/city snapshots remain preserved research artifacts.',
                    },
                    {
                        'code': 'NUMERIC_EXACT_SCALE',
                        'required_change_recommendation': 'Review minimal widening of existing MarketObservation.value for >18 fractional digits if exact vendor monthly ratios are to be queried. No rounding and no new fact table.',
                    },
                    {
                        'code': 'NATIVE_FACT_GRAIN',
                        'required_change_recommendation': 'PUMS respondents, appraisal sample rows, loans and native high-dimensional facts lack an existing lossless fact table. Preserve as DataArtifact research inputs; retain documented scalar derivatives only. Do not create a parallel native schema.',
                    },
                    {
                        'code': 'PROPOSED_TABLES_NOT_MIGRATED',
                        'required_change_recommendation': 'Implement documented proposed spatial/relation tables, payload_kind and PostGIS prerequisites in a separately authorized database phase; file readiness is not live integration.',
                    },
                ],
            },
        )


def build(root):
    e = Export(root)
    for path in sorted(set(e.index['sha256_to_raw'].values())):
        e.artifact(path, 'raw_source')
    e.numerical19()
    print('Legacy/D2 numerical projection complete', flush=True)
    e.expansion()
    e.manual()
    print('Expansion classification and supported projection complete', flush=True)
    e.spatial()
    e.relationships()
    e.finish()
    finalize(root)


def finalize(root):
    """Translate small projection enums and add reviewed reference projections.

    Only new generated exports change. Native data and historical releases never
    change. This explicit action permits resuming after long spatial projection.
    """
    out = root / 'data/sql_ready/v1'
    mp = out / 'manifest.json'
    manifest = json.loads(mp.read_text())
    if manifest.get('reference_finalization_version') == 1:
        return
    catalog = json.loads((root / manifest['schema_catalog']).read_text())
    tables = {x['name']: x for x in catalog['tables']}
    by = {x['table'].split('.')[1]: x for x in manifest['files']}

    def records(name):
        return list(read_csv(root / by[name]['file']))

    def write(name, rows):
        p = out / 'public' / f'{name}.csv.gz'
        p.parent.mkdir(parents=True, exist_ok=True)
        with (
            p.open('wb') as raw,
            gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as gz,
            io.TextIOWrapper(gz, encoding='utf-8', newline='') as stream,
        ):
            w = csv.DictWriter(
                stream,
                fieldnames=[c['name'] for c in tables[name]['columns']],
                lineterminator='\n',
            )
            w.writeheader()
            w.writerows(rows)
        entry = by.setdefault(
            name,
            {
                'table': 'public.' + name,
                'file': p.relative_to(root).as_posix(),
                'columns': [c['name'] for c in tables[name]['columns']],
                'schema_status': tables[name]['status'],
                'conflict_handling': 'Stage; reconcile natural keys and remap export-local IDs; SHA-identical input NOOP; no finalized-release overwrite',
            },
        )
        entry.update(sha256=sha(p), bytes=p.stat().st_size, records=len(rows))

    layers = records('market_data_spatial_layer')
    for x in layers:
        x['layer_kind'] = {
            'basic': 'parcel_basic',
            'lir': 'parcel_lir',
            'tax': 'tax_area',
        }.get(x['layer_kind'], x['layer_kind'])
    write('market_data_spatial_layer', layers)
    # Instrument projections apply to return measurements, not volatility/count stats.
    metrics = {x['id']: x['code'] for x in records('market_data_marketmetric')}
    series = {x['id']: x for x in records('market_data_marketseries')}
    links = []
    for x in records('market_data_instrument_series'):
        if metrics[series[x['series_id']]['metric_id']] not in (
            'french_market_total_return_proxy',
            'research_monthly_return',
            'research_annual_return',
        ):
            continue
        x['return_basis'] = 'total_return'
        links.append(x)
    write('market_data_instrument_series', links)
    now = manifest['created_at']
    index = json.loads((root / 'data/relocation_index.json').read_text())['paths']
    sources = records('market_data_datasource')
    datasets = records('market_data_marketdataset')
    releases = records('market_data_datasetrelease')
    artifacts = records('market_data_dataartifact')
    relarts = records('market_data_releaseartifact')
    geos = records('market_data_geography')

    def enc(x):
        return json.dumps(x, separators=(',', ':'), ensure_ascii=True)

    # Source-documented financial market contexts; never infer underlying holdings
    # from currency. "nation" is the registry's nation/global-context hierarchy
    # alias, explicitly not a municipality/parcel or invented holdings location.
    contexts = {
        'FRENCH_US': (
            'french_source_universe',
            'US_broad_market_research',
            'US broad-market research universe',
            'source_universe',
        ),
        'FRENCH_EX_US': (
            'french_source_universe',
            'developed_ex_US_research',
            'Developed markets excluding US; source global context',
            'source_global_context',
        ),
    }
    created = {}
    ds_by_id = {x['id']: x['code'] for x in datasets}
    for x in series.values():
        ds = ds_by_id[x['dataset_id']]
        if not ds.startswith(
            ('pilot_french_', 'historical_matched_', 'alpha_monthly_adjusted_return')
        ):
            continue
        symbol = x['segment_code']
        if symbol in contexts:
            namespace, code, name, kind = contexts[symbol]
        else:
            namespace, code, name, kind = (
                'alpha_vendor_symbol_context',
                'vendor_us_symbol',
                'Source-documented US-symbol quote context; underlying holdings geography UNKNOWN',
                'vendor_identifier_context_not_holdings',
            )
        version = 'source_documented_financial_context'
        key = str((namespace, code, version))
        gid = identity('market_data_geography', key)
        if gid not in created:
            created[gid] = dict(
                id=gid,
                namespace=namespace,
                external_code=code,
                name=name,
                level='nation',
                state_code=NULL,
                boundary_version=version,
                metadata=enc(
                    {
                        'source_context_kind': kind,
                        'nation_level_alias': 'canonical registry nation/global financial context; not a country polygon or holdings assertion',
                        'property_eligible': False,
                        'customer_coverage': False,
                    }
                ),
            )
        x['geography_id'] = str(gid)
    geos = [x for x in geos if x['namespace'] != 'currency_reporting_reference'] + list(
        created.values()
    )
    write('market_data_marketseries', list(series.values()))

    def new_reference(code, path):
        source = next(x for x in sources if x['code'] == 'utah-gis')
        did = identity('market_data_marketdataset', code)
        rid = identity('market_data_datasetrelease', code)
        real = root / index.get(path, path)
        h = sha(real)
        aid = next((x['id'] for x in artifacts if x['sha256'] == h), None)
        if aid is None:
            aid = identity('market_data_dataartifact', h)
            artifacts.append(
                dict(
                    id=aid,
                    sha256=h,
                    storage_path=real.relative_to(root).as_posix(),
                    kind='geography_reference',
                    content_type='text/csv',
                    size_bytes=str(real.stat().st_size),
                    original_filename=real.name,
                    source_url=NULL,
                    first_seen_at=now,
                    retrieved_at=NULL,
                    metadata=enc(
                        {
                            'source_reference': 'previously verified display reference; not property eligibility'
                        }
                    ),
                )
            )
        datasets.append(
            dict(
                id=did,
                source_id=source['id'],
                code=code,
                name=code,
                description='Reused verified source display reference; not property eligibility',
                source_url=NULL,
                methodology_url=NULL,
                configuration=enc({'publication_approved': False}),
                active='true',
                last_checked_at=NULL,
                payload_kind='reference',
            )
        )
        releases.append(
            dict(
                id=rid,
                dataset_id=did,
                release_fingerprint=hashlib.sha256(
                    (code + h + VERSION).encode()
                ).hexdigest(),
                contract_version='northstar-table-files/v1',
                preparation_version=VERSION,
                source_version_label=h,
                source_published_at=NULL,
                first_seen_at=now,
                validation_state='pending',
                validation_summary=enc({'publication_approved': False}),
                validated_at=NULL,
                created_at=now,
            )
        )
        relarts.append(
            dict(
                id=identity('market_data_releaseartifact', (rid, aid)),
                release_id=rid,
                artifact_id=aid,
                role='geographic_reference',
                position='0',
            )
        )
        return rid, h

    policies = []
    rules = []
    for path, code, municipal in [
        (
            'data/prepared/approved_municipalities.csv',
            'northstar_municipal_display_reference',
            True,
        ),
        (
            'data/prepared/approved_zip_candidates.csv',
            'northstar_postal_zip_display_reference',
            False,
        ),
    ]:
        rid, h = new_reference(code, path)
        pid = identity('market_data_coverage_policy', code)
        policies.append(
            dict(
                id=pid,
                code=code,
                version=h,
                release_id=rid,
                effective_from=NULL,
                effective_to=NULL,
                description='Existing display allowlist only; source flags retained; parcel/address eligibility remains unassessed',
            )
        )
        for i, x in enumerate(read_csv(root / path), 1):
            native = x['municipal_fips'] if municipal else x['zip']
            namespace = (
                'ugrc_municipality_fips' if municipal else 'ugrc_approximate_postal_zip'
            )
            version = 'source_snapshot_' + h[:24]
            gkey = str((namespace, native, version))
            gid = identity('market_data_geography', gkey)
            geos.append(
                dict(
                    id=gid,
                    namespace=namespace,
                    external_code=native,
                    name=x['city_name'] if municipal else native,
                    level='city' if municipal else 'zip',
                    state_code='UT',
                    boundary_version=version,
                    metadata=enc(
                        {
                            'source_reference_sha256': h,
                            'property_eligible': False,
                            'native_namespace_distinct_from_census_place_or_zcta': True,
                        }
                    ),
                )
            )
            review = (
                x['requires_boundary_review']
                if municipal
                else x.get('boundary_review_required', 'True')
            )
            allowed = (
                x['customer_allowed']
                if municipal
                else x.get('customer_allowed_without_manual_review', 'False')
            )
            rules.append(
                dict(
                    id=identity('market_data_coverage_rule', (pid, gid)),
                    policy_id=pid,
                    geography_id=gid,
                    display_allowed=str(allowed).lower(),
                    requires_boundary_review=str(review).lower(),
                    property_eligibility_state=(
                        'review_required'
                        if str(review).lower() == 'true'
                        else 'not_assessed'
                    ),
                    source_flags=enc(x),
                )
            )
    write('market_data_marketdataset', datasets)
    write('market_data_datasetrelease', releases)
    write('market_data_dataartifact', artifacts)
    write('market_data_releaseartifact', relarts)
    write('market_data_geography', geos)
    write('market_data_coverage_policy', policies)
    write('market_data_coverage_rule', rules)
    ordered = [
        n for level in catalog['fk_topological_levels'] for n in level if n in by
    ]
    manifest['files'] = [
        dict(by[n], import_sequence=i) for i, n in enumerate(ordered, 1)
    ]
    manifest['tables_without_external_files'] = [
        x
        for x in manifest['tables_without_external_files']
        if x['table'].split('.')[1] not in by
    ]
    manifest['reference_finalization_version'] = 1
    manifest['file_validation_status'] = 'PENDING'
    dump(mp, manifest)
