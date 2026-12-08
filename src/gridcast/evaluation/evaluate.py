"""Compute backtest metrics, draw backtest curves (PNG) and log both to the MLflow runs of `train`.

Outputs
- reports/metrics.json : per series and model, metrics averaged over folds + gain vs baseline
- reports/plots/backtest_<series>.png, reports/plots/mape_by_series.png
"""

from __future__ import annotations

import json
import logging

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from mlflow.tracking import MlflowClient  # noqa: E402

from gridcast.config import load_params, project_path  # noqa: E402
from gridcast.evaluation.metrics import all_metrics  # noqa: E402
from gridcast.models.train import setup_mlflow  # noqa: E402

log = logging.getLogger(__name__)
BASELINE = "naive_seasonal"


def compute_metrics(preds: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (per-fold metrics, metrics over all test points) for every (series, model)."""
    fold_rows, all_rows = [], []
    for (sid, model), g in preds.groupby(["series_id", "model"], sort=False):
        for fold, gf in g.groupby("fold"):
            fold_rows.append({"series_id": sid, "model": model, "fold": fold,
                              **all_metrics(gf.timestamp, gf.y_true, gf.y_pred)})
        all_rows.append({"series_id": sid, "model": model, "n_points": len(g),
                         **all_metrics(g.timestamp, g.y_true, g.y_pred)})
    overall = pd.DataFrame(all_rows)
    base = overall[overall.model == BASELINE].set_index("series_id")["mape"]
    overall["gain_vs_baseline_pct"] = (1 - overall["mape"] / overall["series_id"].map(base)) * 100
    return pd.DataFrame(fold_rows), overall


def plot_series(preds: pd.DataFrame, sid: str, unit: str, days: int, path) -> None:
    g = preds[preds.series_id == sid]
    last_fold = sorted(g.fold.unique())[-1]
    g = g[g.fold == last_fold]
    end = g.timestamp.max()
    cutoff = pd.Timestamp(end) - pd.to_timedelta(int(days), unit="D")
    g = g[g.timestamp > cutoff]
    fig, ax = plt.subplots(figsize=(13, 4.5))
    truth = g[g.model == g.model.iloc[0]]
    ax.plot(truth.timestamp, truth.y_true, color="black", lw=2, label="réel")
    for model, gm in g.groupby("model"):
        ax.plot(gm.timestamp, gm.y_pred, lw=1, label=model, alpha=0.85)
    ax.set_title(f"{sid} - backtest, fin du fold {last_fold} ({days} derniers jours)")
    ax.set_ylabel(f"charge ({unit})")
    ax.legend(ncol=5, fontsize=8, loc="upper left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def plot_mape(overall: pd.DataFrame, path) -> None:
    pivot = overall.pivot(index="series_id", columns="model", values="mape")
    ax = pivot.plot.bar(figsize=(12, 4.5), rot=20)
    ax.set_ylabel("MAPE (%)")
    ax.set_title("MAPE du backtest walk-forward par série et par modèle")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=110)
    plt.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    preds = pd.read_parquet(project_path(params["train"]["predictions_file"]))
    runs = json.loads(project_path(params["train"]["runs_file"]).read_text(encoding="utf-8"))
    per_fold, overall = compute_metrics(preds)

    plots_dir = project_path(params["evaluate"]["plots_dir"])
    plots_dir.mkdir(parents=True, exist_ok=True)
    plot_paths = {}
    for sid, cfg in params["series"].items():
        p = plots_dir / f"backtest_{sid}.png"
        plot_series(preds, sid, cfg["unit"], params["evaluate"]["plot_days"], p)
        plot_paths[sid] = p
    summary_png = plots_dir / "mape_by_series.png"
    plot_mape(overall, summary_png)

    setup_mlflow(params)
    client = MlflowClient()
    metric_names = ["mape", "rmse", "peak_mape", "peak_hour_shift", "gain_vs_baseline_pct"]
    for row in overall.itertuples(index=False):
        run_id = runs["runs"].get(row.series_id, {}).get(row.model)
        if not run_id:
            continue
        for m in metric_names:
            client.log_metric(run_id, m, float(getattr(row, m)))
        folds = per_fold[(per_fold.series_id == row.series_id) & (per_fold.model == row.model)]
        for step, f in enumerate(folds.sort_values("fold").itertuples(index=False)):
            client.log_metric(run_id, "fold_mape", float(f.mape), step=step)
            client.log_metric(run_id, "fold_rmse", float(f.rmse), step=step)
        client.log_artifact(run_id, str(plot_paths[row.series_id]), artifact_path="plots")
    if runs.get("parent_run_id"):
        client.log_artifact(runs["parent_run_id"], str(summary_png), artifact_path="plots")
        for sid in params["series"]:
            best = overall[overall.series_id == sid].nsmallest(1, "mape").iloc[0]
            client.log_metric(runs["parent_run_id"], f"best_mape_{sid}", float(best.mape))

    metrics = {sid: {r.model: {m: round(float(getattr(r, m)), 4) for m in metric_names}
                     for r in g.itertuples(index=False)}
               for sid, g in overall.groupby("series_id")}
    project_path(params["evaluate"]["metrics_file"]).write_text(json.dumps(metrics, indent=2), encoding="utf-8", newline="\n")

    table = overall.pivot(index="series_id", columns="model", values="mape").round(2)
    log.info("MAPE (%%) over backtest folds:\n%s", table.to_string())


if __name__ == "__main__":
    main()
