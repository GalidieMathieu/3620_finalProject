"""Approved product identities and measurement rules, independent of bundle claims."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    source: str
    scope: str
    frequency: str
    namespace: str
    level: str
    metrics: dict
    segment: str
    adjustment: str
    methodology: str
    positive: bool = False
    blocked: bool = False


SOURCES = {
    'zillow': (
        'Zillow Research',
        'https://www.zillow.com/research/data/',
        {'files.zillowstatic.com', 'www.zillow.com'},
    ),
    'fred': (
        'Federal Reserve Economic Data',
        'https://fred.stlouisfed.org/',
        {'fred.stlouisfed.org'},
    ),
    'fhfa': (
        'Federal Housing Finance Agency',
        'https://www.fhfa.gov/',
        {'www.fhfa.gov'},
    ),
    'census_acs': (
        'US Census Bureau ACS',
        'https://www.census.gov/',
        {'api.census.gov', 'www.census.gov'},
    ),
    'utah_property_tax': (
        'Utah State Tax Commission',
        'https://tax.utah.gov/',
        {'tax.utah.gov', 'files.tax.utah.gov'},
    ),
}
LOCAL = 'northstar_local_v2'
RESEARCH = 'northstar_research_metros_v1'
NATIONAL = 'national_benchmarks_v1'
PRODUCT_PREFIX = 'product_'
ACS_METRICS = {
    'acs_median_household_income_2024_usd': 'usd_2024',
    'acs_median_owner_occupied_home_value_2024_usd': 'usd_2024',
    'acs_median_gross_monthly_rent_2024_usd': 'usd_2024_per_month',
    'acs_housing_units_total': 'units',
    'acs_housing_units_occupied': 'units',
    'acs_housing_units_vacant': 'units',
}
POLICIES = {}
for family in ('zhvi', 'zori'):
    for level in ('metro', 'city', 'zip'):
        subtype = (
            'uc_sfrcondo_tier_0_33_0_67_sm_sa_month'
            if family == 'zhvi'
            else 'uc_sfrcondomfr_sm_month'
        )
        POLICIES[f'zillow_{family}_{level}_{subtype}'] = Policy(
            'zillow',
            RESEARCH if level == 'metro' else LOCAL,
            'monthly',
            f'zillow_{level}',
            level,
            (
                {'zhvi_typical_home_value_usd': 'usd_home_value'}
                if family == 'zhvi'
                else {'zori_typical_observed_rent_usd_month': 'usd_monthly_rent'}
            ),
            (
                'SFR_and_condo_mid_tier'
                if family == 'zhvi'
                else 'SFR_condo_multifamily_all'
            ),
            'smoothed_seasonally_adjusted' if family == 'zhvi' else 'smoothed',
            (
                'zillow_zhvi_uc_sfrcondo_tier_0_33_0_67_sm_sa'
                if family == 'zhvi'
                else 'zillow_zori_uc_sfrcondomfr_sm'
            ),
            True,
        )
POLICIES.update(
    {
        'fred_mortgage30us': Policy(
            'fred',
            NATIONAL,
            'weekly',
            'nation',
            'nation',
            {'pmms_30y_fixed_rate_percent': 'percent_not_fraction'},
            'not_applicable',
            'not_adjusted',
            'fred_MORTGAGE30US_published_series',
        ),
        'fred_cpiaucsl': Policy(
            'fred',
            NATIONAL,
            'monthly',
            'nation',
            'nation',
            {'cpi_u_sa_1982_84_100': 'index_1982_84_equals_100'},
            'not_applicable',
            'seasonally_adjusted',
            'fred_CPIAUCSL_published_series',
            True,
        ),
        'fhfa_all_transactions_metro_nsa_1995q1_100': Policy(
            'fhfa',
            RESEARCH,
            'quarterly',
            'fhfa_cbsa',
            'metro',
            {'fhfa_all_transactions_hpi_1995q1_100': 'index_1995Q1_equals_100'},
            'single_family_all_transactions',
            'not_seasonally_adjusted',
            'fhfa_all_transactions_nsa_1995q1',
            True,
        ),
        'acs_2024_5year_four_full_counties': Policy(
            'census_acs',
            LOCAL,
            'multi_year',
            'census_county',
            'county',
            ACS_METRICS,
            'ACS_mixed_survey_estimate',
            'not_applicable',
            'acs_2024_5year_profile',
        ),
        'acs_2024_5year_northstar_places': Policy(
            'census_acs',
            LOCAL,
            'multi_year',
            'census_place',
            'city',
            ACS_METRICS,
            'ACS_mixed_survey_estimate',
            'not_applicable',
            'acs_2024_5year_profile',
        ),
        'fhfa_all_transactions_state_nsa_1980q1_100': Policy(
            'fhfa',
            LOCAL,
            'quarterly',
            'fhfa_state',
            'state',
            {},
            '',
            '',
            '',
            blocked=True,
        ),
        'tax_area_2025': Policy(
            'utah_property_tax',
            LOCAL,
            'annual',
            'utah_tax_area',
            'tax_area',
            {},
            '',
            '',
            '',
            blocked=True,
        ),
    }
)
