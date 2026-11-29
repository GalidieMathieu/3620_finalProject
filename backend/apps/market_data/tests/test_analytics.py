from datetime import date
from decimal import Decimal
from unittest import TestCase

from apps.market_data.services.analytics import (
    compare_monthly_levels,
    coverage,
    historical_rates,
    indicators,
    month_start,
)
from apps.market_data.services.forecasts import evaluate, errors


def series(count=108, *, skipped=()):
    first = 2020 * 12
    return {
        "status": "available",
        "frequency": "monthly",
        "kind": "home_value",
        "start_date": month_start(first),
        "end_date": month_start(first + count - 1),
        "observations": [
            {
                "reference_date": month_start(first + month),
                "value": Decimal(100 + month),
            }
            for month in range(count)
            if month not in skipped
        ],
    }


class HistoricalAnalyticsTests(TestCase):
    def test_deflated_values_and_change_correlation_use_matched_months(self):
        nominal = series(48, skipped=(18,))
        inflation = {**series(48), "kind": "inflation"}
        for row in inflation["observations"]:
            row["value"] *= 2
        result = compare_monthly_levels(nominal, inflation)
        self.assertEqual(result["matched_growth_months"], 45)
        self.assertEqual(result["monthly_growth_correlation"], Decimal(1))
        self.assertEqual(
            {row["value"] for row in result["real_values"]}, {Decimal(100)}
        )

    def test_exact_month_alignment_and_missing_data(self):
        history = series(14, skipped=(12,))
        result = indicators(history)
        self.assertEqual(result["missing_months"], [date(2021, 1, 1)])
        self.assertIsNone(result["latest_growth"]["1"])
        self.assertEqual(
            result["latest_growth"]["12"].quantize(Decimal(".0001")), Decimal(".1188")
        )
        self.assertEqual(historical_rates(history)["status"], "unavailable")
        self.assertIsNone(
            coverage("multi_year", date(2020, 1, 1), date(2024, 12, 31), [])[
                "missing_periods"
            ]
        )

    def test_drawdown_and_recovery(self):
        history = series(4)
        for row, value in zip(history["observations"], (100, 80, 90, 100)):
            row["value"] = Decimal(value)
        result = indicators(history)
        self.assertEqual(result["max_observed_drawdown_contiguous"], Decimal("-.2"))
        self.assertEqual(result["drawdown_recovery"], date(2020, 4, 1))

    def test_growth_scenarios_and_measurement_types(self):
        result = historical_rates(series())
        self.assertEqual(result["sample_count"], 96)
        self.assertLess(result["rates"]["low"], result["rates"]["central"])
        self.assertLess(result["rates"]["central"], result["rates"]["high"])
        self.assertEqual(
            indicators({**series(), "kind": "mortgage"})["growth_status"],
            "unsupported_measurement_or_frequency",
        )


class ForecastTests(TestCase):
    def test_scoring_and_errors(self):
        pairs = [(Decimal(12), Decimal(10)), (Decimal(9), Decimal(10))]
        actual = errors(pairs, Decimal(2))
        self.assertEqual(actual["mae"], Decimal("1.5"))
        self.assertEqual(actual["bias"], Decimal("0.5"))
        self.assertEqual(actual["rmse"], Decimal("2.5").sqrt())
        self.assertEqual(actual["mape_fraction"], Decimal("0.15"))
        self.assertEqual(actual["mae_relative_to_last_value"], Decimal("0.75"))

    def test_chronological_evaluation_and_baseline(self):
        history = series(120)
        result = evaluate(history)
        self.assertEqual(result, evaluate(history))
        self.assertEqual(result["status"], "available")
        self.assertLess(
            result["last_validation_origin"], result["first_holdout_origin"]
        )
        self.assertEqual(set(result["horizons"]), {"3", "6", "12"})
        self.assertIsNone(result["horizons"]["12"]["prediction_interval"])
        self.assertEqual(
            evaluate(series(120, skipped=(100,)))["status"], "insufficient_data"
        )

    def test_stationary_levels_keep_simple_baseline(self):
        history = series(120)
        for row in history["observations"]:
            row["value"] = Decimal(100)
        result = evaluate(history)
        for horizon in result["horizons"].values():
            self.assertEqual(horizon["selected_model"], "last_value")
            self.assertEqual(horizon["forecast_value"], Decimal(100))
