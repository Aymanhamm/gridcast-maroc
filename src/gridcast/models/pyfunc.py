"""MLflow pyfunc wrapper: one artefact type for every servable model."""

from __future__ import annotations

import mlflow.pyfunc
import pandas as pd


class GridcastPyfunc(mlflow.pyfunc.PythonModel):
    def __init__(self, estimator, feature_columns: list[str], series_id: str, model_name: str, unit: str):
        self.estimator = estimator
        self.feature_columns = feature_columns
        self.series_id = series_id
        self.model_name = model_name
        self.unit = unit

    def predict(self, context, model_input: pd.DataFrame, params=None):
        return self.estimator.predict(model_input[self.feature_columns])
