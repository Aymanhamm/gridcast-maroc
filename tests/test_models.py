import numpy as np
import pandas as pd

from gridcast.config import load_params
from gridcast.features.build import build_series_features, feature_columns
from gridcast.models.base import enabled_models, make_model


def _features(params, days=60):
    idx = pd.date_range("2017-01-01", periods=24 * days, freq="h")
    rng = np.random.default_rng(0)
    daily = 100 + 30 * np.sin(2 * np.pi * idx.hour / 24)
    g = pd.DataFrame({"load": daily + rng.normal(0, 1, len(idx)), "temperature": 15.0,
                      "humidity": 60.0, "wind_speed": 2.0}, index=idx)
    f = build_series_features(g, params).dropna()
    return f[feature_columns(params)], f["load"]


def test_naive_seasonal_returns_week_lag():
    params = load_params()
    X, y = _features(params)
    m = make_model("naive_seasonal", params).fit(X, y)
    np.testing.assert_array_equal(m.predict(X), X["load_lag_168"].to_numpy())


def test_ridge_learns_daily_profile():
    params = load_params()
    X, y = _features(params)
    split = len(X) - 24 * 7
    m = make_model("ridge", params).fit(X.iloc[:split], y.iloc[:split])
    pred = m.predict(X.iloc[split:])
    mape = np.mean(np.abs(pred - y.iloc[split:]) / y.iloc[split:]) * 100
    assert mape < 5


def test_h2o_can_be_disabled():
    params = load_params()
    params = {**params, "models": {**params["models"], "h2o": {**params["models"]["h2o"], "enabled": False}}}
    assert "h2o" not in enabled_models(params)


def test_flaml_predicts_with_a_column_that_was_constant_at_fit_time():
    from gridcast.models.base import FlamlModel

    rng = np.random.default_rng(0)
    X = pd.DataFrame({"a": rng.normal(size=300), "b": rng.normal(size=300), "flag": 0})   # flag constant
    y = 100 + 5 * X.a + X.b
    m = FlamlModel({"time_budget": 2, "estimator_list": ["rf"], "metric": "mape", "seed": 0}).fit(X, y)
    X2 = X.assign(flag=1)                                   # e.g. is_ramadan in the test fold
    assert len(m.predict(X2)) == 300
    assert list(m.export().feature_names_in_) == ["a", "b", "flag"]
