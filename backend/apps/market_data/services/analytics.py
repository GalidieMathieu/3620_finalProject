"""Pure monthly indicators with explicit gaps and measurement conventions."""

from datetime import date
from decimal import Decimal, localcontext
from statistics import median, stdev

LEVEL_KINDS = {"home_value", "home_price_index", "rent", "inflation"}
VERSION = "monthly-history/1"


def month_number(day):
    return day.year * 12 + day.month - 1


def month_start(number):
    year, month = divmod(number, 12)
    return date(year, month + 1, 1)


def month_values(rows):
    values = {}
    duplicates = set()
    for row in rows:
        month = month_number(row["reference_date"])
        if month in values:
            duplicates.add(month)
        values[month] = row["value"]
    for month in duplicates:
        del values[month]
    return values, duplicates


def coverage(frequency, start, end, observations):
    if frequency == "weekly":
        number = lambda day: (day.toordinal() - 1) // 7
        label = lambda key: date.fromordinal(key * 7 + 1)
    elif frequency in {"monthly", "quarterly", "annual"}:
        width = {"monthly": 1, "quarterly": 3, "annual": 12}[frequency]
        number = lambda day: month_number(day) // width
        label = lambda key: month_start(key * width)
    else:
        return {
            "expected_periods": None,
            "missing_periods": None,
            "coverage_basis": "no_regular_cadence",
        }
    observed = {number(row["reference_date"]) for row in observations}
    first, last = number(start), number(end)
    return {
        "expected_periods": last - first + 1,
        "missing_periods": [
            label(key) for key in range(first, last + 1) if key not in observed
        ],
        "coverage_basis": "calendar_buckets_over_requested_interval",
    }


def growth_windows(values, months, *, contiguous=False):
    with localcontext() as context:
        context.prec = 36
        return {
            month: (
                (end / values[month - months]) ** (Decimal(12) / months) - 1
                if months > 12
                else end / values[month - months] - 1
            )
            for month, end in sorted(values.items())
            if end > 0
            and values.get(month - months, 0) > 0
            and (
                not contiguous
                or all(
                    values.get(key, 0) > 0 for key in range(month - months, month + 1)
                )
            )
        }


def indicators(history):
    if history["status"] != "available":
        return history
    rows = history["observations"]
    output = {
        "status": "available",
        "data_kind": "calculated_historical_indicator",
        "calculation_version": VERSION,
        "observation_count": len(rows),
        "first_observation": rows[0]["reference_date"],
        "last_observation": rows[-1]["reference_date"],
    }
    if (
        history["frequency"] not in {"monthly", "quarterly"}
        or history["kind"] not in LEVEL_KINDS
    ):
        return {
            **output,
            "growth_status": "unsupported_measurement_or_frequency",
            "missing_months": None,
        }
    values, duplicates = month_values(rows)
    step = 3 if history["frequency"] == "quarterly" else 1
    missing = coverage(
        history["frequency"], history["start_date"], history["end_date"], rows
    )["missing_periods"]
    rolling = {
        lag: growth_windows(values, lag) if lag >= step else {}
        for lag in (1, 3, 6, 12, 36, 60)
    }
    returns = list(rolling[step].values())
    peak = None
    peak_month = None
    maximum_drawdown = None
    recovery = None
    drawdown_peak = trough = None
    previous = None
    for month, value in sorted(values.items()):
        if value <= 0:
            peak = previous = None
            continue
        if previous is None or month != previous + step:
            peak = None
        previous = month
        if peak is None or value >= peak:
            if (
                trough is not None
                and recovery is None
                and peak_month == drawdown_peak
                and peak is not None
            ):
                recovery = month
            peak, peak_month = value, month
        drawdown = value / peak - 1
        if maximum_drawdown is None or drawdown < maximum_drawdown:
            maximum_drawdown = drawdown
            drawdown_peak, trough, recovery = peak_month, month, None
    last_month = month_number(output["last_observation"])
    annual_changes = sorted(rolling[12].values())
    annualized_to_latest = []
    if values.get(last_month, 0) > 0:
        for month, start in sorted(values.items()):
            elapsed = last_month - month
            if elapsed >= 12 and start > 0:
                annualized_to_latest.append(
                    {
                        "start_period": month_start(month),
                        "annualized_growth_fraction": (values[last_month] / start)
                        ** (Decimal(12) / elapsed)
                        - 1,
                    }
                )
    return {
        **output,
        "growth_status": "available" if any(rolling.values()) else "insufficient_data",
        "missing_months": missing if step == 1 else None,
        "missing_periods": missing,
        "duplicate_months": [month_start(month) for month in sorted(duplicates)],
        "latest_growth": {
            str(lag): samples.get(last_month) for lag, samples in rolling.items()
        },
        "rolling_growth": {
            str(lag): [
                {"period": month_start(month), "growth": value}
                for month, value in samples.items()
            ]
            for lag, samples in rolling.items()
        },
        "growth_unit": "fraction; 36 and 60 month windows annualized",
        "annualized_growth_by_start": annualized_to_latest,
        "trailing_annual_growth_distribution": (
            {
                "minimum": annual_changes[0],
                "median": median(annual_changes),
                "maximum": annual_changes[-1],
                "samples": len(annual_changes),
            }
            if annual_changes
            else None
        ),
        "annualized_monthly_volatility": (
            stdev(returns) * Decimal(12).sqrt()
            if len(returns) > 1 and step == 1
            else None
        ),
        "annualized_quarterly_volatility": (
            stdev(returns) * Decimal(4).sqrt()
            if len(returns) > 1 and step == 3
            else None
        ),
        "max_observed_drawdown_contiguous": maximum_drawdown,
        "drawdown_peak": (
            month_start(drawdown_peak) if drawdown_peak is not None else None
        ),
        "drawdown_trough": month_start(trough) if trough is not None else None,
        "drawdown_recovery": month_start(recovery) if recovery is not None else None,
    }


def compare_monthly_levels(history, benchmark):
    unavailable = {
        "status": "unavailable",
        "reason": "compatible_monthly_levels_required",
    }
    if any(
        item["status"] != "available"
        or item["frequency"] != "monthly"
        or item["kind"] not in LEVEL_KINDS
        for item in (history, benchmark)
    ):
        return unavailable
    values, _ = month_values(history["observations"])
    reference, _ = month_values(benchmark["observations"])
    common = sorted(
        month for month in values.keys() & reference.keys() if reference[month] > 0
    )
    if not common:
        return {"status": "unavailable", "reason": "no_matching_months"}
    left, right = growth_windows(values, 1), growth_windows(reference, 1)
    matching = sorted(left.keys() & right.keys())
    correlation = None
    if len(matching) >= 36:
        # Descriptive correlation of changes. No independence or significance claim.
        xs, ys = [left[key] for key in matching], [right[key] for key in matching]
        mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
        xx = sum((x - mean_x) ** 2 for x in xs)
        yy = sum((y - mean_y) ** 2 for y in ys)
        if xx > 0 and yy > 0:
            correlation = (
                sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
                / (xx * yy).sqrt()
            )
    return {
        "status": "available",
        "calculation_version": VERSION,
        "monthly_growth_correlation": correlation,
        "matched_growth_months": len(matching),
        "real_base_period": (
            month_start(common[0]) if benchmark["kind"] == "inflation" else None
        ),
        "real_values": (
            [
                {
                    "period": month_start(month),
                    "value": values[month] * reference[common[0]] / reference[month],
                }
                for month in common
            ]
            if benchmark["kind"] == "inflation"
            else None
        ),
    }


def historical_rates(history):
    if history["status"] != "available":
        return {"status": "unavailable", "reason": history.get("reason")}
    if history["kind"] not in LEVEL_KINDS or history["frequency"] != "monthly":
        return {
            "status": "unavailable",
            "reason": "unsupported_measurement_or_frequency",
        }
    values, _ = month_values(history["observations"])
    windows = growth_windows(values, 12, contiguous=True)
    # Overlapping year windows characterize the observed distribution, not probabilities.
    annual = sorted(windows.values())
    if len(annual) < 24:
        return {
            "status": "unavailable",
            "reason": "insufficient_contiguous_annual_windows",
        }
    reference_dates = {
        month_number(row["reference_date"]): row["reference_date"]
        for row in history["observations"]
    }
    return {
        "status": "available",
        "source_type": "historical_reference",
        "calculation_version": VERSION,
        "unit": "effective_annual_fraction",
        "methodology": "20th percentile, median, and 80th percentile of contiguous trailing 12-month changes",
        "limitations": [
            "overlapping_historical_windows",
            "planning_assumption",
            "no_probability_calibration",
        ],
        "sample_count": len(annual),
        "first_observation": reference_dates[min(windows) - 12],
        "last_observation": reference_dates[max(windows)],
        "rates": {
            "low": annual[(len(annual) - 1) // 5],
            "central": median(annual),
            "high": annual[(len(annual) - 1) * 4 // 5],
        },
    }
