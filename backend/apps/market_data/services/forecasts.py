"""Offline expanding-window forecasts on bounded published monthly level series."""

from decimal import Decimal
from statistics import mean

from .analytics import LEVEL_KINDS, month_number, month_start, month_values

VERSION = "level-baselines/1"
HORIZONS = (3, 6, 12)
MODELS = (
    "last_value",
    "historical_growth",
    "seasonal_naive",
    "simple_exponential_smoothing",
)


def predict(training, horizon):
    last = training[-1]
    # Five-year (or shorter) geometric monthly trend, with fixed smoothing for reproducibility.
    span = min(60, len(training) - 1)
    smoothed = training[0]
    for value in training[1:]:
        smoothed += Decimal("0.20") * (value - smoothed)
    return {
        "last_value": last,
        "historical_growth": last
        * (last / training[-1 - span]) ** (Decimal(horizon) / span),
        "seasonal_naive": training[horizon - 13],
        "simple_exponential_smoothing": smoothed,
    }


def errors(pairs, baseline_mae):
    residuals = [prediction - actual for prediction, actual in pairs]
    mae = mean(abs(value) for value in residuals)
    return {
        "mae": mae,
        "rmse": mean(value * value for value in residuals).sqrt(),
        "bias": mean(residuals),
        "mape_fraction": mean(
            abs(prediction / actual - 1) for prediction, actual in pairs
        ),
        "mae_relative_to_last_value": mae / baseline_mae if baseline_mae else None,
    }


def evaluate(history):
    unavailable = {"status": "insufficient_data", "model_version": VERSION}
    if (
        history["status"] != "available"
        or history["frequency"] != "monthly"
        or history["kind"] not in LEVEL_KINDS
    ):
        return {**unavailable, "reason": "eligible_monthly_level_series_required"}
    values, _ = month_values(history["observations"])
    end = max(values, default=0)
    start = end
    while values.get(start, 0) > 0:
        start -= 1
    training = [values[month] for month in range(start + 1, end + 1)]
    # Identical origins across horizons, with at least 36 training months per fold.
    origins = list(range(35, len(training) - max(HORIZONS)))
    if len(origins) < 32:
        return {
            **unavailable,
            "reason": "requires_79_recent_contiguous_positive_months",
        }
    split = len(origins) * 2 // 3
    validation_origins = origins[:split]
    # Keep validation targets strictly earlier than the first holdout origin.
    holdout_origins = [
        origin
        for origin in origins[split:]
        if origin > validation_origins[-1] + max(HORIZONS)
    ]
    if len(holdout_origins) < 8:
        # Use fixed blocks with a 12-month embargo and reserve the last eight origins.
        holdout_origins = origins[-8:]
        validation_origins = [
            origin
            for origin in origins[:-8]
            if origin + max(HORIZONS) < holdout_origins[0]
        ]
    if len(validation_origins) < 12:
        return {**unavailable, "reason": "insufficient_origins_after_12_month_embargo"}

    results = {}
    for horizon in HORIZONS:

        def score(block):
            pairs = {model: [] for model in MODELS}
            for origin in block:
                actual = training[origin + horizon]
                for model, prediction in predict(
                    training[: origin + 1], horizon
                ).items():
                    pairs[model].append((prediction, actual))
            baseline = mean(
                abs(prediction - actual) for prediction, actual in pairs["last_value"]
            )
            return {
                model: errors(samples, baseline) for model, samples in pairs.items()
            }

        validation, holdout = score(validation_origins), score(holdout_origins)
        candidate = min(MODELS, key=lambda model: validation[model]["mae"])
        accepted = (
            candidate
            if holdout[candidate]["mae"] < holdout["last_value"]["mae"]
            else "last_value"
        )
        results[str(horizon)] = {
            "validation_selected": candidate,
            "selected_model": accepted,
            "validation_metrics": validation,
            "holdout_metrics": holdout,
            "forecast_period": month_start(end + horizon),
            "forecast_value": predict(training, horizon)[accepted],
            "forecast_growth_fraction": predict(training, horizon)[accepted]
            / training[-1]
            - 1,
            "prediction_interval": None,
        }
    return {
        "status": "available",
        "data_kind": "evaluated_forecast",
        "model_version": VERSION,
        "evaluation_basis": "single_published_snapshot_revised_history",
        "limitations": [
            "original_vintages_and_per_observation_release_delays_are_not_reconstructed",
            "horizons_from_last_observed_period",
            "holdout_acceptance_diagnostics_are_not_independent_post_selection_accuracy",
            "prediction_intervals_unavailable",
        ],
        "first_period": month_start(start + 1),
        "forecast_origin": month_start(end),
        "validation_folds": len(validation_origins),
        "holdout_folds": len(holdout_origins),
        "last_validation_origin": month_start(start + 1 + validation_origins[-1]),
        "first_holdout_origin": month_start(start + 1 + holdout_origins[0]),
        "horizons": results,
    }
