"""Clean raw load data and resample every series to an hourly grid.

Outputs
- data/interim/load_hourly.parquet : long format (timestamp, series_id, load)
- data/interim/weather_dataset_hourly.parquet : Tetouan in-dataset weather, hourly
- reports/data_quality.json : per-series quality counters

Cleaning rules (see params.yaml > cleaning):
1. Marrakech labels midnight with the previous day ("23:30 -> same-day 00:00"): shift to next day.
2. Duplicated timestamps (clock set back one hour) are averaged.
3. Readings <= 0 are treated as missing (outage / meter fault).
4. Resample to hourly mean, label = start of the hour.
5. Multi-zone cities: zones are summed only when every zone is known for that hour.
6. Only gaps of at most `max_interp_gap_hours` are interpolated; longer gaps stay NaN.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from gridcast.config import load_params, project_path

log = logging.getLogger(__name__)


def fix_midnight_labels(ts: pd.Series) -> pd.Series:
    """A 00:00 row coming right after a later time of the *same* date belongs to the next day."""
    ts = pd.to_datetime(ts)
    prev = ts.shift(1)
    mask = (
        (ts.dt.hour == 0)
        & (ts.dt.minute == 0)
        & (prev.dt.normalize() == ts.dt.normalize())
        & (prev > ts)
    )
    return ts + pd.to_timedelta(mask.astype("int64"), unit="D")


def interpolate_short_gaps(s: pd.Series, max_gap: int) -> pd.Series:
    """Time-interpolate NaN runs of length <= max_gap; leave longer runs (and edges) as NaN."""
    isna = s.isna()
    if not isna.any():
        return s
    run_id = (~isna).cumsum()
    run_len = isna.groupby(run_id).transform("sum")
    filled = s.interpolate(method="time", limit_area="inside")
    return s.where(~(isna & (run_len <= max_gap)), filled)


def to_hourly(frame: pd.DataFrame, columns: list[str], *, zero_as_missing: bool,
              max_gap: int, rule: str = "1h") -> tuple[pd.Series, dict]:
    """Turn a timestamp-indexed raw frame into one hourly series (sum of `columns`)."""
    df = frame[columns].astype(float)
    n_dup = int(df.index.duplicated().sum())
    df = df.groupby(level=0).mean().sort_index()
    n_zero = int((df <= 0).sum().sum())
    if zero_as_missing:
        df = df.mask(df <= 0)

    hourly = df.resample(rule).mean()
    missing_before = int(hourly.isna().any(axis=1).sum())
    hourly = hourly.apply(interpolate_short_gaps, max_gap=max_gap)
    total = hourly.sum(axis=1, min_count=len(columns))
    stats = {
        "start": str(total.index.min()),
        "end": str(total.index.max()),
        "n_hours": int(len(total)),
        "duplicated_timestamps": n_dup,
        "zero_readings": n_zero,
        "hours_missing_before_interp": missing_before,
        "hours_missing_after_interp": int(total.isna().sum()),
    }
    return total.rename("load"), stats


def read_tetouan(params: dict) -> pd.DataFrame:
    cfg = params["data"]["tetouan"]
    df = pd.read_csv(project_path(cfg["raw_file"]))
    df["timestamp"] = pd.to_datetime(df["DateTime"], format=cfg["datetime_format"])
    return df.drop(columns="DateTime").set_index("timestamp")


def read_morocco_sheets(params: dict, sheets: list[str]) -> dict[str, pd.DataFrame]:
    path = project_path(params["data"]["morocco"]["raw_file"])
    raw = pd.read_excel(path, sheet_name=sheets)
    out = {}
    for name, df in raw.items():
        df = df.copy()
        df["timestamp"] = fix_midnight_labels(df["DateTime"])
        out[name] = df.drop(columns="DateTime").set_index("timestamp")
    return out


def tetouan_weather_hourly(tet: pd.DataFrame, params: dict) -> pd.DataFrame:
    mapping = params["data"]["tetouan"]["weather_columns"]
    rule = params["cleaning"]["resample_rule"]
    w = tet[list(mapping)].rename(columns=mapping).groupby(level=0).mean().resample(rule).mean()
    w = w.apply(interpolate_short_gaps, max_gap=params["cleaning"]["weather_max_interp_gap_hours"])
    w["city"] = "tetouan"
    return w.reset_index()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    cl = params["cleaning"]
    series_cfg = params["series"]

    tet = read_tetouan(params)
    sheets = sorted({c["sheet"] for c in series_cfg.values() if c["source"] == "morocco"})
    morocco = read_morocco_sheets(params, sheets)

    frames, report = [], {}
    for sid, cfg in series_cfg.items():
        raw = tet if cfg["source"] == "tetouan" else morocco[cfg["sheet"]]
        s, stats = to_hourly(raw, cfg["columns"], zero_as_missing=cl["zero_as_missing"],
                             max_gap=cl["max_interp_gap_hours"], rule=cl["resample_rule"])
        stats["unit"] = cfg["unit"]
        report[sid] = stats
        frames.append(s.reset_index().assign(series_id=sid))
        log.info("%-18s %s -> %s  %6d h  missing after interp: %d",
                 sid, stats["start"], stats["end"], stats["n_hours"], stats["hours_missing_after_interp"])

    load = pd.concat(frames, ignore_index=True)[["timestamp", "series_id", "load"]]
    out = project_path(params["data"]["load_hourly_file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    load.to_parquet(out, index=False)

    w_out = project_path(params["data"]["dataset_weather_file"])
    tetouan_weather_hourly(tet, params).to_parquet(w_out, index=False)

    rep = project_path(params["data"]["quality_report"])
    rep.parent.mkdir(parents=True, exist_ok=True)
    Path(rep).write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
    log.info("Wrote %s (%d rows), %s, %s", out, len(load), w_out, rep)


if __name__ == "__main__":
    main()
