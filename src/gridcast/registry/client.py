"""Small helpers around the MLflow Model Registry."""

from __future__ import annotations

from mlflow.entities.model_registry import ModelVersion
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

from gridcast.models.train import setup_mlflow


def get_client(params: dict) -> MlflowClient:
    setup_mlflow(params)
    return MlflowClient()


def model_name(params: dict, series_id: str) -> str:
    return f"{params['registry']['model_name_prefix']}{series_id}"


def version_by_alias(client: MlflowClient, name: str, alias: str) -> ModelVersion | None:
    try:
        return client.get_model_version_by_alias(name, alias)
    except MlflowException:
        return None


def model_uri(params: dict, series_id: str, alias: str) -> str:
    return f"models:/{model_name(params, series_id)}@{alias}"
