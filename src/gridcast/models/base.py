"""Forecast models sharing one interface: fit(X, y) / predict(X).

AutoML models (FLAML, H2O) search hyper-parameters on their *first* fit only; later
fits (next backtest folds, final model) re-train the best configuration found. This
keeps the walk-forward backtest affordable on a laptop and is documented in the report.
"""

from __future__ import annotations

import inspect
import os
import warnings
import logging
from abc import ABC, abstractmethod

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from gridcast.features.build import CATEGORICAL

log = logging.getLogger(__name__)


class ForecastModel(ABC):
    name: str = "base"
    servable: bool = True  # can be served by the API without a JVM

    def __init__(self, cfg: dict):
        self.cfg = cfg

    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> "ForecastModel": ...

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray: ...

    def get_params(self) -> dict:
        """Parameters logged to MLflow."""
        return {k: v for k, v in self.cfg.items() if not isinstance(v, (list, dict))}

    def export(self):
        """Object to persist for serving (a fitted estimator with .predict)."""
        return self


class NaiveSeasonal(ForecastModel):
    """Same hour one week earlier (J-7)."""

    name = "naive_seasonal"

    def fit(self, X, y):
        self.col = f"load_lag_{self.cfg['lag_hours']}"
        return self

    def predict(self, X):
        return X[self.col].to_numpy(dtype=float)


class RidgeModel(ForecastModel):
    name = "ridge"

    def fit(self, X, y):
        cat = [c for c in CATEGORICAL if c in X.columns]
        num = [c for c in X.columns if c not in cat]
        pre = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
            ("num", StandardScaler(), num),
        ])
        self.pipe = Pipeline([("pre", pre), ("ridge", Ridge(alpha=self.cfg["alpha"]))])
        self.pipe.fit(X, y)
        return self

    def predict(self, X):
        return self.pipe.predict(X)

    def export(self):
        return self.pipe


class FlamlModel(ForecastModel):
    name = "flaml"

    def __init__(self, cfg):
        super().__init__(cfg)
        self.best_estimator_name: str | None = None
        self.best_config: dict | None = None
        self._template = None
        self.estimator = None

    def fit(self, X, y):
        if self._template is None:
            from flaml import AutoML

            automl = AutoML()
            automl.fit(X_train=X, y_train=y, task="regression", metric=self.cfg["metric"],
                       time_budget=self.cfg["time_budget"], estimator_list=self.cfg["estimator_list"],
                       seed=self.cfg["seed"], verbose=0, eval_method="holdout", split_type="time",
                       mlflow_logging=False)  # we log the final model ourselves
            self.best_estimator_name = automl.best_estimator
            self.best_config = automl.best_config
            self._template = automl.model.estimator
            # FLAML's data transformer drops constant columns (e.g. is_ramadan before the first Ramadan of the
            # training window); its raw estimator would then reject them at predict time. Refit the best
            # configuration on all the columns so the model (and the served artefact) takes the full feature set.
            self.estimator = clone(self._template).fit(X, y)
            log.info("FLAML best: %s %s", self.best_estimator_name, self.best_config)
        else:
            self.estimator = clone(self._template).fit(X, y)
        return self

    def predict(self, X):
        return self.estimator.predict(X)

    def get_params(self):
        p = super().get_params()
        p["best_estimator"] = self.best_estimator_name
        for k, v in (self.best_config or {}).items():
            p[f"best_{k}"] = v
        return p

    def export(self):
        # serving predicts 24 rows at a time: thread-pool start-up (n_jobs=-1) costs more than it saves
        if "n_jobs" in self.estimator.get_params():
            self.estimator.set_params(n_jobs=1)
        return self.estimator


class H2OAutoMLModel(ForecastModel):
    """H2O AutoML. Needs a JVM, so it is benchmarked but not served by the API."""

    name = "h2o"
    servable = False
    _SKIP = {"model_id", "training_frame", "validation_frame", "response_column", "ignored_columns",
             "x", "y", "checkpoint", "export_checkpoints_dir", "keep_cross_validation_models",
             "keep_cross_validation_predictions", "keep_cross_validation_fold_assignment",
             "fold_column", "weights_column", "offset_column", "nfolds", "fold_assignment",
             "max_runtime_secs"}

    def __init__(self, cfg):
        super().__init__(cfg)
        self.leader_algo: str | None = None
        self.leader_kwargs: dict | None = None
        self.model = None

    @staticmethod
    def init_cluster(cfg: dict) -> None:
        import h2o

        if h2o.connection() is None or not h2o.connection().connected:
            h2o.init(max_mem_size=cfg["max_mem_size"], nthreads=cfg["nthreads"], verbose=False)
            h2o.no_progress()

    @staticmethod
    def shutdown() -> None:
        import h2o

        try:
            if h2o.connection() is not None and h2o.connection().connected:
                h2o.cluster().shutdown()
        except Exception:  # noqa: BLE001 - best effort
            pass

    def _frame(self, X, y=None):
        import h2o

        df = X.copy()
        if y is not None:
            df["load"] = y.to_numpy()
        return h2o.H2OFrame(df)

    def _estimator_class(self, algo):
        from h2o.estimators import (H2OGeneralizedLinearEstimator, H2OGradientBoostingEstimator,
                                    H2ORandomForestEstimator, H2OXGBoostEstimator)

        return {"gbm": H2OGradientBoostingEstimator, "drf": H2ORandomForestEstimator,
                "glm": H2OGeneralizedLinearEstimator, "xgboost": H2OXGBoostEstimator}[algo]

    def _leader_kwargs(self, leader) -> dict:
        """Non-default parameters of the leader, mapped to the Python estimator's argument names."""
        cls = self._estimator_class(leader.algo)
        accepted = set(inspect.signature(cls.__init__).parameters)
        out = {}
        for k, v in leader.params.items():
            val = v["actual"]
            if k in self._SKIP or val is None or val == v["default"]:
                continue
            if isinstance(val, dict) and "__meta" in val:
                continue
            name = "Lambda" if k == "lambda" else k  # `lambda` is a Python keyword
            if name in accepted:
                out[name] = val
        return out

    def fit(self, X, y):
        self.init_cluster(self.cfg)
        feats = list(X.columns)
        if self.leader_algo is None:
            from h2o.automl import H2OAutoML

            # temporal validation: the last `valid_fraction` of the (chronological) training data
            # ranks the models; no random cross-validation on a time series
            n_valid = max(int(len(X) * self.cfg["valid_fraction"]), 24 * 7)
            train = self._frame(X.iloc[:-n_valid], y.iloc[:-n_valid])
            valid = self._frame(X.iloc[-n_valid:], y.iloc[-n_valid:])
            aml = H2OAutoML(max_runtime_secs=self.cfg["max_runtime_secs"], max_models=self.cfg["max_models"],
                            exclude_algos=self.cfg["exclude_algos"], seed=self.cfg["seed"],
                            nfolds=0, sort_metric="RMSE", verbosity=None)
            aml.train(x=feats, y="load", training_frame=train, validation_frame=valid, leaderboard_frame=valid)
            leader = aml.leader
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                self.leaderboard = aml.leaderboard.as_data_frame().head(10)
            self.leader_algo = leader.algo
            self.leader_kwargs = self._leader_kwargs(leader)
            log.info("H2O leader: %s (%s)", leader.model_id, self.leader_algo)
        # (re)train the leader configuration on the whole training window
        est = self._estimator_class(self.leader_algo)(**self.leader_kwargs)
        est.train(x=feats, y="load", training_frame=self._frame(X, y))
        self.model = est
        return self

    def predict(self, X):
        pred = self.model.predict(self._frame(X))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # single-thread conversion warning (polars not installed)
            return pred.as_data_frame()["predict"].to_numpy()

    def get_params(self):
        p = super().get_params()
        p["leader_algo"] = self.leader_algo
        return p


MODELS = {m.name: m for m in (NaiveSeasonal, RidgeModel, FlamlModel, H2OAutoMLModel)}


def make_model(name: str, params: dict) -> ForecastModel:
    return MODELS[name](params["models"][name])


def enabled_models(params: dict) -> list[str]:
    names = list(params["models"]["candidates"])
    h2o_off = not params["models"]["h2o"].get("enabled", True) or os.environ.get("GRIDCAST_DISABLE_H2O") == "1"
    if "h2o" in names and h2o_off:
        names.remove("h2o")
    return names
