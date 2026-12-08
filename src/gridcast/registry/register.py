"""Register, for every series, the best servable model of the last training as `challenger`.

The best model is the eligible model (params.yaml > registry.candidate_models) with the
lowest walk-forward MAPE in reports/metrics.json. Its MLflow run's pyfunc model becomes a new
version of `load-<series_id>`, tagged with its metrics, and receives the `challenger` alias.
"""

from __future__ import annotations

import json
import logging
import sys

import mlflow
import pandas as pd
from mlflow.exceptions import MlflowException

from gridcast.config import load_params, project_path
from gridcast.registry.client import get_client, model_name

log = logging.getLogger(__name__)
METRICS = ["mape", "rmse", "peak_mape", "peak_hour_shift", "gain_vs_baseline_pct"]


def register_challengers(params: dict, series: list[str] | None = None) -> dict:
    client = get_client(params)
    reg = params["registry"]
    metrics = json.loads(project_path(params["evaluate"]["metrics_file"]).read_text(encoding="utf-8"))
    train_runs = json.loads(project_path(params["train"]["runs_file"]).read_text(encoding="utf-8"))
    runs, uris = train_runs["runs"], train_runs.get("model_uris", {})

    feats = pd.read_parquet(project_path(params["features"]["file"]), columns=["series_id", "timestamp"])
    feats_end = feats.groupby("series_id")["timestamp"].max()
    out = {}
    for sid in series or list(params["series"]):
        cands = {m: v for m, v in metrics.get(sid, {}).items() if m in reg["candidate_models"]}
        if not cands:
            log.warning("[%s] no eligible model in metrics, skipped", sid)
            continue
        best = min(cands, key=lambda m: cands[m]["mape"])
        run_id = runs[sid][best]
        name = model_name(params, sid)
        try:
            client.get_registered_model(name)
        except MlflowException:
            client.create_registered_model(name, tags={"series_id": sid, "unit": params["series"][sid]["unit"]},
                                           description=f"Day-ahead hourly load forecast for {sid}")
        run = client.get_run(run_id)
        # runs logged before the `train_end` tag existed: they were trained on all the features
        train_end = run.data.tags.get("train_end") or str(feats_end.get(sid, ""))
        source = uris.get(sid, {}).get(best) or f"runs:/{run_id}/model"
        mv = mlflow.register_model(source, name)
        tags = {"series_id": sid, "model": best, "run_id": run_id,
                "train_end": train_end, "data_md5": run.data.tags.get("data_md5", ""),
                **{m: str(cands[best][m]) for m in METRICS}}
        for k, v in tags.items():
            client.set_model_version_tag(name, mv.version, k, v)
        client.set_registered_model_alias(name, reg["challenger_alias"], mv.version)
        out[sid] = {"model_name": name, "version": mv.version, "model": best, "mape": cands[best]["mape"],
                    "run_id": run_id}
        log.info("[%s] %s v%s (%s, MAPE %.2f%%) -> @%s", sid, name, mv.version, best, cands[best]["mape"],
                 reg["challenger_alias"])
    path = project_path(reg["challengers_file"])
    path.write_text(json.dumps(out, indent=2), encoding="utf-8", newline="\n")
    return out


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("mlflow").setLevel(logging.WARNING)
    params = load_params()
    series = sys.argv[1:] or None
    return 0 if register_challengers(params, series) else 1


if __name__ == "__main__":
    sys.exit(main())
