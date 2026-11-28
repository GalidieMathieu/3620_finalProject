"""Normalize official source formats without filling gaps or changing measurement meaning."""

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
from .config import RESEARCH_METROS, ACS_VARIABLES, FULL_COUNTIES, PARTIAL_COUNTY

DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


class SchemaError(ValueError):
    pass


def _require(df, cols):
    missing = set(cols) - set(df.columns)
    if missing:
        raise SchemaError(f'Missing required fields: {sorted(missing)}')


def zillow(path, geography=None):
    path = Path(path)
    src = path.stem
    if not src.startswith(('zhvi_', 'zori_')):
        raise SchemaError(f'Unknown Zillow source: {src}')
    dataset, level = src.split('_', 1)
    dtype = {
        'RegionID': 'string',
        'RegionName': 'string',
        'State': 'string',
        'StateName': 'string',
        'CountyName': 'string',
    }
    df = pd.read_csv(path, dtype=dtype, low_memory=False)
    _require(df, ['RegionID', 'RegionName'])
    dates = [c for c in df if DATE_RE.fullmatch(str(c))]
    if not dates:
        raise SchemaError('Zillow CSV has no YYYY-MM-DD date columns')
    parsed_dates = pd.to_datetime(dates, errors='coerce')
    if (
        parsed_dates.isna().any()
        or (parsed_dates != parsed_dates + pd.offsets.MonthEnd(0)).any()
    ):
        raise SchemaError('Zillow date columns must all be valid month-end dates')
    if len(set(parsed_dates.to_period('M'))) != len(dates):
        raise SchemaError('Duplicate Zillow monthly observation columns')
    if df['RegionID'].isna().any() or df['RegionName'].isna().any():
        raise SchemaError('Zillow geographic IDs and names must be present')
    # Row filtration happens before melt; thus nationwide series are not expanded.
    if level == 'metro':
        chosen = df['RegionName'].isin(RESEARCH_METROS)
    elif level == 'city':
        if geography is None or not geography.get('city_names'):
            raise SchemaError(
                'Official verified municipal coverage required for City-level Zillow; fail closed'
            )
        if 'State' in df.columns:
            state = df['State'].eq('UT')
        elif 'StateName' in df.columns:
            state = df['StateName'].eq('UT')
        else:
            raise SchemaError('City Zillow has no state indicator')
        chosen = state & df['RegionName'].str.casefold().isin(geography['city_names'])
    elif level == 'zip':
        if geography is None or not geography.get('zip_codes'):
            raise SchemaError(
                'Verified approximate ZIP polygons required; ZIP-level filtering blocked'
            )
        chosen = df['RegionName'].str.zfill(5).isin(geography['zip_codes'])
    else:
        raise SchemaError(f'Unsupported Zillow geography level: {level}')
    subset = df.loc[chosen].copy()
    if subset.empty:
        raise SchemaError(f'No in-scope observations found in {src}')
    if subset['RegionID'].duplicated().any():
        raise SchemaError('Duplicate Zillow RegionIDs in selected geographic scope')
    keys = [x for x in df.columns if x not in dates]
    out = subset.melt(
        id_vars=keys, value_vars=dates, var_name='observation_date', value_name='value'
    )
    out['date'] = pd.to_datetime(out['observation_date'], errors='coerce')
    out['value'] = pd.to_numeric(out['value'], errors='coerce')
    out['geography_level'] = level
    out['geo_id'] = out['RegionID'].astype(str)
    out['geo_name'] = out['RegionName'].astype(str)
    out['source'] = 'zillow_research'
    out['metric'] = (
        'ZHVI_typical_home_value' if dataset == 'zhvi' else 'ZORI_typical_observed_rent'
    )
    out['unit'] = 'usd_home_value' if dataset == 'zhvi' else 'usd_monthly_rent'
    out['time_frequency'] = 'monthly'
    out['housing_category'] = (
        'SFR_and_condo_mid_tier' if dataset == 'zhvi' else 'SFR_condo_multifamily_all'
    )
    out['seasonal_adjustment'] = (
        'smoothed_seasonally_adjusted' if dataset == 'zhvi' else 'smoothed'
    )
    out['geographic_precision'] = (
        'metro_proxy_not_exact_city'
        if level == 'metro'
        else (
            'municipality_name_with_GIS_boundary_check'
            if level == 'city'
            else 'approximate_ZIP_not_ZCTA'
        )
    )
    out['customer_coverage'] = False
    out['boundary_review_required'] = False
    if level == 'city':
        if not geography.get('source_provenance_verified', False):
            out['boundary_review_required'] = True
        approval = {
            r['city_name'].casefold(): r['customer_allowed']
            for r in geography.get('cities', [])
        }
        # Do not automatically certify cross-boundary or unnamed municipality identity.
        out['customer_coverage'] = out['geo_name'].str.casefold().map(approval).eq(
            True
        ) & bool(geography.get('source_provenance_verified', False))
        out['boundary_review_required'] = ~out['customer_coverage']
    if level == 'zip':
        approval = {
            str(r['zip']): bool(r.get('customer_allowed_without_manual_review', False))
            for r in geography.get('zip_overlaps', [])
        }
        out['customer_coverage'] = out['geo_name'].str.zfill(5).map(approval).eq(
            True
        ) & bool(geography.get('source_provenance_verified', False))
        out['boundary_review_required'] = ~out['customer_coverage']
    out['research_only'] = (level == 'metro') & out['geo_name'].eq('Logan, UT')
    out['source_id'] = src
    return out[
        [
            'source_id',
            'source',
            'metric',
            'geo_id',
            'geo_name',
            'geography_level',
            'geographic_precision',
            'customer_coverage',
            'boundary_review_required',
            'research_only',
            'date',
            'value',
            'unit',
            'time_frequency',
            'housing_category',
            'seasonal_adjustment',
        ]
        + [c for c in keys if c not in ('RegionID', 'RegionName')]
    ]


def fred(path):
    path = Path(path)
    name = path.stem.lower()
    if name not in ('fred_mortgage30us', 'fred_cpiaucsl'):
        raise SchemaError('Unrecognized FRED series')
    code = 'MORTGAGE30US' if 'mortgage' in name else 'CPIAUCSL'
    df = pd.read_csv(path)
    date_col = next(
        (c for c in ('observation_date', 'DATE', 'date') if c in df.columns), None
    )
    if not date_col or code not in df.columns:
        raise SchemaError(
            f'FRED CSV must contain a date column and the exact {code} series'
        )
    val_col = code
    if df[date_col].duplicated().any():
        raise SchemaError('FRED has duplicate observation dates')
    out = pd.DataFrame(
        {
            'date': pd.to_datetime(df[date_col], errors='coerce'),
            'value': pd.to_numeric(df[val_col].replace('.', pd.NA), errors='coerce'),
        }
    )
    out['source_id'] = name
    out['source'] = 'FRED'
    out['metric'] = (
        '30yr_fixed_rate_mortgage_US'
        if code == 'MORTGAGE30US'
        else 'consumer_price_index_all_urban_US'
    )
    out['geo_id'] = 'US'
    out['geo_name'] = 'United States'
    out['geography_level'] = 'national'
    out['geographic_precision'] = 'US_macro_proxy'
    out['customer_coverage'] = False
    out['research_only'] = False
    out['unit'] = (
        'percent_not_fraction' if code == 'MORTGAGE30US' else 'index_1982_84_equals_100'
    )
    out['time_frequency'] = 'weekly' if code == 'MORTGAGE30US' else 'monthly'
    out['seasonal_adjustment'] = (
        'not_adjusted' if code == 'MORTGAGE30US' else 'seasonally_adjusted'
    )
    out['housing_category'] = 'not_applicable'
    return out[
        [
            'source_id',
            'source',
            'metric',
            'geo_id',
            'geo_name',
            'geography_level',
            'geographic_precision',
            'customer_coverage',
            'research_only',
            'date',
            'value',
            'unit',
            'time_frequency',
            'housing_category',
            'seasonal_adjustment',
        ]
    ]


def census(path, geography=None):
    src = Path(path).stem
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, list) or len(raw) < 2:
        raise SchemaError('Invalid Census API JSON response')
    df = pd.DataFrame(raw[1:], columns=raw[0])
    _require(df, ['NAME', 'state'])
    level = 'county' if src.endswith('_counties') else 'place'
    if level == 'county':
        _require(df, ['county'])
        fullcodes = set(FULL_COUNTIES.values())
        df = df.loc[
            df['state'].eq('49')
            & df['county'].isin(fullcodes | set(PARTIAL_COUNTY.values()))
        ].copy()
        df['geographic_precision'] = np.where(
            df['county'].eq('049'),
            'full_Utah_County_OUTSIDE_APPROVED_CORRIDOR',
            'county_verified',
        )
        df['customer_coverage'] = ~df['county'].eq('049')
        df['geo_id'] = '0500000US' + df['state'] + df['county']
    else:
        _require(df, ['place'])
        if geography is None or not geography.get('city_names'):
            raise SchemaError('Official municipal coverage required for ACS places')
        df['city_part'] = (
            df['NAME']
            .str.split(',')
            .str[0]
            .str.replace(' city', '', regex=False)
            .str.replace(' town', '', regex=False)
            .str.casefold()
        )
        municipal_fips = {
            str(r.get('municipal_fips', '')).zfill(5)
            for r in geography.get('cities', [])
            if r.get('municipal_fips')
        }
        match = (
            df['place'].isin(municipal_fips)
            if municipal_fips
            else df['city_part'].isin(geography['city_names'])
        )
        df = df.loc[df['state'].eq('49') & match].copy()
        df['geographic_precision'] = (
            'census_place_vs_municipal_geometry_review_required'
        )
        approval = {
            r['city_name'].casefold(): r['customer_allowed']
            for r in geography.get('cities', [])
        }
        # Place FIPS identifies the entity, not equivalence of 2024 and current boundaries.
        df['customer_coverage'] = False
        if not geography.get('source_provenance_verified', False):
            df['geographic_precision'] = (
                'census_place_scope_provisional_GIS_provenance_unverified'
            )
        df['geo_id'] = '1600000US' + df['state'] + df['place']
    out = []
    for base, (metric, unit) in ACS_VARIABLES.items():
        _require(df, [base + 'E', base + 'M'])
        t = df[
            [
                'NAME',
                'geo_id',
                'geographic_precision',
                'customer_coverage',
                base + 'E',
                base + 'M',
            ]
        ].copy()
        t = t.rename(
            columns={
                'NAME': 'geo_name',
                base + 'E': 'value',
                base + 'M': 'margin_of_error_90pct',
            }
        )
        # Census sentinels for suppressed/unavailable estimates and MOEs are negative.
        for c in ('value', 'margin_of_error_90pct'):
            t[c + '_raw'] = t[c]
            t[c] = pd.to_numeric(t[c], errors='coerce')
            t[c] = t[c].mask(t[c] < 0)
        t['metric'] = metric
        t['unit'] = unit
        out.append(t)
    final = pd.concat(out, ignore_index=True)
    final['source_id'] = src
    final['source'] = 'US_Census_ACS_5year_profile'
    final['geography_level'] = level
    final['research_only'] = False
    final['survey_vintage'] = '2020_2024'
    final['survey_reference_year'] = 2024
    final['date'] = pd.Timestamp('2024-12-31')
    final['time_frequency'] = 'five_year_survey'
    final['housing_category'] = 'ACS_mixed_survey_estimate'
    final['seasonal_adjustment'] = 'not_applicable'
    return final[
        [
            'source_id',
            'source',
            'metric',
            'geo_id',
            'geo_name',
            'geography_level',
            'geographic_precision',
            'customer_coverage',
            'research_only',
            'date',
            'value',
            'unit',
            'time_frequency',
            'housing_category',
            'seasonal_adjustment',
            'margin_of_error_90pct',
            'value_raw',
            'margin_of_error_90pct_raw',
            'survey_vintage',
            'survey_reference_year',
        ]
    ]


def fhfa(path):
    """Conservative support for FHFA quarterly all-transactions formats.

    Refuse to silently reinterpret unknown layouts; preserve hpi index units.
    """
    src = Path(path).stem
    # FHFA's published specification explicitly declares these CSVs headerless.
    # Detect only the documented 4/6-column layouts; keep headered fixtures supported.
    import csv

    with Path(path).open(newline='', encoding='utf-8-sig') as stream:
        first = next(csv.reader(stream))
    headerless = (src == 'fhfa_state' and len(first) == 4 and first[1].isdigit()) or (
        src == 'fhfa_metro' and len(first) == 6 and first[2].isdigit()
    )
    if headerless:
        names = (
            ['state', 'year', 'quarter', 'index_nsa']
            if src == 'fhfa_state'
            else [
                'place_name',
                'cbsa',
                'year',
                'quarter',
                'index_nsa',
                'index_standard_error',
            ]
        )
        x = pd.read_csv(
            path, header=None, names=names, dtype=str, keep_default_na=False
        )
    else:
        x = pd.read_csv(path)
    lower = {str(c).lower().strip(): c for c in x.columns}
    if 'yr' in lower and 'period' in lower:
        y = lower['yr']
        q = lower['period']
    elif 'year' in lower and 'quarter' in lower:
        y = lower['year']
        q = lower['quarter']
    else:
        raise SchemaError(
            'FHFA CSV year/quarter fields unrecognized; inspect official layout'
        )
    idx = next(
        (
            lower[n]
            for n in ['index_nsa', 'hpi', 'index', 'index_not_seasonally_adjusted']
            if n in lower
        ),
        None,
    )
    if idx is None:
        raise SchemaError('FHFA index column unrecognized; cannot assume one')
    if src == 'fhfa_state':
        field = next(
            (lower[n] for n in ['state', 'state_name', 'place_name'] if n in lower),
            None,
        )
        if not field:
            raise SchemaError('FHFA state identity not recognized')
        x = x.loc[x[field].astype(str).str.lower().isin(('ut', 'utah'))].copy()
        geo = 'state'
    else:
        field = next(
            (
                lower[n]
                for n in ['place_name', 'msa_name', 'metro', 'msa', 'name']
                if n in lower
            ),
            None,
        )
        if not field:
            raise SchemaError('FHFA metro identity not recognized')
        # Match known UT metros, not unrelated towns named Logan/Provo/Ogden in other states.
        names = x[field].astype(str)
        match = names.str.contains(
            r'(?i)^(?:Salt Lake City|Ogden|Provo|Logan)(?:[\s,\-]|$)',
            regex=True,
            na=False,
        )
        ut = names.str.contains(
            r'(?i)(?:,|\s)UT(?:[\s,-]|$)|\bUtah\b', regex=True, na=False
        )
        x = x.loc[match & ut].copy()
        geo = 'metro'
    years = pd.to_numeric(x[y], errors='coerce')
    quarters = pd.to_numeric(x[q], errors='coerce')
    bad = (~quarters.isin([1, 2, 3, 4])) | years.isna()
    if bad.any():
        raise SchemaError('Invalid FHFA year/quarter values')
    dates = (
        pd.PeriodIndex.from_fields(
            year=years.astype(int), quarter=quarters.astype(int), freq='Q'
        )
        .to_timestamp(how='end')
        .normalize()
    )
    res = pd.DataFrame(
        {
            'source_id': src,
            'source': 'FHFA',
            'metric': 'FHFA_all_transactions_house_price_index',
            'geo_id': x[field].astype(str),
            'geo_name': x[field].astype(str),
            'geography_level': geo,
            'geographic_precision': (
                'state_aggregate' if geo == 'state' else 'metro_proxy_not_exact_city'
            ),
            'customer_coverage': False,
            'research_only': False,
            'date': dates,
            'value': pd.to_numeric(x[idx], errors='coerce'),
            'unit': (
                'index_1980Q1_equals_100'
                if geo == 'state'
                else 'index_1995Q1_equals_100'
            ),
            'time_frequency': 'quarterly',
            'housing_category': 'single_family_all_transactions',
            'seasonal_adjustment': 'not_seasonally_adjusted',
        }
    )
    if 'cbsa' in x:
        res['geo_id'] = x['cbsa'].astype(str)
    res['research_only'] = res['geo_name'].str.startswith('Logan')
    res['value_raw'] = x[idx].astype(str)
    if 'index_standard_error' in x:
        res['index_standard_error_raw'] = x['index_standard_error'].astype(str)
        res['index_standard_error'] = pd.to_numeric(
            x['index_standard_error']
            .str.strip()
            .str.replace(r'^\(\s*([0-9.]+)\s*\)$', r'\1', regex=True)
            .replace('-', pd.NA),
            errors='raise',
        )
    raw_values = x[idx].astype(str).str.strip()
    bad_tokens = pd.to_numeric(raw_values, errors='coerce').isna() & ~raw_values.isin(
        ['-', '', 'nan']
    )
    if bad_tokens.any():
        raise SchemaError('Unexpected nonnumeric FHFA index token')
    if len(res) == 0:
        raise SchemaError(
            'FHFA source gave zero matching rows: examine index layout/geography'
        )
    return res
