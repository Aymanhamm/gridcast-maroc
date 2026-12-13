"""Walk-forward backtest of every candidate model on every series, then final fit + MLflow logging.

Outputs
- reports/backtest_predictions.parquet : (series_id, model, fold, timestamp, y_true, y_pred)
- reports/train_runs.json              : MLflow run ids, used by the evaluate stage
- models/<series>/<model>.joblib       : final servable models (fitted on all data)
MLflow: one parent run, one nested run per (series, model) with params, tags and the pyfunc model.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from datetime import datetime

import joblib
import mlflow
import pandas as pd

from gridcast.config import load_params, project_path
from gridcast.evaluation.backtest import monthly_folds
from gridcast.features.build import TARGET, feature_columns
from gridcast.models.base import H2OAutoMLModel, enabled_models, make_model
from gridcast.models.pyfunc import GridcastPyfunc

log = logging.getLogger(__name__)


def setup_mlflow(params: dict) -> None:
    uri = os.environ.get("MLFLOW_TRACKING_URI", params["mlflow"]["tracking_uri"])
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(params["mlflow"]["experiment"])


_DROPPED = ("Connection aborted", "RemoteDisconnected", "Connection reset", "ConnectionResetError")


def start_run(retries: int = 3, wait_s: float = 2.0, **kwargs):
    """mlflow.start_run that survives a dropped keep-alive connection.

    After minutes of training without a request, the tracking server may close the idle HTTP connection just as the
    client reuses it ("Remote end closed connection without response"). Creating a run again is safe: the failed
    request created nothing. Any other error, or the same one after `retries` attempts, is raised.
    """
    for attempt in range(1, retries + 1):
        try:
            return mlflow.start_run(**kwargs)
        except mlflow.exceptions.MlflowException as exc:
            if attempt == retries or not any(m in str(exc) for m in _DROPPED):
                raise
            log.warning("MLflow connection dropped (attempt %d/%d), retrying: %s", attempt, retries, exc)
            time.sleep(wait_s)


def file_md5(path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log_pyfunc(wrapper: GridcastPyfunc, X_example: pd.DataFrame) -> str:
    """Log the pyfunc model in the active run and return its model URI."""
    kwargs = dict(python_model=wrapper, input_example=X_example.head(3),
                  pip_requirements=["pandas", "scikit-learn", "lightgbm", "xgboost", "mlflow"])
    if int(mlflow.__version__.split(".")[0]) >= 3:
        return mlflow.pyfunc.log_model(name="model", **kwargs).model_uri
    return mlflow.pyfunc.log_model(artifact_path="model", **kwargs).model_uri


def backtest_series(sid: str, df: pd.DataFrame, params: dict, cols: list[str]):
    """Return (predictions frame, fitted final models, timings) for one series."""
    bt = params["backtest"]
    df = df.sort_values("timestamp").reset_index(drop=True)
    X, y = df[cols], df[TARGET]
    folds = monthly_folds(df["timestamp"], bt["min_train_months"], bt["max_folds"], bt["min_test_days"])
    log.info("[%s] %d folds: %s", sid, len(folds), [f.label for f in folds])

    preds, finals, timings = [], {}, {}
    for name in enabled_models(params):
        model = make_model(name, params)
        t0 = time.perf_counter()
        try:
            model_preds = []
            for fold in folds:
                model.fit(X.iloc[fold.train_idx], y.iloc[fold.train_idx])
                p = model.predict(X.iloc[fold.test_idx])
                model_preds.append(pd.DataFrame({
                    "series_id": sid, "model": name, "fold": fold.label,
                    "timestamp": df["timestamp"].iloc[fold.test_idx].to_numpy(),
                    "y_true": y.iloc[fold.test_idx].to_numpy(), "y_pred": p,
                }))
        except Exception:
            if model.servable:
                raise
            # A benchmark-only candidate (H2O: its own JVM, the first to die when RAM is short) must not take the whole
            # retrain down: skip it for this series and keep the servable candidates.
            log.exception("[%s] benchmark model %s failed: skipped for this series", sid, name)
            continue
        preds.extend(model_preds)
        bt_secs = time.perf_counter() - t0
        timings[name] = {"backtest_seconds": bt_secs}
        if model.servable:  # final model on all available data (H2O is benchmark-only)
            t0 = time.perf_counter()
            model.fit(X, y)
            timings[name]["final_fit_seconds"] = time.perf_counter() - t0
        finals[name] = model
        log.info("[%s] %-15s backtest %.1fs", sid, name, bt_secs)
    return pd.concat(preds, ignore_index=True), finals, timings, folds


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for noisy in ("flaml", "h2o", "mlflow", "urllib3", "alembic"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    params = load_params()
    setup_mlflow(params)
    feats_path = project_path(params["features"]["file"])
    df = pd.read_parquet(feats_path)
    cols = feature_columns(params)
    models_dir = project_path(params["train"]["models_dir"])
    models_dir.mkdir(parents=True, exist_ok=True)

    all_preds, runs = [], {"parent_run_id": None, "runs": {}, "model_uris": {}}
    run_name = f"train-{datetime.now():%Y%m%d-%H%M%S}"
    try:
        with start_run(run_name=run_name) as parent:
            runs["parent_run_id"] = parent.info.run_id
            mlflow.set_tags({"stage": "train", "data_md5": file_md5(feats_path)})
            mlflow.log_params({
                "features": ",".join(cols), "min_train_months": params["backtest"]["min_train_months"],
                "max_folds": params["backtest"]["max_folds"], "models": ",".join(enabled_models(params)),
            })
            cutoffs = params["train"].get("cutoff") or {}
            for sid, cfg in params["series"].items():
                sdf = df[df.series_id == sid]
                if cutoffs.get(sid):
                    sdf = sdf[sdf.timestamp < pd.Timestamp(cutoffs[sid])]
                    log.info("[%s] training cutoff %s", sid, cutoffs[sid])
                train_end = str(sdf.timestamp.max())
                preds, finals, timings, folds = backtest_series(sid, sdf, params, cols)
                all_preds.append(preds)
                runs["runs"][sid] = {}
                runs["model_uris"][sid] = {}
                for name, model in finals.items():
                    with start_run(run_name=f"{sid}/{name}", nested=True) as child:
                        mlflow.set_tags({"series_id": sid, "model": name, "unit": cfg["unit"],
                                         "city": cfg["city"], "zone": cfg["zone"],
                                         "servable": str(model.servable).lower(),
                                         "train_end": train_end, "data_md5": file_md5(feats_path)})
                        mlflow.log_params({**model.get_params(), "n_folds": len(folds),
                                           "folds": ",".join(f.label for f in folds),
                                           "n_train_rows": len(sdf)})
                        mlflow.log_metrics(timings[name])
                        if model.servable:
                            est = model.export()
                            sdir = models_dir / sid
                            sdir.mkdir(parents=True, exist_ok=True)
                            joblib.dump({"estimator": est, "features": cols}, sdir / f"{name}.joblib")
                            runs["model_uris"][sid][name] = log_pyfunc(
                                GridcastPyfunc(est, cols, sid, name, cfg["unit"]), sdf[cols])
                        elif name == "h2o" and getattr(model, "leaderboard", None) is not None:
                            mlflow.log_text(model.leaderboard.to_csv(index=False), "h2o_leaderboard.csv")
                        runs["runs"][sid][name] = child.info.run_id
    finally:
        if "h2o" in enabled_models(params):
            try:
                H2OAutoMLModel.shutdown()
            except Exception:  # the server may already be dead (see backtest_series)
                log.warning("H2O shutdown failed (server already stopped?)", exc_info=True)

    out = project_path(params["train"]["predictions_file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(all_preds, ignore_index=True).to_parquet(out, index=False)
    project_path(params["train"]["runs_file"]).write_text(json.dumps(runs, indent=2), encoding="utf-8", newline="\n")
    log.info("Wrote %s and run ids", out)


if __name__ == "__main__":
    main()
