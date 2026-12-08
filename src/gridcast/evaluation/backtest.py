"""Monthly walk-forward backtesting: train on months 1..k, test on month k+1. Never a random split."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Fold:
    label: str                 # test month, e.g. "2017-07"
    train_idx: np.ndarray      # positional indices
    test_idx: np.ndarray


def monthly_folds(timestamps: pd.Series, min_train_months: int, max_folds: int | None = None,
                  min_test_days: int = 1) -> list[Fold]:
    ts = pd.to_datetime(pd.Series(timestamps)).reset_index(drop=True)
    period = ts.dt.to_period("M")
    months = sorted(period.unique())
    folds: list[Fold] = []
    for k in range(min_train_months, len(months)):
        test_mask = (period == months[k]).to_numpy()
        n_days = ts[test_mask].dt.normalize().nunique()
        if n_days < min_test_days:
            continue
        train_mask = (period < months[k]).to_numpy()
        folds.append(Fold(str(months[k]), np.flatnonzero(train_mask), np.flatnonzero(test_mask)))
    if max_folds:
        folds = folds[-max_folds:]
    return folds
