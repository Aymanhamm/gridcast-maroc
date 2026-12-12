"""GridCast Maroc forecasting API.

GET /forecast?city=&zone=&date=   24 hourly values for `date` (D+1), with the model version  [X-API-Key]
GET /models                       champion model and forecastable dates of every series      [X-API-Key]
GET /health                       liveness
GET /ready                        readiness: 503 until the champions are loaded from the registry
GET /metrics                      Prometheus metrics
Run: uvicorn api.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import os
import socket
import threading
import time
from pathlib import Path
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

import gridcast
from api.metrics import ApiMetrics
from api.schemas import ForecastPoint, ForecastResponse, Health, ModelInfo, ModelsResponse, Peak, Ready, SeriesModels
from api.security import rate_limit_key, require_api_key
from api.settings import Settings
from gridcast.config import load_params, project_path
from gridcast.serving.inference import (HistoryStore, InsufficientHistory, ModelStore, UnknownSeries,
                                        WeatherUnavailable, date_range, forecast_day, next_day,
                                        resolve_series)

log = logging.getLogger("gridcast.api")


def _model_info(lm) -> ModelInfo:
    return ModelInfo(name=lm.name, version=lm.version, alias=lm.alias, model_type=lm.model_type,
                     backtest_mape=lm.backtest_mape, train_end=lm.train_end)


def create_app(settings: Settings | None = None, store: ModelStore | None = None,
               history: HistoryStore | None = None, fetch_forecast=None) -> FastAPI:
    settings = settings or Settings()
    params = load_params()
    alias = settings.model_alias or params["serving"]["model_alias"]
    store = store or ModelStore(params=params, alias=alias)
    history = history or HistoryStore(settings.history_path or project_path(params["serving"]["history_file"]),
                                      project_path(params["serving"]["history_fallback"]))
    drift_path = project_path(settings.drift_report_path or params["drift"]["report_file"])
    metrics = ApiMetrics(params["serving"]["latency_window"])

    def _load_models() -> None:
        if settings.simulate_broken:
            log.error("GRIDCAST_SIMULATE_BROKEN=true: models are never loaded (readiness demo)")
            return
        if settings.mlflow_tracking_uri:
            os.environ["MLFLOW_TRACKING_URI"] = settings.mlflow_tracking_uri
        elif not os.environ.get("MLFLOW_TRACKING_URI"):
            os.environ["MLFLOW_TRACKING_URI"] = params["mlflow"]["tracking_uri"]
        store.load_all()
        _warm_up()

    warmed = threading.Event()   # /ready also waits for the warm-up
    if not settings.load_models_on_startup:
        warmed.set()

    def _warm_up() -> None:
        """One forecast per series on the last stored day (no network): the first requests of a new pod
        took 1-5 s (parquet read, first predict). /ready turns 200 only after this, so during a rolling update
        the Service sends traffic to warm pods only."""
        t0 = time.perf_counter()
        for sid in store.models:
            try:
                # last complete stored day (the last timestamp may be a lone 00:00); never any network call
                last = history.series(sid)["load"].dropna().index.max() - pd.Timedelta(hours=23)
                forecast_day(store, history, params, sid, last.date(), _no_network)
            except Exception as exc:  # noqa: BLE001 - a series without stored weather is fine
                log.warning("warm-up %s: %s", sid, exc)
        warmed.set()
        log.info("Warm-up done in %.1f s", time.perf_counter() - t0)

    def _no_network(*_a, **_k):
        raise RuntimeError("warm-up uses stored weather only")

    def is_ready() -> bool:
        return store.ready and warmed.is_set()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.load_models_on_startup:
            # in a thread: /health answers at once, /ready stays 503 until the models are loaded
            threading.Thread(target=_load_models, name="model-loader", daemon=True).start()
        yield

    app = FastAPI(title="GridCast Maroc API", version=gridcast.__version__, lifespan=lifespan,
                  description="Prévision de la charge électrique horaire à J+1 pour 7 séries marocaines.")
    app.state.settings, app.state.store, app.state.history, app.state.metrics = settings, store, history, metrics
    app.state.key_hashes = settings.key_hashes()
    if not app.state.key_hashes:
        log.warning("No API key configured (GRIDCAST_API_KEY_HASHES): every protected call will be refused")

    limiter = Limiter(key_func=rate_limit_key, storage_uri="memory://")
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    if settings.cors_list():
        app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list(), allow_methods=["GET"],
                           allow_headers=["X-API-Key", "Content-Type"], expose_headers=["X-Served-By"])

    hostname = socket.gethostname()   # pod name in Kubernetes
    drain_file = Path(settings.drain_file)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unmatched")
        elapsed = time.perf_counter() - start
        metrics.requests.labels(endpoint=endpoint, status=str(response.status_code)).inc()
        metrics.latency.labels(endpoint=endpoint).observe(elapsed)
        if endpoint == "/forecast" and response.status_code == 200:
            metrics.observe_forecast(elapsed)
        response.headers["X-Gridcast-Image"] = settings.image_tag   # which release answered (rolling update demo)
        response.headers["X-Served-By"] = hostname
        if drain_file.exists():
            # pod stopping (Kubernetes preStop): close keep-alive connections after this response, so clients
            # reconnect to another pod instead of reusing a connection the server is about to close
            response.headers["Connection"] = "close"
        return response

    limit = lambda: settings.rate_limit  # noqa: E731 - read at request time

    @app.get("/health", response_model=Health, tags=["ops"])
    def health() -> Health:
        return Health(version=gridcast.__version__, image=settings.image_tag, pod=hostname)

    @app.get("/ready", response_model=Ready, tags=["ops"], responses={503: {"model": Ready}})
    def ready():
        body = Ready(ready=is_ready(), loaded=len(store.models), expected=len(params["series"]),
                     errors=store.errors)
        return JSONResponse(body.model_dump(), status_code=200 if is_ready() else 503)

    @app.get("/metrics", tags=["ops"], include_in_schema=False)
    def prometheus_metrics() -> Response:
        metrics.refresh(store, drift_path)
        return Response(generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST)

    @app.get("/models", response_model=ModelsResponse, tags=["forecast"])
    @limiter.limit(limit)
    def models(request: Request, _key: str = Depends(require_api_key)) -> ModelsResponse:
        rows = []
        for sid, cfg in params["series"].items():
            lm = store.models.get(sid)
            try:
                span = date_range(history.series(sid), params)
            except Exception:   # noqa: BLE001 - a missing history must not hide the model list
                span = None
            rows.append(SeriesModels(series_id=sid, city=cfg["city"], zone=cfg["zone"], unit=cfg["unit"],
                                     loaded=lm is not None, model=_model_info(lm) if lm else None,
                                     error=store.errors.get(sid),
                                     first_date=span[0] if span else None, last_date=span[1] if span else None))
        return ModelsResponse(alias=store.alias, loaded_at=store.loaded_at, ready=is_ready(), series=rows)

    @app.get("/forecast", response_model=ForecastResponse, tags=["forecast"],
             responses={401: {}, 404: {}, 422: {}, 429: {}, 503: {}})
    @limiter.limit(limit)
    def forecast(request: Request,
                 city: str = Query(..., examples=["laayoune"], description="tetouan, laayoune, boujdour, "
                                   "foum-el-oued, marrakech"),
                 zone: str | None = Query(None, examples=["quads"], description="Tetouan: quads, smir, boussafou"),
                 date: date | None = Query(None, description="Day to forecast, YYYY-MM-DD. Default: the day after "
                                           "the last observed load (D+1)", examples=["2024-05-20"]),
                 _key: str = Depends(require_api_key)) -> ForecastResponse:
        try:
            sid = resolve_series(params, city, zone)
        except UnknownSeries as exc:
            raise HTTPException(404, str(exc)) from exc
        if sid not in store.models:
            raise HTTPException(503, f"model for {sid} not loaded yet")
        if date is None:
            date = next_day(history.series(sid))
        try:
            out = forecast_day(store, history, params, sid, date, fetch_forecast)
        except InsufficientHistory as exc:
            raise HTTPException(422, str(exc)) from exc
        except WeatherUnavailable as exc:
            raise HTTPException(503, str(exc)) from exc
        cfg, lm = params["series"][sid], store.models[sid]
        points = [ForecastPoint(timestamp=ts, hour=ts.hour, value=round(v, 3))
                  for ts, v in zip(out["timestamps"], out["values"])]
        top = max(points, key=lambda p: p.value)
        metrics.forecasts.labels(series_id=sid).inc()
        return ForecastResponse(series_id=sid, city=cfg["city"], zone=cfg["zone"], unit=cfg["unit"], date=date,
                                model=_model_info(lm), weather_source=out["weather_source"], forecast=points,
                                peak=Peak(timestamp=top.timestamp, hour=top.hour, value=top.value),
                                generated_at=datetime.now(timezone.utc))

    return app


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = create_app() if os.environ.get("GRIDCAST_NO_DEFAULT_APP") != "1" else None
