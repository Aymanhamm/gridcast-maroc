"""Join hourly load with hourly weather -> data/processed/hourly.parquet.

Columns: timestamp, series_id, city, zone, unit, load, temperature, humidity, wind_speed.
Weather comes from the dataset for Tetouan and from the Open-Meteo archive elsewhere.
"""

from __future__ import annotations

import logging

import pandas as pd

from gridcast.config import load_params, project_path
from gridcast.data.clean import interpolate_short_gaps

log = logging.getLogger(__name__)

WEATHER_COLS = ["temperature", "humidity", "wind_speed"]


def load_weather(params: dict) -> pd.DataFrame:
    frames = [pd.read_parquet(project_path(params["data"]["dataset_weather_file"]))]
    wdir = project_path(params["data"]["weather_dir"])
    frames += [pd.read_parquet(p) for p in sorted(wdir.glob("*.parquet"))]
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    load = pd.read_parquet(project_path(params["data"]["load_hourly_file"]))
    weather = load_weather(params)
    gap = params["cleaning"]["weather_max_interp_gap_hours"]

    meta = pd.DataFrame([
        {"series_id": sid, "city": c["city"], "zone": c["zone"], "unit": c["unit"]}
        for sid, c in params["series"].items()
    ])
    df = load.merge(meta, on="series_id", how="left")
    df = df.merge(weather[["timestamp", "city", *WEATHER_COLS]], on=["timestamp", "city"], how="left")

    parts = []
    for sid, g in df.groupby("series_id", sort=False):
        g = g.set_index("timestamp").sort_index()
        g[WEATHER_COLS] = g[WEATHER_COLS].apply(interpolate_short_gaps, max_gap=gap)
        parts.append(g.reset_index())
        log.info("%-18s rows=%d load NaN=%d weather NaN=%s", sid, len(g), g["load"].isna().sum(),
                 g[WEATHER_COLS].isna().sum().to_dict())
    out_df = pd.concat(parts, ignore_index=True)[
        ["timestamp", "series_id", "city", "zone", "unit", "load", *WEATHER_COLS]]

    out = project_path(params["data"]["processed_file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_parquet(out, index=False)
    log.info("Wrote %s (%d rows)", out, len(out_df))


if __name__ == "__main__":
    main()
