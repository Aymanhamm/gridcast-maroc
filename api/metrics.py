"""Prometheus metrics (one registry per app instance)."""

from __future__ import annotations

import json
import threading
from collections import deque
from pathlib import Path

import numpy as np
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram


class ApiMetrics:
    def __init__(self, window: int):
        self.registry = CollectorRegistry()
        self.requests = Counter("gridcast_requests_total", "HTTP requests", ["endpoint", "status"],
                                registry=self.registry)
        self.latency = Histogram("gridcast_request_latency_seconds", "Request latency", ["endpoint"],
                                 buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
                                 registry=self.registry)
        self.forecast_p95 = Gauge("gridcast_forecast_latency_p95_seconds",
                                  "p95 latency of /forecast over the last requests", registry=self.registry)
        self.forecasts = Counter("gridcast_forecasts_total", "Forecasts served", ["series_id"],
                                 registry=self.registry)
        self.rolling_mape = Gauge("gridcast_rolling_mape_percent", "Rolling production MAPE of the champion",
                                  ["series_id"], registry=self.registry)
        self.model_version = Gauge("gridcast_model_version", "Champion version served", ["series_id"],
                                   registry=self.registry)
        self.ready = Gauge("gridcast_models_ready", "1 when all champions are loaded", registry=self.registry)
        self._window: deque[float] = deque(maxlen=window)
        self._lock = threading.Lock()

    def observe_forecast(self, seconds: float) -> None:
        with self._lock:
            self._window.append(seconds)
            self.forecast_p95.set(float(np.percentile(list(self._window), 95)))

    def refresh(self, store, drift_report: Path | None) -> None:
        """Values read at scrape time: readiness, model versions, rolling MAPE from the drift report."""
        self.ready.set(1 if store.ready else 0)
        for sid, lm in store.models.items():
            self.model_version.labels(series_id=sid).set(float(lm.version))
        if drift_report and drift_report.exists():
            try:
                rep = json.loads(drift_report.read_text(encoding="utf-8"))
                for sid, r in rep.get("series", {}).items():
                    if r.get("rolling_mape") is not None:
                        self.rolling_mape.labels(series_id=sid).set(r["rolling_mape"])
            except (OSError, ValueError):
                pass
