import numpy as np
import pandas as pd
import pytest

from gridcast.evaluation.backtest import monthly_folds
from gridcast.evaluation.metrics import daily_peak_errors, mape, rmse


def test_mape_and_rmse():
    assert mape([100, 200], [110, 180]) == pytest.approx(10.0)
    assert rmse([0, 0], [3, 4]) == pytest.approx(np.sqrt(12.5))


def test_daily_peak_errors():
    ts = pd.date_range("2023-01-01", periods=24, freq="h")
    y = np.ones(24) * 10
    y[18] = 100
    p = np.ones(24) * 10
    p[19] = 90
    peak_mape, shift = daily_peak_errors(ts, y, p)
    assert peak_mape == pytest.approx(10.0)
    assert shift == 1


def test_monthly_folds_are_walk_forward():
    ts = pd.Series(pd.date_range("2017-01-01", "2017-12-31 23:00", freq="h"))
    folds = monthly_folds(ts, min_train_months=3)
    assert [f.label for f in folds][0] == "2017-04"
    assert len(folds) == 9
    for f in folds:
        assert ts.iloc[f.train_idx].max() < ts.iloc[f.test_idx].min()  # never train on the future
        assert ts.iloc[f.test_idx].dt.to_period("M").nunique() == 1
    # expanding window
    assert len(folds[1].train_idx) > len(folds[0].train_idx)
    assert len(monthly_folds(ts, 3, max_folds=4)) == 4


def test_short_test_month_is_skipped():
    ts = pd.Series(pd.date_range("2017-01-01", "2017-05-10 23:00", freq="h"))
    assert [f.label for f in monthly_folds(ts, 3, min_test_days=20)] == ["2017-04"]
