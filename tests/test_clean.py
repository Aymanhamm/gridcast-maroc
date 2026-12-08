import numpy as np
import pandas as pd

from gridcast.data.clean import fix_midnight_labels, interpolate_short_gaps, to_hourly


def test_fix_midnight_labels_shifts_same_day_midnight():
    ts = pd.Series(pd.to_datetime(["2023-01-09 23:00", "2023-01-09 23:30", "2023-01-09 00:00",
                                   "2023-01-10 00:30"]))
    fixed = fix_midnight_labels(ts)
    assert fixed.iloc[2] == pd.Timestamp("2023-01-10 00:00")
    assert fixed.is_monotonic_increasing


def test_fix_midnight_labels_keeps_correct_midnight():
    ts = pd.Series(pd.to_datetime(["2023-01-09 23:30", "2023-01-10 00:00", "2023-01-10 00:30"]))
    pd.testing.assert_series_equal(fix_midnight_labels(ts), ts)


def test_interpolate_short_gaps_only_fills_short_runs():
    idx = pd.date_range("2023-01-01", periods=12, freq="h")
    s = pd.Series([1.0, np.nan, np.nan, 4.0, 5.0, np.nan, np.nan, np.nan, np.nan, np.nan, 11.0, 12.0],
                  index=idx)
    out = interpolate_short_gaps(s, max_gap=3)
    assert out.iloc[1] == 2.0 and out.iloc[2] == 3.0
    assert out.iloc[5:10].isna().all()


def test_to_hourly_sums_zones_averages_duplicates_and_drops_zeros():
    idx = pd.to_datetime(["2023-01-01 00:00", "2023-01-01 00:30", "2023-01-01 00:30",
                          "2023-01-01 01:00", "2023-01-01 01:30"])
    frame = pd.DataFrame({"z1": [10.0, 20.0, 40.0, 0.0, 30.0], "z2": [1.0, 1.0, 1.0, 2.0, 2.0]},
                         index=idx)
    s, stats = to_hourly(frame, ["z1", "z2"], zero_as_missing=True, max_gap=3)
    # hour 0: z1 = mean(10, mean(20,40)=30) = 20 ; z2 = 1 -> 21
    assert s.loc["2023-01-01 00:00"] == 21.0
    # hour 1: zero dropped -> z1 = 30 ; z2 = 2 -> 32
    assert s.loc["2023-01-01 01:00"] == 32.0
    assert stats["duplicated_timestamps"] == 1
    assert stats["zero_readings"] == 1
