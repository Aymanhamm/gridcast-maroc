"""Quality gates: a challenger may replace the champion only if, for its series,

  1. MAPE(challenger) < MAPE(champion)                (walk-forward backtest MAPE, version tags)
  2. gain over the naive J-7 baseline >= X %          (X = gates.min_gain_vs_baseline_pct)
  3. p95 latency of one 24-hour prediction < 100 ms  (gates.max_latency_p95_ms, measured here)

With no champion yet (first deployment), check 1 passes and is flagged `bootstrap`.
Writes a JSON report (gates.report_file) and exits with code 1 if any series fails,
2 if there is no challenger at all.

Usage: python -m gridcast.gates.gates [series ...]
"""

from __future__ import annotations

import json
import logging
import sys
import time
from datetime import datetime, timezone

import mlflow.pyfunc
import numpy as np
import pandas as pd

from gridcast.config import load_params, project_path
from gridcast.features.build import feature_columns
from gridcast.registry.client import get_client, model_name, model_uri, version_by_alias

log = logging.getLogger(__name__)


def measure_latency_ms(model, X: pd.DataFrame, runs: int, warmup: int) -> dict[str, float]:
    for _ in range(warmup):
        model.predict(X)
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        model.predict(X)
        times.append((time.perf_counter() - t0) * 1000)
    return {"p50_ms": float(np.percentile(times, 50)), "p95_ms": float(np.percentile(times, 95))}


def _check(name: str, passed: bool, value, threshold, note: str = "") -> dict:
    return {"name": name, "passed": bool(passed), "value": value, "threshold": threshold, "note": note}


def evaluate_series(params: dict, client, sid: str, features: pd.DataFrame) -> dict | None:
    reg, g = params["registry"], params["gates"]
    name = model_name(params, sid)
    challenger = version_by_alias(client, name, reg["challenger_alias"])
    if challenger is None:
        log.warning("[%s] no @%s version, skipped", sid, reg["challenger_alias"])
        return None
    champion = version_by_alias(client, name, reg["champion_alias"])
    ch_mape = float(challenger.tags["mape"])
    checks = []

    if champion is None:
        checks.append(_check("mape_better_than_champion", True, ch_mape, None, "bootstrap: no champion yet"))
    else:
        champ_mape = float(champion.tags["mape"])
        checks.append(_check("mape_better_than_champion", ch_mape < champ_mape, ch_mape, champ_mape))

    gain = float(challenger.tags["gain_vs_baseline_pct"])
    checks.append(_check("gain_vs_baseline", gain >= g["min_gain_vs_baseline_pct"], round(gain, 2),
                         g["min_gain_vs_baseline_pct"]))

    model = mlflow.pyfunc.load_model(model_uri(params, sid, reg["challenger_alias"]))
    X = features[features.series_id == sid].sort_values("timestamp").tail(24)[feature_columns(params)]
    lat = measure_latency_ms(model, X, g["latency_runs"], g["latency_warmup"])
    checks.append(_check("latency_p95_ms", lat["p95_ms"] < g["max_latency_p95_ms"], round(lat["p95_ms"], 2),
                         g["max_latency_p95_ms"], f"p50={lat['p50_ms']:.2f} ms"))

    passed = all(c["passed"] for c in checks)
    log.info("[%s] challenger v%s (%s) vs champion %s -> %s", sid, challenger.version,
             challenger.tags.get("model"), f"v{champion.version}" if champion else "none",
             "PASS" if passed else "FAIL " + ",".join(c["name"] for c in checks if not c["passed"]))
    return {"model_name": name, "challenger_version": challenger.version,
            "challenger_model": challenger.tags.get("model"),
            "champion_version": champion.version if champion else None, "checks": checks, "passed": passed}


def run_gates(params: dict, series: list[str] | None = None) -> dict:
    client = get_client(params)
    features = pd.read_parquet(project_path(params["features"]["file"]))
    results = {}
    for sid in series or list(params["series"]):
        res = evaluate_series(params, client, sid, features)
        if res is not None:
            results[sid] = res
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "thresholds": {k: params["gates"][k] for k in ("min_gain_vs_baseline_pct", "max_latency_p95_ms")},
        "series": results,
        "n_passed": sum(r["passed"] for r in results.values()),
        "n_failed": sum(not r["passed"] for r in results.values()),
        "all_passed": bool(results) and all(r["passed"] for r in results.values()),
    }
    path = project_path(params["gates"]["report_file"])
    path.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
    log.info("Gates: %d passed, %d failed -> %s", report["n_passed"], report["n_failed"], path)
    return report


def exit_code(report: dict) -> int:
    if not report["series"]:
        return 2
    return 0 if report["all_passed"] else 1


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("mlflow").setLevel(logging.ERROR)
    params = load_params()
    return exit_code(run_gates(params, sys.argv[1:] or None))


if __name__ == "__main__":
    sys.exit(main())
