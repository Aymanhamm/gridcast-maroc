"""Prefect flow `retrain`: data -> features -> train -> evaluate -> gates -> promotion.

The ML steps are the DVC stages (single source of truth for the pipeline); registration,
quality gates and promotion use the MLflow Model Registry.
Run locally:  python flows/retrain.py [--force]
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

# entrypoint loaded by path (Prefect worker): make `flows` and `gridcast` importable
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))

import argparse
import os
import subprocess
import sys
from pathlib import Path

from prefect import flow, get_run_logger, task
from prefect.artifacts import create_markdown_artifact

from gridcast.config import PROJECT_ROOT, load_params
from gridcast.gates.gates import run_gates
from gridcast.registry.promote import promote_passed
from gridcast.registry.register import register_challengers


def _env() -> dict:
    env = os.environ.copy()
    # DVC stages call `python`: make it the interpreter running this flow (the project venv)
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
    return env


@task(name="dvc-repro", task_run_name="dvc repro {stage}")
def dvc_repro(stage: str, force: bool = False) -> str:
    logger = get_run_logger()
    cmd = [sys.executable, "-m", "dvc", "repro"] + (["-f", "-s"] if force else []) + [stage]
    logger.info("$ %s", " ".join(cmd[1:]))
    proc = subprocess.run(cmd, cwd=PROJECT_ROOT, env=_env(), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-25:])
    logger.info(tail)
    if proc.returncode != 0:
        raise RuntimeError(f"dvc repro {stage} failed (exit {proc.returncode})")
    return tail


@task(name="register-challengers")
def register(series: list[str] | None) -> dict:
    return register_challengers(load_params(), series)


@task(name="quality-gates")
def gates(series: list[str] | None) -> dict:
    report = run_gates(load_params(), series)
    rows = "\n".join(
        f"| {sid} | v{r['challenger_version']} ({r['challenger_model']}) | "
        f"{'v' + str(r['champion_version']) if r['champion_version'] else '-'} | "
        + " | ".join(f"{'✅' if c['passed'] else '❌'} {c['value']}" for c in r["checks"])
        + f" | **{'PASS' if r['passed'] else 'FAIL'}** |"
        for sid, r in report["series"].items())
    create_markdown_artifact(
        key="gates-report",
        markdown="| série | challenger | champion | MAPE | gain vs baseline (%) | latence p95 (ms) | résultat |\n"
                 "|---|---|---|---|---|---|---|\n" + rows,
        description="Quality gates")
    return report


@task(name="promote")
def promote(report: dict) -> dict:
    return promote_passed(load_params(), report)


@flow(name="retrain", log_prints=True)
def retrain(force: bool = False, series: list[str] | None = None) -> dict:
    """Weekly retraining. `force` re-runs training even if DVC sees no change (drift-triggered retrain)."""
    logger = get_run_logger()
    dvc_repro("prepare")                 # data: clean -> weather -> prepare
    dvc_repro("features")
    dvc_repro("train", force=force)
    dvc_repro("evaluate")
    challengers = register(series)
    report = gates(series)
    promoted = promote(report)
    if report["n_failed"]:
        logger.warning("Gates failed for: %s (champions unchanged)",
                       [s for s, r in report["series"].items() if not r["passed"]])
    logger.info("Promoted: %s", promoted)
    return {"challengers": challengers, "promoted": promoted, "gates_all_passed": report["all_passed"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--series", nargs="*")
    a = ap.parse_args()
    retrain(force=a.force, series=a.series or None)
