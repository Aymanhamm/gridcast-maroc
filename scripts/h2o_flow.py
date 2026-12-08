"""Start a local H2O cluster, load the features of one series and run AutoML, then keep the
cluster alive so the H2O Flow web UI (http://localhost:54321) can be explored (guide 06).

Usage:  .venv\\Scripts\\python.exe scripts\\h2o_flow.py --series tetouan-quads
"""

from __future__ import annotations

import argparse

import h2o
import pandas as pd
from h2o.automl import H2OAutoML

from gridcast.config import load_params, project_path
from gridcast.evaluation.backtest import monthly_folds
from gridcast.features.build import TARGET, feature_columns


def main() -> None:
    params = load_params()
    hcfg = params["models"]["h2o"]
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", default="tetouan-quads", choices=list(params["series"]))
    ap.add_argument("--runtime", type=int, default=hcfg["max_runtime_secs"] * 2)
    args = ap.parse_args()

    df = pd.read_parquet(project_path(params["features"]["file"]))
    df = df[df.series_id == args.series].sort_values("timestamp").reset_index(drop=True)
    last = monthly_folds(df["timestamp"], params["backtest"]["min_train_months"], 1)[0]
    cols = feature_columns(params)

    h2o.init(max_mem_size=hcfg["max_mem_size"], nthreads=hcfg["nthreads"])
    train = h2o.H2OFrame(df.loc[last.train_idx, cols + [TARGET]], destination_frame=f"{args.series}_train")
    test = h2o.H2OFrame(df.loc[last.test_idx, cols + [TARGET]], destination_frame=f"{args.series}_test")
    aml = H2OAutoML(max_runtime_secs=args.runtime, max_models=hcfg["max_models"], seed=hcfg["seed"],
                    exclude_algos=hcfg["exclude_algos"], sort_metric="RMSE",
                    project_name=f"gridcast_{args.series.replace('-', '_')}")
    aml.train(x=cols, y=TARGET, training_frame=train, leaderboard_frame=test)
    print(aml.leaderboard.head(10))
    print(f"\nTest month: {last.label}. H2O Flow: http://localhost:54321")
    input("Press Enter to shut the H2O cluster down...")
    h2o.cluster().shutdown()


if __name__ == "__main__":
    main()
