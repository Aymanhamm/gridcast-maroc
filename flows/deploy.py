"""Create the Prefect deployments (process work pool) with their schedules.

Prerequisites: a Prefect server (`make prefect-server`) and the work pool
(`prefect work-pool create gridcast-pool --type process`, done by `make prefect-deploy`).
A worker then runs the scheduled flows: `make prefect-worker`.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

# entrypoint loaded by path (Prefect worker): make `flows` and `gridcast` importable
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))

import os

from prefect import flow
from prefect.schedules import Cron

from gridcast.config import PROJECT_ROOT, load_params


def main() -> None:
    cfg = load_params()["prefect"]
    # code location seen by the worker (e.g. /app inside the prefect-worker container)
    source = os.environ.get("GRIDCAST_DEPLOY_SOURCE", str(PROJECT_ROOT))
    retrain_name = cfg["retrain_deployment"].split("/", 1)[1]
    flow.from_source(source=source, entrypoint="flows/retrain.py:retrain").deploy(
        name=retrain_name, work_pool_name=cfg["work_pool"],
        schedules=[Cron(cfg["retrain_cron"], timezone=cfg["timezone"])],
        parameters={"force": False}, tags=["gridcast", "training"],
        description="Weekly retraining: DVC pipeline -> registry -> quality gates -> promotion",
        print_next_steps=False,
    )
    flow.from_source(source=source, entrypoint="flows/drift_check.py:drift_check").deploy(
        name="drift-daily", work_pool_name=cfg["work_pool"],
        schedules=[Cron(cfg["drift_cron"], timezone=cfg["timezone"])],
        parameters={"trigger_retrain": True}, tags=["gridcast", "monitoring"],
        description="Daily rolling-MAPE drift check; triggers retrain above the threshold",
        print_next_steps=False,
    )
    print(f"Deployments created: retrain/{retrain_name}, drift_check/drift-daily (pool {cfg['work_pool']})")


if __name__ == "__main__":
    main()
