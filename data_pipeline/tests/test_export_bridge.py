from calendar import monthrange
from copy import deepcopy
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker, ValidationError
import pytest

from northstar_data.export_bridge.availability import rental_availability
from northstar_data.export_bridge.build import export_dataset, observation
from northstar_data.export_bridge.common import (
    ExportError,
    contained_path,
    exceeds_database_scale,
    number_kind,
    sha256,
    write_json,
    write_rows,
)
from northstar_data.export_bridge.geography import GeographyReferences
from northstar_data.export_bridge.mappings import DATASETS, metric_for, periods
from northstar_data.export_bridge.validation import scan_credentials, verify_checksum
from northstar_data.export_bridge.validation import verify_research_inventory

REPO = Path(__file__).resolve().parents[2]
COLUMNS = (
    (REPO / 'contracts/v1/observations.columns.txt').read_text().strip().split(',')
)


@pytest.fixture
def geography(tmp_path):
    cities = [
        {
            'city_name': name,
            'municipal_fips': code,
            'requires_boundary_review': 'True',
            'customer_allowed': 'False',
        }
        for name, code in [
            ('Salt Lake City', '67000'),
            ('Lehi', '44320'),
            ('Draper', '20120'),
        ]
    ]
    write_rows(
        tmp_path / 'data/prepared/approved_municipalities.csv', list(cities[0]), cities
    )
    zip_row = {
        'zip': '84043',
        'approved_overlap_fraction_degrees_area': '0.7',
        'boundary_review_required': 'True',
    }
    write_rows(
        tmp_path / 'data/prepared/approved_zip_candidates.csv', list(zip_row), [zip_row]
    )
    reviews = [
        {
            'fips': row['municipal_fips'],
            'selected': 'True',
            'overlap_fraction_degrees_area': '0.9999999999',
        }
        for row in cities
    ]
    write_rows(
        tmp_path / 'data/reports/municipal_boundary_review.csv',
        list(reviews[0]),
        reviews,
    )
    write_json(
        tmp_path / 'data/reports/verified_geographic_scope_quality.json',
        {'original_gis_sha256_provenance_verified': True},
    )
    for kind in ('counties', 'municipal', 'zips'):
        write_json(
            tmp_path / f'data/raw/source_documentation/gis_{kind}_metadata.json',
            {'editingInfo': {'dataLastEditDate': 1}},
        )
        write_json(
            tmp_path / f'data/raw/gis_{kind}.geojson',
            {'type': 'FeatureCollection', 'features': []},
        )
    return GeographyReferences(tmp_path)


def test_reference_allowlists_expose_separate_display_and_address_flags(geography):
    report = geography.report()
    for city in report['municipal_display_allowlist']:
        assert city['market_data_display_eligible'] is True
        assert city['property_address_eligible'] is False
        assert city['original_research_reference']['customer_allowed'] == 'False'
    candidate = report['approximate_zip_candidates'][0]
    assert (
        candidate['market_data_display_eligible']
        and candidate['display_requires_scope_label']
    )
    assert not candidate['property_address_eligible']


def research_row(**changes):
    return {
        'source_id': 'zhvi_city',
        'source': 'zillow_research',
        'metric': 'ZHVI_typical_home_value',
        'geo_id': '6909',
        'geo_name': 'Salt Lake City',
        'geography_level': 'city',
        'geographic_precision': 'municipality_name_with_GIS_boundary_check',
        'customer_coverage': 'False',
        'boundary_review_required': 'True',
        'research_only': 'False',
        'date': '2026-09-30',
        'value': '165990.15101949708',
        'unit': 'usd_home_value',
        'time_frequency': 'monthly',
        'housing_category': 'SFR_and_condo_mid_tier',
        'seasonal_adjustment': 'smoothed_seasonally_adjusted',
        **changes,
    }


def test_exact_columns_and_precision_without_float_rounding(geography):
    row = research_row()
    before = deepcopy(row)
    record = observation('zhvi_city', row, 2, geography)
    assert list(record) == COLUMNS
    assert record['value'] == row['value']
    assert Decimal(record['value']) == Decimal('165990.15101949708')
    assert exceeds_database_scale(Decimal(record['value']))
    assert row == before
    assert (
        json.loads(record['observation_metadata_json'])['research_value_text']
        == row['value']
    )


@pytest.mark.parametrize(
    'value,kind',
    [
        ('', 'missing'),
        ('.', 'missing'),
        ('NaN', 'invalid'),
        ('Infinity', 'invalid'),
        ('-Infinity', 'invalid'),
        ('text', 'invalid'),
        ('0', 'finite'),
    ],
)
def test_number_classification_never_fills_missing_with_zero(value, kind):
    assert number_kind(value)[0] == kind


def test_reconciliation_keeps_missing_invalid_and_exported_rows_separate(geography):
    rows = [
        research_row(),
        research_row(date='2026-08-31', value=''),
        research_row(date='2026-07-31', value='Infinity'),
    ]
    output, excluded, counts, precision = export_dataset('zhvi_city', rows, geography)
    assert len(output) == 1 and len(excluded) == 2
    assert counts['research_records'] == 3
    assert counts['finite_nonmissing_records'] == 1
    assert counts['missing_observations'] == counts['invalid_observations'] == 1
    assert counts['exported_records'] + counts['excluded_records'] == 3
    assert precision == 1
    assert json.loads(excluded[0]['research_metadata_json'])['value'] == ''


def test_explicit_zero_remains_valid(geography):
    output, _, counts, _ = export_dataset(
        'zhvi_city', [research_row(value='0')], geography
    )
    assert output[0]['value'] == '0' and counts['exported_records'] == 1


@pytest.mark.parametrize(
    'name,code', [('Salt Lake City', '6909'), ('Lehi', '100'), ('Draper', '200')]
)
def test_city_display_approval_is_independent_of_seams_and_addresses(
    geography, name, code
):
    geo = geography.identify('zhvi_city', research_row(geo_name=name, geo_id=code))
    assert geo['market_data_display_eligible'] is True
    assert geo['property_address_eligible'] is False
    assert geo['boundary_review_required'] is True
    assert geo['original_customer_coverage'] is False
    assert geo['source_boundary_version_known'] is False


def test_zip_overlap_does_not_certify_addresses_or_convert_to_zcta(geography):
    geo = geography.identify(
        'zhvi_zip',
        research_row(
            source_id='zhvi_zip',
            geography_level='zip',
            geo_id='94410',
            geo_name='84043',
        ),
    )
    assert geo['namespace'] == 'zillow_zip'
    assert geo['code'] == '94410' and geo['postal_zip'] == '84043'
    assert geo['market_data_display_eligible'] and geo['display_requires_scope_label']
    assert not geo['property_address_eligible'] and geo['zip_is_not_zcta']


def test_logan_is_only_a_research_proxy(geography):
    geo = geography.identify(
        'zhvi_metro',
        research_row(
            source_id='zhvi_metro',
            geography_level='metro',
            geo_name='Logan, UT',
            research_only='True',
        ),
    )
    assert geo['research_only'] and not geo['market_data_display_eligible']


def test_county_scope_excludes_full_utah_aggregate_without_losing_original(geography):
    row = research_row(
        source_id='acs_2024_counties',
        metric='housing_units_total',
        unit='units',
        geo_id='0500000US49049',
        geo_name='Utah County, Utah',
        geography_level='county',
        time_frequency='five_year_survey',
        survey_vintage='2020_2024',
        survey_reference_year='2024',
        date='2024-12-31',
    )
    output, excluded, counts, _ = export_dataset('acs_2024_counties', [row], geography)
    assert output == [] and counts['excluded_finite_records'] == 1
    assert excluded[0]['reason'] == 'full_utah_county_not_partial_northstar_scope'
    assert json.loads(excluded[0]['research_metadata_json']) == row


def test_acs_period_moe_and_source_place_identity_are_preserved(geography):
    row = research_row(
        source_id='acs_2024_places',
        metric='median_household_income',
        unit='usd_2024',
        geo_id='1600000US4967000',
        geo_name='Salt Lake City city, Utah',
        geography_level='place',
        date='2024-12-31',
        time_frequency='five_year_survey',
        survey_vintage='2020_2024',
        survey_reference_year='2024',
        value='110000.0',
        value_raw='110000',
        margin_of_error_90pct='',
        margin_of_error_90pct_raw='-555555555',
    )
    record = observation('acs_2024_places', row, 2, geography)
    metadata = json.loads(record['observation_metadata_json'])
    assert (record['period_start'], record['period_end'], record['frequency']) == (
        '2020-01-01',
        '2024-12-31',
        'multi_year',
    )
    assert record['geography_namespace'] == 'census_place'
    assert record['geography_code'] == row['geo_id']
    assert metadata['acs']['margin_of_error_90pct'] is None
    assert metadata['acs']['margin_of_error_raw'] == '-555555555'
    assert metadata['acs']['reference_date_is_vintage_label_not_point_measurement']
    assert metadata['geography']['market_data_display_eligible']


def test_mortgage_weekly_date_and_percent_unit_are_not_reinterpreted(geography):
    row = research_row(
        source_id='fred_mortgage30us',
        metric='30yr_fixed_rate_mortgage_US',
        unit='percent_not_fraction',
        date='1971-04-02',
        time_frequency='weekly',
        geo_id='US',
        geo_name='United States',
        geography_level='national',
        value='7.33',
    )
    record = observation('fred_mortgage30us', row, 2, geography)
    assert record['reference_date'] == '1971-04-02' and record['value'] == '7.33'
    assert (
        record['unit'] == 'percent_not_fraction'
        and record['period_start'] == record['period_end'] == ''
    )


def test_cpi_is_an_index_and_fhfa_bases_have_distinct_metric_identity():
    row = research_row(
        metric='consumer_price_index_all_urban_US', unit='index_1982_84_equals_100'
    )
    assert metric_for('fred_cpiaucsl', row) == 'cpi_u_sa_1982_84_100'
    state = metric_for('fhfa_state', {'unit': 'index_1980Q1_equals_100'})
    metro = metric_for('fhfa_metro', {'unit': 'index_1995Q1_equals_100'})
    assert state != metro
    assert 'blocker' in DATASETS['fhfa_state']


def test_unreliable_unit_vintage_or_date_blocks_instead_of_inventing():
    with pytest.raises(ExportError):
        metric_for('zhvi_city', research_row(unit='index_points'))
    with pytest.raises(ExportError):
        periods(research_row(date='2026-09-01'))
    with pytest.raises(ExportError):
        periods(
            research_row(time_frequency='five_year_survey', survey_vintage='unknown')
        )


def monthly_rows(months, missing=()):
    records = []
    for number in months:
        year, month = divmod(number, 12)
        month += 1
        records.append(
            research_row(
                source_id='zori_city',
                geo_id='1',
                date=date(year, month, monthrange(year, month)[1]).isoformat(),
                value='' if number in missing else '1000',
            )
        )
    return records


def test_twelve_monthly_values_are_not_a_complete_one_year_window():
    start = 2025 * 12
    report = rental_availability(monthly_rows(range(start, start + 12)))[0]
    assert report['total_valid_months'] == 12
    assert not report['year_over_year_pair_available']
    assert not report['complete_one_year_window_13_months']


def test_thirteen_actual_consecutive_months_support_the_year_pair():
    start = 2025 * 12
    report = rental_availability(monthly_rows(range(start, start + 13)))[0]
    assert report['year_over_year_pair_available']
    assert report['complete_one_year_window_13_months']


def test_endpoints_can_support_yoy_while_an_internal_gap_prevents_complete_window():
    start = 2025 * 12
    months = [start - 1, *range(start, start + 13)]
    months.remove(start + 5)
    report = rental_availability(monthly_rows(months))[0]
    assert report['total_valid_months'] == 13
    assert report['year_over_year_pair_available']
    assert not report['complete_one_year_window_13_months']
    assert report['absent_calendar_months'] == 1


def test_latest_missing_rent_disables_yoy_even_with_older_history():
    start = 2020 * 12
    report = rental_availability(
        monthly_rows(range(start, start + 61), missing={start + 60})
    )[0]
    assert not report['latest_rent_observation_available']
    assert not report['year_over_year_pair_available']
    assert not report['longer_historical_comparisons_supported']


def test_real_longer_history_pairs_are_available_without_computing_growth():
    start = 2020 * 12
    report = rental_availability(monthly_rows(range(start, start + 61)))[0]
    assert report['two_year_pair_available'] and report['five_year_pair_available']
    assert report['complete_five_year_window_61_months']


def test_manifest_schema_enforces_publishability_and_extra_fields():
    schema = json.loads((REPO / 'contracts/v1/manifest.schema.json').read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    manifest = {
        'contract_version': 'northstar-prepared-data/v1',
        'generated_at': '2026-11-10T00:00:00Z',
        'datasets': [
            {
                'source_code': 'test',
                'dataset_code': 'tax_area_2025',
                'scope_id': 'northstar_local_v2',
                'status': 'blocked',
                'snapshot_type': 'partial',
            }
        ],
    }
    validator.validate(manifest)
    manifest['datasets'][0]['status'] = 'validated'
    with pytest.raises(ValidationError):
        validator.validate(manifest)
    manifest['datasets'][0]['status'] = 'blocked'
    manifest['datasets'][0]['invented_contract_field'] = True
    with pytest.raises(ValidationError):
        validator.validate(manifest)


@pytest.mark.parametrize(
    'path',
    [
        '../outside',
        '/absolute',
        'folder/../file',
        'folder//file',
        'C:/file',
        'dir' + chr(92) + 'file',
    ],
)
def test_bundle_paths_are_contained(tmp_path, path):
    with pytest.raises(ExportError):
        contained_path(tmp_path, path)


def test_checksum_tampering_and_credentials_are_rejected(tmp_path):
    path = tmp_path / 'file.txt'
    path.write_text('original')
    digest = sha256(path)
    path.write_text('tampered')
    with pytest.raises(ExportError):
        verify_checksum(tmp_path, path.name, digest)
    path.write_text('CENSUS_API_KEY=' + 'a' * 40)
    with pytest.raises(ExportError):
        scan_credentials([path], tmp_path)


def test_retained_research_and_original_archive_must_match(tmp_path):
    original_root = tmp_path / 'original'
    bundle = tmp_path / 'bundle'
    original_root.mkdir()
    bundle.mkdir()
    (original_root / 'source.csv').write_text('actual original bytes')
    (bundle / 'retained.csv').write_text('actual original bytes')
    digest = sha256(original_root / 'source.csv')
    inventory = {
        'inputs': {'source.csv': digest},
        'retained_files': {
            'source.csv': {'relative_path': 'retained.csv', 'sha256': digest}
        },
    }
    verify_research_inventory(bundle, original_root, inventory)
    (bundle / 'retained.csv').write_text('changed research value')
    with pytest.raises(ExportError):
        verify_research_inventory(bundle, original_root, inventory)
