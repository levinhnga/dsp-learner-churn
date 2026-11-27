"""MLflow registry helpers. Production is the ``champion`` alias, not a stage."""

from __future__ import annotations

import os

from core.constants import MODEL_NAME


def _mlflow():
    import mlflow

    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    return mlflow


def _client():
    from mlflow.tracking import MlflowClient

    mlflow = _mlflow()
    return MlflowClient(tracking_uri=mlflow.get_tracking_uri())


def champion_version() -> str | None:
    try:
        return str(_client().get_model_version_by_alias(MODEL_NAME, "champion").version)
    except Exception:
        return None


def register_model(model, run_name: str = "train") -> tuple[str, str]:
    mlflow = _mlflow()
    with mlflow.start_run(run_name=run_name) as run:
        info = mlflow.sklearn.log_model(
            sk_model=model,
            name="model",
            registered_model_name=MODEL_NAME,
        )
        run_id = run.info.run_id
    return str(info.registered_model_version), run_id


def set_champion(version: str) -> None:
    _client().set_registered_model_alias(MODEL_NAME, "champion", version)


def load_version(version: str):
    return _mlflow().sklearn.load_model(f"models:/{MODEL_NAME}/{version}")


def load_champion():
    return _mlflow().sklearn.load_model(f"models:/{MODEL_NAME}@champion")


def log_decision(run_id: str, decision: dict) -> None:
    mlflow = _mlflow()
    metrics = {
        "candidate_f1": float(decision["candidate_f1"]),
        "inference_time_ms": float(decision["inference_ms"]),
    }
    if decision.get("champion_f1") is not None:
        metrics["champion_f1"] = float(decision["champion_f1"])
    with mlflow.start_run(run_id=run_id):
        mlflow.log_metrics(metrics)
        mlflow.set_tag("promoted", str(bool(decision["promote"])).lower())
        mlflow.set_tag("rejection_reason", decision["reason"])
