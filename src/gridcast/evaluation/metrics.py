"""Forecast error metrics. MAPE is the primary metric (unit-free: comparable between A and kW)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def mape(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def rmse(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def daily_peak_errors(timestamps, y_true, y_pred) -> tuple[float, float]:
    """(peak MAPE in %, mean absolute peak-hour shift in hours) over the days present."""
    df = pd.DataFrame({"ts": pd.to_datetime(timestamps), "y": y_true, "p": y_pred})
    df["day"] = df["ts"].dt.normalize()
    rows = []
    for _, g in df.groupby("day"):
        it, ip = g["y"].idxmax(), g["p"].idxmax()
        rows.append((abs(g.at[ip, "p"] - g.at[it, "y"]) / g.at[it, "y"],
                     abs(g.at[ip, "ts"].hour - g.at[it, "ts"].hour)))
    if not rows:
        return float("nan"), float("nan")
    arr = np.array(rows, float)
    return float(arr[:, 0].mean() * 100), float(arr[:, 1].mean())


def all_metrics(timestamps, y_true, y_pred) -> dict[str, float]:
    peak_mape, peak_hour = daily_peak_errors(timestamps, y_true, y_pred)
    return {"mape": mape(y_true, y_pred), "rmse": rmse(y_true, y_pred),
            "peak_mape": peak_mape, "peak_hour_shift": peak_hour}
