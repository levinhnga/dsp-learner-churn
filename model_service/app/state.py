"""Load the champion model once, and swap it when /reload-model is called."""

from __future__ import annotations

import os
import threading

import joblib


class ModelState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.model = None
        self.version: str | None = None

    def current(self):
        with self._lock:
            return self.model, self.version

    def load(self) -> str:
        source = os.getenv("MODEL_SOURCE", "file")
        if source == "mlflow":
            model, version = _load_mlflow()
        else:
            model, version = _load_file()
        with self._lock:
            self.model = model
            self.version = version
        return version


def _load_file():
    path = os.environ["MODEL_PATH"]
    bundle = joblib.load(path)
    if isinstance(bundle, dict):
        return bundle["model"], str(bundle.get("version", "file"))
    return bundle, os.getenv("MODEL_VERSION", "file")


def _load_mlflow():
    import mlflow
    from mlflow.tracking import MlflowClient

    tracking_uri = os.environ["MLFLOW_TRACKING_URI"]
    model_name = os.getenv("MODEL_NAME", "LearnerChurn")
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    registered = client.get_model_version_by_alias(model_name, "champion")
    model = mlflow.sklearn.load_model(f"models:/{model_name}@champion")
    return model, str(registered.version)
