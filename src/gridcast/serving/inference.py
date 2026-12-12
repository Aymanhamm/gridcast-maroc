"""Day-ahead inference: build the 24 feature rows of a target day and predict them.

The load of the target day is never read (it is unknown at forecast time): it is blanked
before the features are computed, so only lags >= 24 h are available, exactly as in training.
Weather of the target day: stored observations/archive when the history has them (replay of
the historical datasets), otherwise Open-Meteo: the forecast API for recent and future days, the archive
API for older days (e.g. D+1 of a dataset that ended years ago).
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from gridcast.features.build import TARGET, WEATHER, build_series_features, feature_columns

log = logging.getLogger(__name__)


class UnknownSeries(KeyError):
    def __str__(self) -> str:  # KeyError would repr() the message
        return str(self.args[0]) if self.args else ""


class InsufficientHistory(ValueError):
    pass


class WeatherUnavailable(RuntimeError):
    pass


def resolve_series(params: dict, city: str, zone: str | None) -> str:
    """Map (city, zone) to a series id; zone may be omitted for single-zone cities."""
    city = city.strip().lower()
    zone = zone.strip().lower() if zone else None
    matches = [sid for sid, c in params["series"].items() if c["city"] == city]
    if not matches:
        raise UnknownSeries(f"unknown city '{city}'")
    if zone is None:
        if len(matches) == 1:
            return matches[0]
        zones = sorted(params["series"][s]["zone"] for s in matches)
        raise UnknownSeries(f"city '{city}' has several zones, pass zone= one of {zones}")
    for sid in matches:
        if params["series"][sid]["zone"] == zone:
            return sid
    raise UnknownSeries(f"unknown zone '{zone}' for city '{city}'")


class HistoryStore:
    """Hourly load + weather history, reloaded when the parquet file changes (simulator appends).

    `path` may be followed by fallbacks: the first existing file is used, re-checked at every access, so the
    API switches to the live store as soon as the simulator creates it (and back when it is reset).
    """

    def __init__(self, path: str | Path, *fallbacks: str | Path):
        self.paths = [Path(p) for p in (path, *fallbacks)]
        self.path = self.paths[0]
        self._key: tuple | None = None
        self._df: pd.DataFrame | None = None
        self._series: dict[str, pd.DataFrame] = {}     # per-series frames, cleared when the file changes
        self._lock = threading.Lock()

    def _refresh(self) -> pd.DataFrame:  # caller holds the lock
        path = next((p for p in self.paths if p.exists()), self.paths[-1])
        key = (path, path.stat().st_mtime)
        if self._df is None or key != self._key:
            self._df = pd.read_parquet(path)
            self._series = {}
            self._key, self.path = key, path
            log.info("History loaded from %s (%d rows)", path, len(self._df))
        return self._df

    def frame(self) -> pd.DataFrame:
        with self._lock:
            return self._refresh()

    def series(self, sid: str) -> pd.DataFrame:
        """One series indexed by timestamp, cached until the file changes (callers must not modify it)."""
        with self._lock:
            df = self._refresh()
            if sid not in self._series:
                self._series[sid] = df[df.series_id == sid].set_index("timestamp").sort_index()
            return self._series[sid]


def next_day(hist: pd.DataFrame) -> date:
    """D+1: the day after the last complete day of observed load (tomorrow in production, the replay's
    tomorrow in the simulator). If the last day is incomplete, it is that day."""
    last = hist[TARGET].dropna().index.max()
    return (last + pd.to_timedelta(1, unit="h")).date()


def date_range(hist: pd.DataFrame, params: dict) -> tuple[date, date] | None:
    """Days the API can forecast: the first day with `history_days` of load before it, up to D+1.
    In production the upper bound moves forward every day, as new measurements arrive."""
    load = hist[TARGET].dropna()
    if load.empty:
        return None
    first = (load.index.min() + pd.to_timedelta(int(params["serving"]["history_days"]), unit="D")).ceil("D")
    return first.date(), next_day(hist)


def check_history_span(hist: pd.DataFrame, target: date, params: dict) -> None:
    """Cheap check before any weather call: the stored load must cover the days before `target`."""
    days = int(params["serving"]["history_days"])
    load = hist[TARGET].dropna()
    t0 = pd.Timestamp(target)
    if load.empty or load.index.min() > t0 - pd.to_timedelta(days, unit="D") or load.index.max() < t0 - pd.to_timedelta(1, unit="h"):
        span = "empty" if load.empty else f"{load.index.min():%Y-%m-%d} .. {load.index.max():%Y-%m-%d %H:%M}"
        raise InsufficientHistory(f"load history ({span}) does not cover the {days} days before {target}")


def target_weather(hist: pd.DataFrame, target: date, lat: float, lon: float, params: dict,
                   fetch_forecast=None, fetch_archive=None, today: date | None = None) -> tuple[pd.DataFrame, str]:
    """Weather for the 24 hours of `target` and its source."""
    idx = pd.date_range(pd.Timestamp(target), periods=24, freq="h")
    stored = hist.reindex(idx)[WEATHER]
    if not stored.isna().any().any():
        return stored, "history"
    today = today or date.today()
    if (today - target).days > params["open_meteo"]["forecast_max_past_days"]:
        if fetch_archive is None:
            from gridcast.data.weather import fetch_archive
        fetch, source = fetch_archive, "open-meteo-archive"
    else:
        if fetch_forecast is None:
            from gridcast.data.weather import fetch_forecast
        fetch, source = fetch_forecast, "open-meteo-forecast"
    try:
        wf = fetch(lat, lon, target.isoformat(), target.isoformat(), params).set_index("timestamp")
        wf = wf.reindex(idx)[WEATHER]
    except Exception as exc:  # noqa: BLE001
        raise WeatherUnavailable(f"no weather for {target}: {exc}") from exc
    if wf.isna().any().any():
        raise WeatherUnavailable(f"incomplete Open-Meteo weather ({source}) for {target}")
    return wf, source


def build_day_features(hist: pd.DataFrame, target: date, weather: pd.DataFrame, params: dict) -> pd.DataFrame:
    """24 feature rows for `target`, using only data available at the end of the previous day."""
    days = params["serving"]["history_days"]
    start = pd.Timestamp(target) - pd.to_timedelta(int(days), unit="D")
    idx = pd.date_range(start, periods=(int(days) + 1) * 24, freq="h")
    g = hist.reindex(idx)[[TARGET, *WEATHER]].copy()
    day = g.index >= pd.Timestamp(target)
    g.loc[day, TARGET] = float("nan")                 # never use the actual load of the forecast day
    g.loc[day, WEATHER] = weather.to_numpy()
    feats = build_series_features(g, params).loc[day, feature_columns(params)]
    missing = feats.columns[feats.isna().any()].tolist()
    if missing:
        raise InsufficientHistory(
            f"not enough load history before {target} (missing: {', '.join(missing)}); "
            f"need {days} complete days")
    return feats


@dataclass
class LoadedModel:
    series_id: str
    model: object
    name: str
    version: str
    alias: str
    model_type: str
    backtest_mape: float | None
    train_end: str | None


@dataclass
class ModelStore:
    """Champion models loaded from the MLflow Model Registry."""

    params: dict
    alias: str = "champion"
    models: dict[str, LoadedModel] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    loading: bool = False
    loaded_at: str | None = None

    @property
    def ready(self) -> bool:
        if self.loading or self.loaded_at is None:
            return False
        if self.params["serving"]["require_all_models"]:
            return set(self.models) == set(self.params["series"])
        return bool(self.models)

    def load_all(self) -> None:
        import mlflow.pyfunc
        from mlflow.tracking import MlflowClient

        from gridcast.registry.client import model_name

        self.loading = True
        client = MlflowClient()
        models, errors = {}, {}
        for sid in self.params["series"]:
            name = model_name(self.params, sid)
            try:
                mv = client.get_model_version_by_alias(name, self.alias)
                model = mlflow.pyfunc.load_model(f"models:/{name}@{self.alias}")
                mape = mv.tags.get("mape")
                models[sid] = LoadedModel(sid, model, name, str(mv.version), self.alias, mv.tags.get("model", "?"),
                                          float(mape) if mape else None, mv.tags.get("train_end"))
                log.info("Loaded %s@%s (v%s)", name, self.alias, mv.version)
            except Exception as exc:  # noqa: BLE001 - reported by /ready and /models
                errors[sid] = f"{type(exc).__name__}: {exc}"
                log.error("Could not load %s@%s: %s", name, self.alias, exc)
        self.models, self.errors = models, errors
        self.loaded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.loading = False


def forecast_day(store: ModelStore, history: HistoryStore, params: dict, sid: str, target: date,
                 fetch_forecast=None) -> dict:
    lm = store.models[sid]
    cfg = params["series"][sid]
    hist = history.series(sid)
    check_history_span(hist, target, params)
    # an injected fetcher (tests, warm-up without network) replaces both Open-Meteo endpoints
    weather, source = target_weather(hist, target, cfg["lat"], cfg["lon"], params, fetch_forecast, fetch_forecast)
    X = build_day_features(hist, target, weather, params)
    pred = [float(v) for v in lm.model.predict(X)]
    return {"timestamps": list(X.index), "values": pred, "weather_source": source}
