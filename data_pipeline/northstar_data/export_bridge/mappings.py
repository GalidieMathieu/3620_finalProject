"""Mappings derived from the bundled dictionary, QA, catalog and source definitions."""

import calendar
from datetime import date

from .common import ExportError

LOCAL = 'northstar_local_v2'
RESEARCH = 'northstar_research_metros_v1'
NATIONAL = 'national_benchmarks_v1'
UNKNOWN_BOUNDARY = 'unknown_source_boundary_version'

DATASETS = {
    **{
        f'{family}_{level}': {
            'source_code': 'zillow',
            'dataset_code': f'zillow_{family}_{level}_'
            + (
                'uc_sfrcondo_tier_0_33_0_67_sm_sa_month'
                if family == 'zhvi'
                else 'uc_sfrcondomfr_sm_month'
            ),
            'scope_id': RESEARCH if level == 'metro' else LOCAL,
            'methodology_code': 'zillow_'
            + (
                'zhvi_uc_sfrcondo_tier_0_33_0_67_sm_sa'
                if family == 'zhvi'
                else 'zori_uc_sfrcondomfr_sm'
            ),
        }
        for family in ('zhvi', 'zori')
        for level in ('metro', 'city', 'zip')
    },
    'fred_mortgage30us': {
        'source_code': 'fred',
        'dataset_code': 'fred_mortgage30us',
        'scope_id': NATIONAL,
        'methodology_code': 'fred_MORTGAGE30US_published_series',
    },
    'fred_cpiaucsl': {
        'source_code': 'fred',
        'dataset_code': 'fred_cpiaucsl',
        'scope_id': NATIONAL,
        'methodology_code': 'fred_CPIAUCSL_published_series',
    },
    'fhfa_metro': {
        'source_code': 'fhfa',
        'dataset_code': 'fhfa_all_transactions_metro_nsa_1995q1_100',
        'scope_id': RESEARCH,
        'methodology_code': 'fhfa_all_transactions_nsa_1995q1',
    },
    'fhfa_state': {
        'source_code': 'fhfa',
        'dataset_code': 'fhfa_all_transactions_state_nsa_1980q1_100',
        'scope_id': LOCAL,
        'methodology_code': 'fhfa_all_transactions_nsa_1980q1',
        'blocker': 'NO_APPROVED_STATE_BENCHMARK_SCOPE: Utah-wide data are neither the local corridor nor a national or metro benchmark.',
    },
    'acs_2024_counties': {
        'source_code': 'census_acs',
        'dataset_code': 'acs_2024_5year_four_full_counties',
        'scope_id': LOCAL,
        'methodology_code': 'acs_2024_5year_profile',
    },
    'acs_2024_places': {
        'source_code': 'census_acs',
        'dataset_code': 'acs_2024_5year_northstar_places',
        'scope_id': LOCAL,
        'methodology_code': 'acs_2024_5year_profile',
    },
}

METRICS = {
    'ZHVI_typical_home_value': ('zhvi_typical_home_value_usd', 'usd_home_value'),
    'ZORI_typical_observed_rent': (
        'zori_typical_observed_rent_usd_month',
        'usd_monthly_rent',
    ),
    '30yr_fixed_rate_mortgage_US': (
        'pmms_30y_fixed_rate_percent',
        'percent_not_fraction',
    ),
    'consumer_price_index_all_urban_US': (
        'cpi_u_sa_1982_84_100',
        'index_1982_84_equals_100',
    ),
    'median_household_income': ('acs_median_household_income_2024_usd', 'usd_2024'),
    'median_owner_occupied_home_value': (
        'acs_median_owner_occupied_home_value_2024_usd',
        'usd_2024',
    ),
    'median_gross_rent': (
        'acs_median_gross_monthly_rent_2024_usd',
        'usd_2024_per_month',
    ),
    'housing_units_total': ('acs_housing_units_total', 'units'),
    'housing_units_occupied': ('acs_housing_units_occupied', 'units'),
    'housing_units_vacant': ('acs_housing_units_vacant', 'units'),
}


def metric_for(source, row):
    if source.startswith('fhfa_'):
        base = '1980q1' if source == 'fhfa_state' else '1995q1'
        result = (
            f'fhfa_all_transactions_hpi_{base}_100',
            f'index_{base.upper().replace("Q", "Q")}_equals_100',
        )
    else:
        if row['metric'] not in METRICS:
            raise ExportError('Unmapped research metric')
        result = METRICS[row['metric']]
    if row['unit'] != result[1]:
        raise ExportError(f'Unexpected unit in {source}: {row["unit"]}')
    return result[0]


def periods(row):
    reference = date.fromisoformat(row['date'])
    if reference.isoformat() != row['date']:
        raise ExportError('Noncanonical observation date')
    frequency = row['time_frequency']
    if frequency == 'five_year_survey':
        if (
            row.get('survey_vintage') != '2020_2024'
            or row.get('survey_reference_year') != '2024'
        ):
            raise ExportError('Unverified ACS survey vintage')
        return 'multi_year', '2020-01-01', '2024-12-31'
    if frequency == 'weekly':
        return frequency, '', ''
    if frequency == 'monthly':
        end = date(
            reference.year,
            reference.month,
            calendar.monthrange(reference.year, reference.month)[1],
        )
        if row['source_id'].startswith(('zhvi_', 'zori_')) and reference != end:
            raise ExportError('Zillow observation is not month-end')
        return (
            frequency,
            date(reference.year, reference.month, 1).isoformat(),
            end.isoformat(),
        )
    if frequency == 'quarterly':
        month = ((reference.month - 1) // 3 + 1) * 3
        if reference != date(
            reference.year, month, calendar.monthrange(reference.year, month)[1]
        ):
            raise ExportError('FHFA reference is not quarter-end')
        return (
            frequency,
            date(reference.year, month - 2, 1).isoformat(),
            reference.isoformat(),
        )
    raise ExportError('Unsupported source frequency')
