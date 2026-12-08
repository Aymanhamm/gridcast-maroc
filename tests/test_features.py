import numpy as np
import pandas as pd
import pytest

from gridcast.config import load_params
from gridcast.features.build import build_series_features, feature_columns
from gridcast.features.calendar_ma import holidays, is_holiday, is_ramadan


@pytest.fixture
def params():
    return load_params()


def _series(n_hours=24 * 14):
    idx = pd.date_range("2017-05-20", periods=n_hours, freq="h")
    load = pd.Series(np.arange(n_hours, dtype=float), index=idx)
    return pd.DataFrame({"load": load, "temperature": 20.0, "humidity": 50.0, "wind_speed": 1.0})


def test_lags_use_only_data_at_least_24h_old(params):
    g = _series()
    f = build_series_features(g, params)
    t = g.index[200]
    assert f.at[t, "load_lag_24"] == g["load"].iloc[200 - 24]
    assert f.at[t, "load_lag_168"] == g["load"].iloc[200 - 168]
    # rolling mean of the 24 values ending at t-24 (positions 153..176)
    assert f.at[t, "load_roll24_lag24"] == pytest.approx(g["load"].iloc[200 - 47:200 - 23].mean())


def test_no_feature_peeks_into_the_forecast_day(params):
    """Changing every load of day D+1 must not change any feature of day D+1."""
    g = _series()
    day = g.index.normalize() == pd.Timestamp("2017-05-31")
    g2 = g.copy()
    g2.loc[day, "load"] += 1000
    cols = [c for c in feature_columns(params) if c.startswith("load_")]
    f1, f2 = build_series_features(g, params), build_series_features(g2, params)
    pd.testing.assert_frame_equal(f1.loc[day, cols], f2.loc[day, cols])


def test_lags_below_24h_are_rejected(params):
    bad = {**params, "features": {**params["features"], "lags_hours": [1, 24]}}
    with pytest.raises(ValueError):
        build_series_features(_series(), bad)


def test_calendar_flags():
    idx = pd.DatetimeIndex(["2017-01-11 10:00", "2017-06-01 10:00", "2017-06-26 10:00", "2023-03-23 00:00",
                            "2024-01-14 08:00", "2023-01-14 08:00"])
    assert is_holiday(idx).tolist() == [1, 0, 1, 0, 1, 0]
    assert is_ramadan(idx).tolist() == [0, 1, 0, 1, 0, 0]
    assert len(holidays([2017])) >= 15
