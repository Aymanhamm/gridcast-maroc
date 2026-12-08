"""Prefect flow `drift_check` (daily): rolling MAPE of each champion; triggers `retrain` on drift.

If the `retrain` deployment exists on the Prefect server it is started (as a separate run of the
deployment); otherwise the retrain flow runs as a sub-flow in this process.
Run locally:  python flows/drift_check.py [--no-trigger]
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

# entrypoint loaded by path (Prefect worker): make `flows` and `gridcast` importable
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))

import argparse

from prefect import flow, get_run_logger, task
from prefect.artifacts import create_markdown_artifact

from flows.retrain import retrain
from gridcast.config import load_params
from gridcast.monitoring.drift import run_drift_check


@task(name="rolling-mape")
def rolling_mape(series: list[str] | None) -> dict:
    report = run_drift_check(load_params(), series)
    rows = []
    for sid, r in report["series"].items():
        if r["status"] == "ok":
            rows.append(f"| {sid} | v{r['champion_version']} | {r['rolling_mape']} | {r['threshold']} | "
                        f"{'🔴 DRIFT' if r['drift'] else '🟢 ok'} |")
        else:
            rows.append(f"| {sid} | {r.get('champion_version', '-')} | - | - | {r['status']} |")
    create_markdown_artifact(key="drift-report", description="Rolling MAPE",
                             markdown="| série | champion | MAPE glissante (%) | seuil (%) | état |\n"
                                      "|---|---|---|---|---|\n" + "\n".join(rows))
    return report


@flow(name="drift_check", log_prints=True)
def drift_check(trigger_retrain: bool = True, series: list[str] | None = None) -> dict:
    logger = get_run_logger()
    report = rolling_mape(series)
    drifted = report["drifted"]
    if not drifted:
        logger.info("No drift detected")
        return {"drifted": [], "retrain": None}
    logger.warning("Drift detected for %s", drifted)
    if not trigger_retrain:
        return {"drifted": drifted, "retrain": "skipped"}
    deployment = load_params()["prefect"]["retrain_deployment"]
    try:
        from prefect.deployments import run_deployment

        run = run_deployment(deployment, parameters={"force": True}, timeout=0, as_subflow=False)
        logger.info("Triggered deployment %s (flow run %s)", deployment, run.id)
        return {"drifted": drifted, "retrain": f"deployment:{run.id}"}
    except Exception as exc:  # noqa: BLE001 - no server / deployment: run in-process
        logger.warning("Deployment %s unavailable (%s): running retrain as a sub-flow", deployment, exc)
        result = retrain(force=True)
        return {"drifted": drifted, "retrain": result}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-trigger", action="store_true")
    ap.add_argument("--series", nargs="*")
    a = ap.parse_args()
    drift_check(trigger_retrain=not a.no_trigger, series=a.series or None)
