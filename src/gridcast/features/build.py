"""Feature engineering for day-ahead (J+1) hourly forecasting.

Every load-derived feature uses a lag of at least 24 h, so one model predicts the
24 hours of day D+1 directly from data available at the end of day D (no recursion):
  - load_lag_24     : load at the same hour on D (t - 24 h)
  - load_lag_168    : load at the same hour one week earlier (t - 168 h)
  - load_roll24_lag24 : mean of the 24 hourly loads ending at t - 24 h
Calendar: hour, dayofweek, month, is_weekend, is_holiday, is_ramadan.
Weather at the target hour: temperature, humidity, wind_speed (observed for training,
Open-Meteo forecast at inference time).
"""

from __future__ import annotations

import logging

import pandas as pd

from gridcast.config import load_params, project_path
from gridcast.features.calendar_ma import check_coverage, is_holiday, is_ramadan

log = logging.getLogger(__name__)

TARGET = "load"
WEATHER = ["temperature", "humidity", "wind_speed"]
CALENDAR = ["hour", "dayofweek", "month", "is_weekend", "is_holiday", "is_ramadan"]
CATEGORICAL = ["hour", "dayofweek", "month"]


def lag_feature_names(params: dict) -> list[str]:
    f = params["features"]
    names = [f"load_lag_{lag}" for lag in f["lags_hours"]]
    names += [f"load_roll{w}_lag{f['rolling_shift_hours']}" for w in f["rolling_windows_hours"]]
    return names


def feature_columns(params: dict) -> list[str]:
    return lag_feature_names(params) + CALENDAR + WEATHER


def calendar_features(ts: pd.DatetimeIndex) -> pd.DataFrame:
    missing = check_coverage(ts)
    if missing:
        log.warning("No holiday/Ramadan calendar coded for years %s (flags set to 0)", missing)
    return pd.DataFrame({
        "hour": ts.hour,
        "dayofweek": ts.dayofweek,
        "month": ts.month,
        "is_weekend": (ts.dayofweek >= 5).astype("int8"),
        "is_holiday": is_holiday(ts).to_numpy(),
        "is_ramadan": is_ramadan(ts).to_numpy(),
    }, index=ts)


def build_series_features(g: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Features for one series. `g` is indexed by an hourly, gap-free timestamp index."""
    f = params["features"]
    if min(f["lags_hours"]) < 24 or f["rolling_shift_hours"] < 24:
        raise ValueError("All load lags must be >= 24 h (direct day-ahead forecast)")
    load = g[TARGET]
    out = pd.DataFrame(index=g.index)
    for lag in f["lags_hours"]:
        out[f"load_lag_{lag}"] = load.shift(lag)
    shift = f["rolling_shift_hours"]
    for w in f["rolling_windows_hours"]:
        # window ending at t - shift: min_periods keeps it robust to isolated gaps
        out[f"load_roll{w}_lag{shift}"] = load.shift(shift).rolling(w, min_periods=w // 2).mean()
    out = out.join(calendar_features(g.index))
    out[WEATHER] = g[WEATHER]
    out[TARGET] = load
    return out


def build_features(hourly: pd.DataFrame, params: dict) -> pd.DataFrame:
    parts = []
    for sid, g in hourly.groupby("series_id", sort=False):
        g = g.set_index("timestamp").sort_index().asfreq("1h")
        feats = build_series_features(g, params)
        feats.insert(0, "series_id", sid)
        parts.append(feats)
    df = pd.concat(parts).rename_axis("timestamp").reset_index()
    before = len(df)
    df = df.dropna(subset=[TARGET, *feature_columns(params)])
    log.info("Features: %d rows kept / %d (dropped warm-up and gaps)", len(df), before)
    return df


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    hourly = pd.read_parquet(project_path(params["data"]["processed_file"]))
    df = build_features(hourly, params)
    out = project_path(params["features"]["file"])
    df.to_parquet(out, index=False)
    # CSV export for Orange / KNIME (manual EDA, guides 02-03)
    csv = project_path(params["features"]["csv_export"])
    df.to_csv(csv, index=False, float_format="%.4f")
    for sid, g in df.groupby("series_id"):
        log.info("%-18s %6d rows  %s -> %s", sid, len(g), g.timestamp.min(), g.timestamp.max())
    log.info("Wrote %s and %s", out, csv)


if __name__ == "__main__":
    main()
