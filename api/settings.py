"""API settings from environment variables (prefix GRIDCAST_). Secrets never live in the code."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GRIDCAST_", env_file=".env", extra="ignore")

    # comma-separated list of `name:sha256hex` (or bare sha256hex) — see scripts/gen_api_key.py
    api_key_hashes: str = ""
    rate_limit: str = "60/minute"
    # comma-separated allowed origins for CORS; empty = no cross-origin access
    cors_origins: str = ""
    # MLflow tracking server holding the Model Registry (falls back to params.yaml > mlflow.tracking_uri)
    mlflow_tracking_uri: str | None = None
    model_alias: str | None = None          # default: params.yaml > serving.model_alias
    history_path: str | None = None         # default: params.yaml > serving.history_file
    drift_report_path: str | None = None    # default: params.yaml > drift.report_file
    load_models_on_startup: bool = True
    # demo of a broken release (Sprint 5): the pod never becomes ready
    simulate_broken: bool = False
    # image tag baked at build time (docker build --build-arg IMAGE_TAG=v2), returned in /health and X-Gridcast-Image
    image_tag: str = "dev"
    # created by the Kubernetes preStop hook: responses then carry `Connection: close` (graceful drain)
    drain_file: str = "/tmp/gridcast-draining"

    def key_hashes(self) -> dict[str, str]:
        """sha256 hex -> key name."""
        out = {}
        for i, item in enumerate(x.strip() for x in self.api_key_hashes.split(",") if x.strip()):
            name, _, h = item.rpartition(":")
            out[h.lower()] = name or f"key{i + 1}"
        return out

    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
