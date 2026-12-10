import copy
import json

import numpy as np
import pandas as pd
import pytest

from gridcast.config import load_params
from gridcast.features.build import TARGET
from gridcast.serving.inference import next_day
from simulator import replay


@pytest.fixture(scope="module")
def params():
    return load_params()


def _series(start="2017-01-01", end="2017-12-31 23:00", slope_pct=1.5, seed=0):
    """Hourly load reacting by `slope_pct` % per degC above 20 degC."""
    idx = pd.date_range(start, end, freq="h")
    rng = np.random.default_rng(seed)
    temp = 18 + 10 * np.sin((idx.dayofyear - 110) / 365 * 2 * np.pi) + rng.normal(0, 1, len(idx))
    load = 1000 * (1 + slope_pct / 100 * np.clip(temp - 20, 0, None)) * (1 + 0.1 * np.sin(idx.hour / 24 * 2 * np.pi))
    return pd.DataFrame({TARGET: load, "temperature": temp, "humidity": 60.0, "wind_speed": 3.0}, index=idx)


def test_sensitivity_diagnostics_use_only_data_before_the_start(params):
    hot_c = params["simulator"]["heatwave"]["hot_day_c"]
    s = _series(slope_pct=1.5)
    d = replay.sensitivity_diagnostics(s, pd.Timestamp("2017-10-01"), hot_c)
    assert d["hot_days"] > 30 and 0.8 < d["seasonal_pct_per_c"] < 2.5 and 0.5 < d["anomaly_pct_per_c"] < 2.5
    # no temperature effect at all: the day-to-day slope is ~0
    flat = _series(slope_pct=0.0)
    assert abs(replay.sensitivity_diagnostics(flat, pd.Timestamp("2017-10-01"), hot_c)["anomaly_pct_per_c"]) < 0.3
    # not enough hot days before the start
    assert replay.sensitivity_diagnostics(s, pd.Timestamp("2017-02-01"), hot_c)["seasonal_pct_per_c"] is None


def test_heatwave_adds_temperature_and_matching_load():
    s = _series()
    start, end = pd.Timestamp("2017-10-16"), pd.Timestamp("2017-10-21")
    hot = replay.apply_heatwave(s, start, end, delta_c=6.0, pct_per_c=1.5)
    inside = (s.index >= start) & (s.index < end)
    assert np.allclose(hot.temperature[inside], s.temperature[inside] + 6)
    assert np.allclose(hot[TARGET][inside], s[TARGET][inside] * 1.09)
    assert hot[~inside].equals(s[~inside])                     # nothing changes outside the window


def test_live_series_has_no_future_load_but_tomorrows_weather():
    s = _series()
    clock = pd.Timestamp("2017-10-08")
    live = replay.live_series(s, clock, None)
    assert live[TARGET].dropna().index.max() == clock - pd.Timedelta(hours=1)
    tomorrow = live[live.index >= clock]
    assert len(tomorrow) == 24 and tomorrow[TARGET].isna().all() and tomorrow.temperature.notna().all()
    assert next_day(live) == clock.date()                      # the API forecasts the replay's tomorrow


def test_set_cutoff_keeps_the_rest_of_params_yaml():
    text = "train:\n  # comment kept\n  cutoff: {}\n  models_dir: models\n"
    out = replay.set_cutoff_text(text, {"tetouan-quads": "2017-10-08"})
    assert out == 'train:\n  # comment kept\n  cutoff: {tetouan-quads: "2017-10-08"}\n  models_dir: models\n'
    assert replay.set_cutoff_text(out, {}) == text


def test_init_and_steps_with_heatwave(params, tmp_path, monkeypatch):
    p = copy.deepcopy(params)
    p["simulator"]["live_dir"] = str(tmp_path / "live")
    sids = p["simulator"]["series"]
    src = pd.concat([_series(seed=i).rename_axis("timestamp").reset_index().assign(series_id=sid)
                     for i, sid in enumerate(sids)])
    cutoffs = []
    r = replay.Replay(p)
    monkeypatch.setattr(r, "source", lambda: src)
    monkeypatch.setattr(r, "_set_cutoff", cutoffs.append)
    monkeypatch.setattr(replay, "project_path", lambda x: tmp_path / "live" if "live" in str(x) else x)

    r.init("2017-10-01")
    assert cutoffs[-1] == {sid: "2017-10-01" for sid in sids}
    r.step(1, None)
    hw = {"start": "2017-10-16 00:00:00", "end": "2017-10-21 00:00:00", "delta_c": 6.0, "pct_per_c": 3.0}
    info = r.step(2, hw)
    assert info["heatwave_hours"] == 5 * 24 and cutoffs[-1][sids[0]] == "2017-10-22"
    live = pd.read_parquet(tmp_path / "live" / "hourly.parquet")
    q = live[live.series_id == sids[0]].set_index("timestamp")
    orig = src[src.series_id == sids[0]].set_index("timestamp")
    day = pd.Timestamp("2017-10-17 15:00")
    assert q.temperature[day] == pytest.approx(orig.temperature[day] + 6)
    assert q[TARGET][day] == pytest.approx(orig[TARGET][day] * 1.18)       # +3 %/degC x 6 degC
    feats = pd.read_parquet(tmp_path / "live" / "features.parquet")
    assert feats.timestamp.max() == pd.Timestamp("2017-10-21 23:00")    # only observed hours
    # a heatwave cannot rewrite the past
    r2 = replay.Replay(p)
    monkeypatch.setattr(r2, "source", lambda: src)
    monkeypatch.setattr(r2, "_set_cutoff", cutoffs.append)
    st = json.loads(r.state_file.read_text())
    r2.state_file.write_text(json.dumps({**st, "heatwave": None}))
    with pytest.raises(SystemExit):
        r2.step(1, {"start": "2017-10-02 00:00:00", "end": "2017-10-03 00:00:00", "delta_c": 6.0, "pct_per_c": 3.0})
