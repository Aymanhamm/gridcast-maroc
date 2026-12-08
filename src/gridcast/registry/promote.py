"""Promote challengers that passed the quality gates: `champion` alias -> challenger version.

Reads the gates report (reports/gates_report.json). Only series with `passed: true` are promoted.
The former champion version is tagged `retired_at` (it stays in the registry: rollback =
point the `champion` alias back to it, from the MLflow UI or with `--rollback <series>`).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone

from gridcast.config import load_params, project_path
from gridcast.registry.client import get_client, model_name, version_by_alias

log = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def promote_passed(params: dict, report: dict | None = None) -> dict[str, str]:
    reg = params["registry"]
    client = get_client(params)
    if report is None:
        report = json.loads(project_path(params["gates"]["report_file"]).read_text(encoding="utf-8"))
    promoted = {}
    for sid, res in report["series"].items():
        if not res["passed"]:
            log.info("[%s] gates failed, champion unchanged", sid)
            continue
        name = model_name(params, sid)
        new_version = str(res["challenger_version"])
        old = version_by_alias(client, name, reg["champion_alias"])
        client.set_registered_model_alias(name, reg["champion_alias"], new_version)
        client.set_model_version_tag(name, new_version, "promoted_at", _now())
        if old is not None and old.version != new_version:
            client.set_model_version_tag(name, old.version, "retired_at", _now())
        client.delete_registered_model_alias(name, reg["challenger_alias"])
        promoted[sid] = new_version
        log.info("[%s] %s: champion v%s -> v%s", sid, name, old.version if old else "-", new_version)
    return promoted


def rollback(params: dict, sid: str) -> str:
    """Point `champion` back to the most recently retired version."""
    client = get_client(params)
    name = model_name(params, sid)
    current = version_by_alias(client, name, params["registry"]["champion_alias"])
    retired = [v for v in client.search_model_versions(f"name='{name}'") if "retired_at" in v.tags
               and (current is None or v.version != current.version)]
    if not retired:
        raise SystemExit(f"No retired version to roll back to for {name}")
    target = max(retired, key=lambda v: v.tags["retired_at"])
    client.set_registered_model_alias(name, params["registry"]["champion_alias"], target.version)
    client.delete_model_version_tag(name, target.version, "retired_at")
    if current is not None:
        client.set_model_version_tag(name, current.version, "rolled_back_at", _now())
    log.info("[%s] rollback: champion v%s -> v%s", sid, current.version if current else "-", target.version)
    return target.version


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("mlflow").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser()
    ap.add_argument("--rollback", metavar="SERIES", help="restore the previous champion of a series")
    args = ap.parse_args()
    params = load_params()
    if args.rollback:
        rollback(params, args.rollback)
        return 0
    promote_passed(params)
    return 0


if __name__ == "__main__":
    sys.exit(main())
