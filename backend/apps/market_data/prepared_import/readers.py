"""Strict prepared CSV reader. Provider formats are intentionally unsupported."""

import calendar
import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from django.conf import settings
from django.core.exceptions import ValidationError

from ..validators import validate_metadata
from .artifacts import strict_json
from .errors import ImportRejected


@dataclass
class Row:
    fields: dict
    value: Decimal
    reference_date: date
    period_start: date | None
    period_end: date | None
    metadata: dict
    line: int


def iso_date(text, optional=False):
    if optional and text == '':
        return None
    try:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
            raise ValueError()
        return date.fromisoformat(text)
    except (TypeError, ValueError) as error:
        raise ImportRejected(
            'DATE_INVALID', 'Expected a real ISO calendar date'
        ) from error


def exact_decimal(text):
    try:
        if (
            not isinstance(text, str)
            or len(text) > 128
            or not text
            or text != text.strip()
            or not re.fullmatch(
                r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', text
            )
        ):
            raise ValueError()
        value = Decimal(text)
        if not value.is_finite():
            raise ValueError()
        if value.is_zero():
            return Decimal(0)
        sign, digits, exponent = value.as_tuple()
        digits = list(digits)
        while digits[-1] == 0:
            digits.pop()
            exponent += 1
        if max(len(digits) + exponent, 0) > 16 or max(-exponent, 0) > 18:
            raise ImportRejected(
                'DECIMAL_PRECISION', 'Value cannot be stored exactly in NUMERIC(34,18)'
            )
        return Decimal((sign, tuple(digits), exponent))
    except (InvalidOperation, ValueError) as error:
        raise ImportRejected(
            'VALUE_INVALID', 'Expected a finite, nonmissing decimal string'
        ) from error


def read_rows(path, policy):
    columns = (
        (Path(settings.MARKET_CONTRACT_ROOT) / 'observations.columns.txt')
        .read_text()
        .strip()
        .split(',')
    )
    csv.field_size_limit(settings.MARKET_MAX_CSV_FIELD_CHARS)
    limits = {
        'source_code': 160,
        'dataset_code': 160,
        'series_key': 255,
        'metric_code': 160,
        'geography_namespace': 100,
        'geography_code': 160,
        'geography_name': 255,
        'boundary_version': 160,
        'unit': 80,
        'frequency': 16,
        'segment_code': 160,
        'seasonal_adjustment': 160,
        'methodology_code': 160,
    }
    try:
        with Path(path).open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != columns:
                raise ImportRejected(
                    'CSV_HEADER', 'CSV columns/order differ from market-observations/v1'
                )
            for count, record in enumerate(reader, start=1):
                if count > settings.MARKET_MAX_ROWS:
                    raise ImportRejected(
                        'ROW_LIMIT', 'Prepared dataset exceeds its row limit'
                    )
                if None in record or any(record.get(key) is None for key in columns):
                    raise ImportRejected(
                        'CSV_SHAPE', 'CSV row has missing or extra fields', count + 1
                    )
                for field, maximum in limits.items():
                    value = record[field]
                    if (
                        not value
                        or value != value.strip()
                        or len(value) > maximum
                        or any(ord(c) < 32 for c in value)
                    ):
                        raise ImportRejected(
                            'FIELD_INVALID',
                            'Required field is empty, oversized or noncanonical',
                            count + 1,
                        )
                value = exact_decimal(record['value'])
                if policy.positive and value <= 0:
                    raise ImportRejected(
                        'VALUE_RANGE',
                        'This metric requires a positive source value',
                        count + 1,
                    )
                if not policy.positive and value < 0:
                    raise ImportRejected(
                        'VALUE_RANGE',
                        'This metric does not allow negative values',
                        count + 1,
                    )
                if (
                    record['metric_code'] == 'pmms_30y_fixed_rate_percent'
                    and value > 100
                ):
                    raise ImportRejected(
                        'VALUE_RANGE',
                        'Mortgage percentage exceeds the supported source range',
                        count + 1,
                    )
                if (
                    record['metric_code'] not in policy.metrics
                    or record['unit'] != policy.metrics[record['metric_code']]
                ):
                    raise ImportRejected(
                        'METRIC_UNIT',
                        'Metric/unit differs from the approved measurement definition',
                        count + 1,
                    )
                if (
                    record['frequency'],
                    record['segment_code'],
                    record['seasonal_adjustment'],
                    record['methodology_code'],
                ) != (
                    policy.frequency,
                    policy.segment,
                    policy.adjustment,
                    policy.methodology,
                ):
                    raise ImportRejected(
                        'SERIES_DEFINITION',
                        'Frequency, segment, adjustment or methodology differs from the approved product',
                        count + 1,
                    )
                reference = iso_date(record['reference_date'])
                start, end = iso_date(record['period_start'], True), iso_date(
                    record['period_end'], True
                )
                if (start is None) != (end is None) or (
                    start is not None and not start <= reference <= end
                ):
                    raise ImportRejected(
                        'PERIOD_DEFINITION',
                        'Period bounds must be paired and contain the reference date',
                        count + 1,
                    )
                if start is not None and end is not None and start > end:
                    raise ImportRejected(
                        'PERIOD_ORDER', 'Observation period is reversed', count + 1
                    )
                if policy.frequency == 'monthly':
                    month_end = date(
                        reference.year,
                        reference.month,
                        calendar.monthrange(reference.year, reference.month)[1],
                    )
                    if (start, end) != (
                        date(reference.year, reference.month, 1),
                        month_end,
                    ):
                        raise ImportRejected(
                            'PERIOD_DEFINITION',
                            'Monthly bounds must describe the source month',
                            count + 1,
                        )
                    if policy.source == 'zillow' and reference != month_end:
                        raise ImportRejected(
                            'DATE_FREQUENCY',
                            'Zillow source reference date must be month-end',
                            count + 1,
                        )
                    if policy.source == 'fred' and reference.day != 1:
                        raise ImportRejected(
                            'DATE_FREQUENCY',
                            'CPI reference date must retain the published month-start',
                            count + 1,
                        )
                elif policy.frequency == 'quarterly':
                    month = ((reference.month - 1) // 3 + 1) * 3
                    quarter_end = date(
                        reference.year,
                        month,
                        calendar.monthrange(reference.year, month)[1],
                    )
                    if reference != quarter_end or (start, end) != (
                        date(reference.year, month - 2, 1),
                        quarter_end,
                    ):
                        raise ImportRejected(
                            'PERIOD_DEFINITION',
                            'FHFA bounds/reference must describe the source quarter',
                            count + 1,
                        )
                elif policy.frequency == 'multi_year':
                    if (start, end, reference) != (
                        date(2020, 1, 1),
                        date(2024, 12, 31),
                        date(2024, 12, 31),
                    ):
                        raise ImportRejected(
                            'SURVEY_PERIOD',
                            'ACS 2020-2024 is a five-year survey, not a point measurement',
                            count + 1,
                        )
                elif (
                    policy.frequency == 'weekly'
                    and start is not None
                    and (end - start).days != 6
                ):
                    raise ImportRejected(
                        'PERIOD_DEFINITION',
                        'Explicit weekly bounds must span seven calendar days',
                        count + 1,
                    )
                if len(record['observation_metadata_json'].encode('utf-8')) > 16384:
                    raise ImportRejected(
                        'METADATA_LIMIT',
                        'Observation metadata exceeds 16 KiB',
                        count + 1,
                    )
                metadata = strict_json(record['observation_metadata_json'])
                try:
                    validate_metadata(metadata)
                except ValidationError as error:
                    raise ImportRejected(
                        'METADATA_INVALID',
                        'Observation metadata must be a bounded credential-free object',
                        count + 1,
                    ) from error
                if (
                    'research_value_text' in metadata
                    and exact_decimal(metadata['research_value_text']) != value
                ):
                    raise ImportRejected(
                        'SOURCE_VALUE',
                        'Research-value provenance differs from the exported value',
                        count + 1,
                    )
                yield Row(record, value, reference, start, end, metadata, count + 1)
    except (csv.Error, UnicodeError) as error:
        raise ImportRejected(
            'CSV_INVALID', 'Malformed, oversized or non-UTF8 CSV content'
        ) from error
