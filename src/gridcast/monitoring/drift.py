"""Drift detection: rolling production MAPE of each champion on data it has never seen.

For every series with a champion, take the observations (actuals + features) recorded after the
champion's training end (`train_end` version tag), keep the last `drift.window_days`, predict them
with the champion and compute the MAPE. Drift is declared when

    rolling MAPE > max(drift.mape_factor x champion backtest MAPE, drift.mape_floor_pct)

Writes drift.report_file (also read by the API's /metrics endpoint).
Usage: python -m gridcast.monitoring.drift
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

import mlflow.pyfunc
import pandas as pd

from gridcast.config import load_params, project_path
from gridcast.evaluation.metrics import mape
from gridcast.features.build import TARGET, feature_columns
from gridcast.registry.client import get_client, model_name, model_uri, version_by_alias

log = logging.getLogger(__name__)


def drift_threshold(champion_mape: float, cfg: dict) -> float:
    return max(cfg["mape_factor"] * champion_mape, cfg["mape_floor_pct"])


def check_series(params: dict, client, sid: str, obs: pd.DataFrame) -> dict:
    cfg = params["drift"]
    champ = version_by_alias(client, model_name(params, sid), params["registry"]["champion_alias"])
    if champ is None:
        return {"status": "no_champion", "drift": False}
    train_end = pd.Timestamp(champ.tags["train_end"]) if champ.tags.get("train_end") else None
    s = obs[obs.series_id == sid].sort_values("timestamp")
    if train_end is not None:
        s = s[s.timestamp > train_end]
    else:  # unknown training end: assume it saw everything available
        s = s.iloc[0:0]
    if not s.empty:
        s = s[s.timestamp > pd.Timestamp(s.timestamp.max()) - pd.to_timedelta(int(cfg["window_days"]), unit="D")]
    base = {"champion_version": champ.version, "champion_model": champ.tags.get("model"),
            "train_end": str(train_end) if train_end is not None else None, "n_hours": int(len(s))}
    if len(s) < cfg["min_hours"]:
        return {**base, "status": "insufficient_data", "drift": False}
    model = mlflow.pyfunc.load_model(model_uri(params, sid, params["registry"]["champion_alias"]))
    pred = model.predict(s[feature_columns(params)])
    rolling = mape(s[TARGET], pred)
    champ_mape = float(champ.tags["mape"])
    thr = drift_threshold(champ_mape, cfg)
    return {**base, "status": "ok", "window_start": str(s.timestamp.min()), "window_end": str(s.timestamp.max()),
            "rolling_mape": round(rolling, 3), "backtest_mape": champ_mape, "threshold": round(thr, 3),
            "drift": bool(rolling > thr)}


def run_drift_check(params: dict, series: list[str] | None = None, observations: pd.DataFrame | None = None) -> dict:
    client = get_client(params)
    if observations is None:
        path = project_path(params["drift"]["observations_file"])
        if not path.exists():  # no simulation running: offline features
            path = project_path(params["drift"]["observations_fallback"])
        log.info("Observations: %s", path)
        observations = pd.read_parquet(path)
    results = {sid: check_series(params, client, sid, observations) for sid in series or list(params["series"])}
    for sid, r in results.items():
        log.info("[%s] %s%s", sid, r["status"],
                 f" rolling MAPE {r['rolling_mape']:.2f}% (threshold {r['threshold']:.2f}%) -> "
                 f"{'DRIFT' if r['drift'] else 'ok'}" if r["status"] == "ok" else "")
    report = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "window_days": params["drift"]["window_days"], "series": results,
              "drifted": [sid for sid, r in results.items() if r["drift"]]}
    project_path(params["drift"]["report_file"]).write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
    return report


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("mlflow").setLevel(logging.ERROR)
    report = run_drift_check(load_params(), sys.argv[1:] or None)
    return 1 if report["drifted"] else 0


if __name__ == "__main__":
    sys.exit(main())
