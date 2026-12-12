import os

os.environ.setdefault("GRIDCAST_NO_DEFAULT_APP", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.main import create_app  # noqa: E402
from api.security import hash_key  # noqa: E402
from api.settings import Settings  # noqa: E402
from gridcast.config import load_params  # noqa: E402
from gridcast.serving.inference import HistoryStore, LoadedModel, ModelStore  # noqa: E402

KEY = "test-key-123"
OTHER_KEY = "other-key-456"


class LagModel:
    """Predicts the load of the previous day (feature load_lag_24)."""

    def predict(self, X):
        return X["load_lag_24"].to_numpy()


@pytest.fixture(scope="module")
def params():
    return load_params()


@pytest.fixture
def history(params, tmp_path):
    rows = []
    idx = pd.date_range("2023-01-01", "2023-01-31 23:00", freq="h")
    for sid, cfg in params["series"].items():
        rows.append(pd.DataFrame({"timestamp": idx, "series_id": sid, "city": cfg["city"], "zone": cfg["zone"],
                                  "unit": cfg["unit"], "load": 100 + 20 * np.sin(2 * np.pi * idx.hour / 24),
                                  "temperature": 18.0, "humidity": 60.0, "wind_speed": 3.0}))
    path = tmp_path / "hourly.parquet"
    pd.concat(rows).to_parquet(path, index=False)
    return HistoryStore(path)


def loaded_store(params) -> ModelStore:
    store = ModelStore(params=params, alias="champion")
    for sid in params["series"]:
        store.models[sid] = LoadedModel(sid, LagModel(), f"load-{sid}", "4", "champion", "ridge", 3.2,
                                        "2023-01-20 23:00:00")
    store.loaded_at = "2026-12-08T00:00:00+00:00"
    return store


def make_client(params, history, store=None, **settings):
    cfg = {"api_key_hashes": f"tests:{hash_key(KEY)},other:{hash_key(OTHER_KEY)}", "rate_limit": "100/minute",
           "load_models_on_startup": False, **settings}
    app = create_app(Settings(**cfg), store=store if store is not None else loaded_store(params), history=history,
                     fetch_forecast=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline")))
    return TestClient(app)


def test_health_is_public(params, history):
    r = make_client(params, history).get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_release_tag_and_pod_are_exposed(params, history):
    client = make_client(params, history, image_tag="v2")
    body = client.get("/health").json()
    assert body["image"] == "v2" and body["pod"]
    r = client.get("/models", headers={"X-API-Key": KEY})
    assert r.headers["X-Gridcast-Image"] == "v2" and r.headers["X-Served-By"] == body["pod"]


def test_ready_is_503_until_models_are_loaded(params, history):
    empty = ModelStore(params=params, alias="champion")
    client = make_client(params, history, store=empty)
    r = client.get("/ready")
    assert r.status_code == 503 and r.json()["ready"] is False
    # partially loaded (require_all_models) -> still 503
    partial = loaded_store(params)
    partial.models.pop("marrakech")
    assert make_client(params, history, store=partial).get("/ready").status_code == 503
    assert make_client(params, history).get("/ready").status_code == 200


def test_forecast_returns_24_values_and_model_version(params, history):
    r = make_client(params, history).get("/forecast", params={"city": "tetouan", "zone": "quads",
                                                             "date": "2023-01-25"}, headers={"X-API-Key": KEY})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["series_id"] == "tetouan-quads" and body["unit"] == "kW"
    assert len(body["forecast"]) == 24 and [p["hour"] for p in body["forecast"]] == list(range(24))
    assert body["model"]["version"] == "4" and body["model"]["name"] == "load-tetouan-quads"
    assert body["weather_source"] == "history"
    # LagModel = previous day's load: 100 + 20 sin -> peak at 06:00
    assert body["peak"]["hour"] == 6 and body["peak"]["value"] == pytest.approx(120, abs=1e-6)


def test_forecast_never_uses_the_target_day_load(params, history, tmp_path):
    df = history.frame().copy()
    target = df.timestamp.dt.normalize() == pd.Timestamp("2023-01-25")
    client = make_client(params, history)
    before = client.get("/forecast", params={"city": "laayoune", "date": "2023-01-25"},
                        headers={"X-API-Key": KEY}).json()
    df.loc[target, "load"] = 99999.0
    path = tmp_path / "h2.parquet"
    df.to_parquet(path, index=False)
    after = make_client(params, HistoryStore(path)).get("/forecast", params={"city": "laayoune", "date": "2023-01-25"},
                                                       headers={"X-API-Key": KEY}).json()
    assert [p["value"] for p in before["forecast"]] == [p["value"] for p in after["forecast"]]


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}])
def test_missing_or_invalid_key_is_401(params, history, headers):
    client = make_client(params, history)
    assert client.get("/forecast", params={"city": "laayoune", "date": "2023-01-25"}, headers=headers).status_code == 401
    assert client.get("/models", headers=headers).status_code == 401


def test_rate_limit_per_key(params, history):
    client = make_client(params, history, rate_limit="3/minute")
    codes = [client.get("/models", headers={"X-API-Key": KEY}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    # another key has its own bucket
    assert client.get("/models", headers={"X-API-Key": OTHER_KEY}).status_code == 200


def test_input_errors(params, history):
    client = make_client(params, history)
    h = {"X-API-Key": KEY}
    r = client.get("/forecast", params={"city": "paris", "date": "2023-01-25"}, headers=h)
    assert r.status_code == 404 and r.json()["detail"] == "unknown city 'paris'"
    r = client.get("/forecast", params={"city": "tetouan", "date": "2023-01-25"}, headers=h)
    assert r.status_code == 404 and "zone" in r.json()["detail"]
    assert client.get("/forecast", params={"city": "laayoune", "date": "25/01/2023"}, headers=h).status_code == 422
    # not enough history before the target day
    r = client.get("/forecast", params={"city": "laayoune", "date": "2023-01-03"}, headers=h)
    assert r.status_code == 422 and "history" in r.json()["detail"]
    # far beyond the stored history: 422 before any weather call (not 503)
    r = client.get("/forecast", params={"city": "laayoune", "date": "2030-01-01"}, headers=h)
    assert r.status_code == 422 and "history" in r.json()["detail"]
    # day after the history (real D+1 case), no stored weather and Open-Meteo unreachable
    assert client.get("/forecast", params={"city": "laayoune", "date": "2023-02-01"}, headers=h).status_code == 503


def test_models_lists_every_series(params, history):
    body = make_client(params, history).get("/models", headers={"X-API-Key": KEY}).json()
    assert body["ready"] is True and len(body["series"]) == len(params["series"])
    assert all(s["loaded"] and s["model"]["version"] == "4" for s in body["series"])


def test_models_gives_the_forecastable_dates_and_they_are_exact(params, history):
    """History 2023-01-01 .. 2023-01-31 23:00, history_days = 8: first day 2023-01-09, last 2023-02-01 (D+1)."""
    client = make_client(params, history)
    row = next(s for s in client.get("/models", headers={"X-API-Key": KEY}).json()["series"]
               if s["series_id"] == "laayoune")
    assert (row["first_date"], row["last_date"]) == ("2023-01-09", "2023-02-01")
    h = {"X-API-Key": KEY}
    assert client.get("/forecast", params={"city": "laayoune", "date": "2023-01-09"}, headers=h).status_code == 200
    assert client.get("/forecast", params={"city": "laayoune", "date": "2023-01-08"}, headers=h).status_code == 422


def test_metrics_endpoint(params, history):
    client = make_client(params, history)
    client.get("/forecast", params={"city": "laayoune", "date": "2023-01-25"}, headers={"X-API-Key": KEY})
    text = client.get("/metrics").text
    for name in ("gridcast_requests_total", "gridcast_request_latency_seconds_bucket",
                 "gridcast_forecast_latency_p95_seconds", "gridcast_models_ready 1.0",
                 'gridcast_model_version{series_id="laayoune"} 4.0'):
        assert name in text


def test_cors_restricted_to_configured_origins(params, history):
    client = make_client(params, history, cors_origins="http://localhost:3000")
    ok = client.options("/forecast", headers={"Origin": "http://localhost:3000",
                                              "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in bad.headers


def test_history_series_cache_is_refreshed_when_the_file_changes(history):
    first = history.series("laayoune")
    assert history.series("laayoune") is first            # cached between requests
    df = history.frame().copy()
    df.loc[df.series_id == "laayoune", "load"] += 1.0
    df.to_parquet(history.path)
    os.utime(history.path, (1, 2_000_000_000))            # force a new mtime even on coarse clocks
    again = history.series("laayoune")
    assert again is not first and float(again["load"].iloc[0]) == float(first["load"].iloc[0]) + 1.0


def test_ready_waits_for_the_warm_up_forecasts(params, history):
    import time
    store = loaded_store(params)
    calls = []
    store.load_all = lambda: calls.append("load")          # models already "loaded", no MLflow
    app = create_app(Settings(api_key_hashes=f"tests:{hash_key(KEY)}", load_models_on_startup=True,
                              mlflow_tracking_uri="http://unused"), store=store, history=history,
                     fetch_forecast=lambda *a, **k: calls.append("open-meteo"))
    with TestClient(app) as client:
        for _ in range(100):
            if client.get("/ready").status_code == 200:
                break
            time.sleep(0.05)
        assert client.get("/ready").status_code == 200
        assert calls == ["load"]                            # warm-up used stored weather only (no Open-Meteo)
        # warm-up forecasts are not counted as served forecasts
        assert "gridcast_forecasts_total{" not in client.get("/metrics").text


def test_forecast_date_defaults_to_the_day_after_the_last_observed_load(params, history, tmp_path):
    # simulator layout: the last day carries the weather forecast but no load yet
    df = history.frame().copy()
    df.loc[df.timestamp >= pd.Timestamp("2023-01-31"), "load"] = np.nan
    path = tmp_path / "live.parquet"
    df.to_parquet(path, index=False)
    r = make_client(params, HistoryStore(path)).get("/forecast", params={"city": "laayoune"},
                                                    headers={"X-API-Key": KEY})
    assert r.status_code == 200 and r.json()["date"] == "2023-01-31" and r.json()["weather_source"] == "history"


def test_history_store_falls_back_then_follows_the_live_file(history, tmp_path):
    live = tmp_path / "live" / "hourly.parquet"
    store = HistoryStore(live, history.path)
    assert store.series("laayoune").index.max() == pd.Timestamp("2023-01-31 23:00")   # fallback
    live.parent.mkdir()
    history.frame()[lambda d: d.timestamp < "2023-01-20"].to_parquet(live, index=False)
    assert store.series("laayoune").index.max() == pd.Timestamp("2023-01-19 23:00")   # live store, no restart


def test_draining_pod_closes_keep_alive_connections(params, history, tmp_path):
    drain = tmp_path / "draining"
    client = make_client(params, history, drain_file=str(drain))
    assert client.get("/health").headers.get("connection") != "close"
    drain.touch()                                          # Kubernetes preStop hook
    r = client.get("/models", headers={"X-API-Key": KEY})
    assert r.status_code == 200 and r.headers["connection"] == "close"


def test_target_weather_uses_the_archive_for_old_days_and_the_forecast_for_recent_ones(params):
    from datetime import date

    from gridcast.serving.inference import target_weather

    hist = pd.DataFrame(columns=["temperature", "humidity", "wind_speed"], dtype=float)
    calls = []

    def fake(kind):
        def fetch(lat, lon, start, end, p):
            calls.append(kind)
            ts = pd.date_range(start, periods=24, freq="h")
            return pd.DataFrame({"timestamp": ts, "temperature": 20.0, "humidity": 50.0, "wind_speed": 3.0})
        return fetch

    today = date(2026, 12, 12)
    _, src = target_weather(hist, date(2024, 5, 24), 27.1, -13.2, params, fake("forecast"), fake("archive"), today)
    assert src == "open-meteo-archive" and calls == ["archive"]
    _, src = target_weather(hist, date(2026, 12, 13), 27.1, -13.2, params, fake("forecast"), fake("archive"), today)
    assert src == "open-meteo-forecast" and calls == ["archive", "forecast"]
