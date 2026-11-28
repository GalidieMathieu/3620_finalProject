"""Availability flags only; no rent growth or financial calculation is performed."""

from collections import defaultdict
from datetime import date

from .common import ExportError, number_kind


def month_number(value):
    value = date.fromisoformat(value)
    return value.year * 12 + value.month - 1


def rental_availability(rows):
    if not rows:
        return []
    latest = max(month_number(row['date']) for row in rows)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['geo_id']].append(row)
    reports = []
    for code, records in sorted(grouped.items()):
        observed = {month_number(row['date']): row for row in records}
        if len(observed) != len(records):
            raise ExportError('Duplicate monthly rent observation')
        valid = {
            key: row
            for key, row in observed.items()
            if number_kind(row['value'])[0] == 'finite'
        }
        first = min(observed)

        def pair(lag):
            return latest in valid and latest - lag in valid

        def complete(lag):
            return all(month in valid for month in range(latest - lag, latest + 1))

        ordered = sorted(valid)
        reports.append(
            {
                'geography_code': code,
                'geography_name': records[0]['geo_name'],
                'first_available_observation': (
                    valid[ordered[0]]['date'] if ordered else None
                ),
                'last_available_observation': (
                    valid[ordered[-1]]['date'] if ordered else None
                ),
                'latest_dataset_month': f'{latest // 12:04d}-{latest % 12 + 1:02d}',
                'total_valid_months': len(valid),
                'missing_months': sum(
                    month not in valid for month in range(first, latest + 1)
                ),
                'explicit_missing_records': sum(
                    number_kind(row['value'])[0] == 'missing' for row in records
                ),
                'absent_calendar_months': sum(
                    month not in observed for month in range(first, latest + 1)
                ),
                'latest_rent_observation_available': latest in valid,
                'year_over_year_pair_available': pair(12),
                'complete_one_year_window_13_months': complete(12),
                'two_year_pair_available': pair(24),
                'five_year_pair_available': pair(60),
                'complete_two_year_window_25_months': complete(24),
                'complete_five_year_window_61_months': complete(60),
                'longer_historical_comparisons_supported': pair(24) or pair(60),
            }
        )
    return reports
