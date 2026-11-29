"""Read and write bounded offline forecast artifacts keyed to the exact series cut."""

import hashlib
import json
import os
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder

from .analytics import month_number
from .forecasts import HORIZONS, VERSION, evaluate


def artifact_path(history):
    root = getattr(settings, "MARKET_FORECAST_ROOT", None)
    if not root or history["status"] != "available":
        return None
    identity = (
        VERSION,
        history["series_id"],
        history["release_fingerprint"],
        history["start_date"],
        history["end_date"],
        history["observations"][-1]["reference_date"],
    )
    key = hashlib.sha256("|".join(map(str, identity)).encode()).hexdigest()
    return Path(root) / f"{key}.json"


def read_forecast(history):
    path = artifact_path(history)
    if path:
        try:
            with path.open("rb") as stream:
                raw = stream.read(65537)
            if len(raw) <= 65536:
                result = json.loads(raw)
                if (
                    result.get("model_version") == VERSION
                    and result.get("artifact_key") == path.stem
                ):
                    if result["status"] == "available":
                        first = month_number(date.fromisoformat(result["first_period"]))
                        origin = month_number(
                            date.fromisoformat(result["forecast_origin"])
                        )
                        if (
                            first > origin
                            or not any(
                                month_number(row["reference_date"]) == first
                                for row in history["observations"]
                            )
                            or month_number(
                                history["observations"][-1]["reference_date"]
                            )
                            != origin
                        ):
                            raise ValueError(
                                "Forecast dates do not match the selected observations."
                            )
                        for horizon in HORIZONS:
                            change = Decimal(
                                result["horizons"][str(horizon)][
                                    "forecast_growth_fraction"
                                ]
                            )
                            if not change.is_finite() or change <= -1:
                                raise ValueError("Invalid forecast growth.")
                    if result["status"] in {"available", "insufficient_data"}:
                        return result
        except (
            OSError,
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            InvalidOperation,
            RecursionError,
        ):
            pass
    return {
        "status": "unavailable",
        "reason": "no_evaluated_artifact_for_series_window",
        "model_version": VERSION,
    }


def write_forecast(history):
    path = artifact_path(history)
    if path is None:
        raise ValueError(
            "An eligible published window and configured forecast root are required."
        )
    result = {**evaluate(history), "artifact_key": path.stem}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(result, stream, cls=DjangoJSONEncoder, allow_nan=False)
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return result
