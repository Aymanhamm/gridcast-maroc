from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from mlflow.exceptions import MlflowException

from gridcast.config import load_params
from gridcast.features.build import feature_columns
from gridcast.gates import gates
from gridcast.monitoring import drift


class FakeClient:
    """Minimal stand-in for MlflowClient's alias lookup."""

    def __init__(self, versions: dict[str, SimpleNamespace]):
        self.versions = versions

    def get_model_version_by_alias(self, name, alias):
        if alias not in self.versions:
            raise MlflowException("no alias")
        return self.versions[alias]


class ConstantModel:
    def __init__(self, value):
        self.value = value

    def predict(self, X):
        return np.full(len(X), self.value, dtype=float)


def _version(version, mape, gain=30.0, train_end="2017-11-30 23:00:00"):
    return SimpleNamespace(version=version, tags={"mape": str(mape), "gain_vs_baseline_pct": str(gain),
                                                  "model": "ridge", "train_end": train_end})


def _features(params, start="2017-11-20", days=20, load=100.0):
    ts = pd.date_range(start, periods=24 * days, freq="h")
    df = pd.DataFrame({c: 1.0 for c in feature_columns(params)}, index=range(len(ts)))
    df["timestamp"], df["series_id"], df["load"] = ts, "tetouan-quads", load
    return df


@pytest.fixture
def params():
    return load_params()


def test_gates_pass_and_fail(params, monkeypatch):
    monkeypatch.setattr(gates.mlflow.pyfunc, "load_model", lambda uri: ConstantModel(1.0))
    feats = _features(params)
    # challenger better than champion, enough gain, fast model -> pass
    ok = gates.evaluate_series(params, FakeClient({"challenger": _version(2, 3.0), "champion": _version(1, 3.5)}),
                               "tetouan-quads", feats)
    assert ok["passed"]
    # challenger worse than champion -> fail
    worse = gates.evaluate_series(params, FakeClient({"challenger": _version(2, 4.0), "champion": _version(1, 3.5)}),
                                  "tetouan-quads", feats)
    assert not worse["passed"]
    assert [c["name"] for c in worse["checks"] if not c["passed"]] == ["mape_better_than_champion"]
    # not enough gain over the baseline -> fail
    low_gain = gates.evaluate_series(params, FakeClient({"challenger": _version(2, 3.0, gain=1.0)}),
                                     "tetouan-quads", feats)
    assert not low_gain["passed"]
    assert low_gain["checks"][0]["note"].startswith("bootstrap")


def test_gates_latency_check_fails_for_slow_model(params, monkeypatch):
    class Slow(ConstantModel):
        def predict(self, X):
            import time
            time.sleep(params["gates"]["max_latency_p95_ms"] / 1000 * 1.2)
            return super().predict(X)

    monkeypatch.setattr(gates.mlflow.pyfunc, "load_model", lambda uri: Slow(1.0))
    small = {**params, "gates": {**params["gates"], "latency_runs": 3, "latency_warmup": 0}}
    res = gates.evaluate_series(small, FakeClient({"challenger": _version(2, 3.0)}), "tetouan-quads",
                                _features(params))
    assert not res["passed"] and res["checks"][-1]["name"] == "latency_p95_ms"


def test_exit_codes():
    assert gates.exit_code({"series": {}, "all_passed": False}) == 2
    assert gates.exit_code({"series": {"a": {}}, "all_passed": True}) == 0
    assert gates.exit_code({"series": {"a": {}}, "all_passed": False}) == 1


def test_drift_threshold_uses_factor_and_floor(params):
    cfg = params["drift"]
    assert drift.drift_threshold(2.0, cfg) == cfg["mape_floor_pct"]
    assert drift.drift_threshold(10.0, cfg) == pytest.approx(10.0 * cfg["mape_factor"])


def test_drift_only_uses_data_after_training_end(params, monkeypatch):
    monkeypatch.setattr(drift.mlflow.pyfunc, "load_model", lambda uri: ConstantModel(100.0))
    client = FakeClient({"champion": _version(1, 3.0)})
    obs = _features(params)  # 2017-11-20 .. 2017-12-09, champion trained until 2017-11-30
    res = drift.check_series(params, client, "tetouan-quads", obs)
    assert res["status"] == "ok" and not res["drift"] and res["rolling_mape"] == 0
    assert pd.Timestamp(res["window_start"]) > pd.Timestamp("2017-11-30 23:00")

    hot = obs.copy()
    hot.loc[hot.timestamp > "2017-12-01", "load"] = 130.0  # +30 % load, prediction stays at 100
    assert drift.check_series(params, client, "tetouan-quads", hot)["drift"]


def test_drift_needs_enough_new_hours(params, monkeypatch):
    monkeypatch.setattr(drift.mlflow.pyfunc, "load_model", lambda uri: ConstantModel(100.0))
    client = FakeClient({"champion": _version(1, 3.0, train_end="2017-12-09 00:00:00")})
    assert drift.check_series(params, client, "tetouan-quads", _features(params))["status"] == "insufficient_data"
    assert drift.check_series(params, FakeClient({}), "tetouan-quads", _features(params))["status"] == "no_champion"
