"""Source-aware, executed quality gates. Flags are not automatically repaired."""

from .layout import data_dir
import json
from pathlib import Path

import numpy as np
import pandas as pd

STRICT_ERRORS = (
    'duplicates',
    'invalid_dates',
    'invalid_nonpositive',
    'invalid_negative_counts',
    'non_numeric_values',
    'non_finite_values',
    'missing_geographic_ids',
    'invalid_mortgage_rate_values',
)


def inspect_observations(df, source_id, raw_dimensions=None):
    if df.empty:
        return {
            'source_id': source_id,
            'status': 'FAILED_EMPTY',
            'raw_dimensions': raw_dimensions,
            'observations': 0,
            'errors': ['No relevant observations; no export permitted'],
        }
    required = (
        'source_id',
        'metric',
        'geo_id',
        'date',
        'value',
        'time_frequency',
        'geography_level',
    )
    missing_required = [c for c in required if c not in df]
    if missing_required:
        return {
            'source_id': source_id,
            'status': 'FAILED_SCHEMA',
            'observations': len(df),
            'errors': [f'Missing normalized columns: {missing_required}'],
        }
    missing = {c: int(df[c].isna().sum()) for c in df if df[c].isna().any()}
    keys = ['source_id', 'metric', 'geo_id', 'date']
    duplicates = int(df.duplicated(subset=keys).sum())
    nums = pd.to_numeric(df['value'], errors='coerce')
    invalid_non_numeric = int((df['value'].notna() & nums.isna()).sum())
    non_finite = int(np.isinf(nums.to_numpy(dtype=float, na_value=np.nan)).sum())
    metrics = df['metric'].astype('string')
    is_nonnegative_count = metrics.str.startswith('housing_units_', na=False)
    must_positive = metrics.str.contains(
        'typical_home_value|typical_observed_rent|consumer_price_index|house_price_index|median_|household_income|gross_rent',
        regex=True,
        na=False,
    )
    valid = nums.notna() & np.isfinite(nums)
    invalid_nonpositive = int(((nums <= 0) & must_positive & valid).sum())
    negative_counts = int(((nums < 0) & is_nonnegative_count & valid).sum())
    mortgage = metrics.str.contains('mortgage', case=False, na=False)
    mortgage_warn = int((((nums < 0) | (nums > 30)) & mortgage & valid).sum())
    dates = pd.to_datetime(df['date'], errors='coerce')
    invalid_dates = int(dates.isna().sum())
    missing_geo = int(
        df['geo_id'].isna().sum()
        + df['geo_id'].astype('string').str.strip().eq('').sum()
    )
    gaps = 0
    outliers = 0
    bad_month_end = 0
    gap_examples = []
    outlier_examples = []
    for (geo, metric), g in df.assign(_parsed_date=dates, _numeric=nums).groupby(
        ['geo_id', 'metric'], dropna=False
    ):
        g = g.sort_values('_parsed_date')
        ds = g['_parsed_date'].dropna().drop_duplicates().sort_values()
        if len(ds) >= 2:
            freq = str(g['time_frequency'].iloc[0])
            if freq in {'monthly', 'quarterly'}:
                period_code = 'M' if freq == 'monthly' else 'Q'
                periods = ds.dt.to_period(period_code)
                expected = pd.period_range(
                    periods.iloc[0], periods.iloc[-1], freq=period_code
                )
                missing_periods = [str(p) for p in expected if p not in set(periods)]
                gaps += len(missing_periods)
                if missing_periods and len(gap_examples) < 15:
                    gap_examples.append(
                        {
                            'geo_id': str(geo),
                            'metric': str(metric),
                            'missing_periods': missing_periods[:15],
                        }
                    )
                if freq == 'monthly' and source_id.startswith(('zhvi_', 'zori_')):
                    bad_month_end += int((ds != ds + pd.offsets.MonthEnd(0)).sum())
            elif freq == 'weekly':
                differences = ds.diff().dt.days.dropna()
                gaps += int(sum(max(0, round(v / 7) - 1) for v in differences if v > 8))
        if source_id.startswith(('zhvi_', 'zori_')):
            # Observations missing within series MUST NOT be bridged by a pct-change calculation.
            delta = g['_numeric'].pct_change(fill_method=None).abs()
            flagged = delta > 0.30
            outliers += int(flagged.sum())
            if flagged.any() and len(outlier_examples) < 15:
                idx = flagged[flagged].index[0]
                outlier_examples.append(
                    {
                        'geo_id': str(geo),
                        'date': str(g.loc[idx, 'date']),
                        'absolute_monthly_change': round(float(delta.loc[idx]), 6),
                    }
                )
    errors = []
    report = {
        'source_id': source_id,
        'status': 'PREPARED_AND_TESTED',
        'raw_dimensions': raw_dimensions,
        'observations': int(len(df)),
        'geographies': int(df['geo_id'].nunique()),
        'geography_levels': sorted(df['geography_level'].astype(str).unique().tolist()),
        'date_start': str(dates.min().date()) if dates.notna().any() else None,
        'date_end': str(dates.max().date()) if dates.notna().any() else None,
        'missing_by_column': missing,
        'missing_value_observations': int(nums.isna().sum()),
        'missing_geographic_ids': missing_geo,
        'duplicates': duplicates,
        'invalid_nonpositive': invalid_nonpositive,
        'invalid_negative_counts': negative_counts,
        'non_numeric_values': invalid_non_numeric,
        'non_finite_values': non_finite,
        'invalid_dates': invalid_dates,
        'temporal_gaps': int(gaps),
        'gap_examples': gap_examples,
        'suspicious_monthly_growth_gt_30_pct': outliers,
        'outlier_examples': outlier_examples,
        'mortgage_percent_out_of_range_warnings': mortgage_warn,
        'invalid_mortgage_rate_values': mortgage_warn,
        'zillow_non_month_end_dates': bad_month_end,
        'quality_limitations': [],
        'errors': errors,
    }
    if source_id.startswith(('zhvi_', 'zori_')):
        report['quality_limitations'].append(
            'Zillow regional indexes are not individual property transactions'
        )
    if source_id.startswith('acs_'):
        report['quality_limitations'] += [
            'ACS is a five-year survey estimate, not a single-year measurement',
            '90% ACS margins of error are retained and may be suppressed',
        ]
    if 'metro' in source_id:
        report['quality_limitations'].append(
            'Metropolitan boundaries do not equal individual municipalities'
        )
    if outliers:
        report['quality_limitations'].append(
            'Suspicious changes flagged; none automatically removed'
        )
    for name in STRICT_ERRORS:
        if report[name]:
            errors.append(f'{name}: {report[name]}')
    if bad_month_end:
        errors.append(f'Non-month-end Zillow dates: {bad_month_end}')
    if errors:
        report['status'] = 'FAILED_QUALITY_GATE'
    elif gaps or outliers or mortgage_warn or bool(missing):
        report['status'] = 'PREPARED_WITH_WARNINGS'
    return report


def inspect_tax(df):
    r = {
        'source_id': 'tax_area_2025_browser_excerpt',
        'status': 'PREPARED_PARTIAL_OFFICIAL_TRANSCRIPTION',
        'observations': len(df),
        'counties': sorted(df.county_name.unique().tolist()),
        'tax_years': sorted(df.tax_year.unique().tolist()),
        'distinct_tax_areas': df.tax_area_code.nunique(),
        'duplicates': int(
            df.duplicated(['county_name', 'tax_year', 'tax_area_code']).sum()
        ),
        'missing_by_column': {
            c: int(df[c].isna().sum()) for c in df if df[c].isna().any()
        },
        'invalid_rates': int((~df['rate_final_adopted'].between(0, 0.2)).sum()),
        'outlier_warnings': int((df['rate_final_adopted'] > 0.03).sum()),
        'limitations': [
            'Only four previously transcribed Morgan County tax areas; NOT a complete source',
            'Official PDF was not downloaded in this runtime; text is a manual transcription',
            'A property must be mapped to its tax area before using a tax rate',
            'Certified, proposed, and final adopted are separate measurements',
        ],
    }
    return r


def save_report(report, root):
    out = data_dir(root, '03_quality_reports') / f'{report["source_id"]}_quality.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, default=str), encoding='utf-8')
    return out
