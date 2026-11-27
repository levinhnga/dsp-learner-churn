"""Retrain on new good files, promote when F1 and latency allow it, then archive."""

from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import dag, get_current_context, task
from airflow.sdk.exceptions import AirflowSkipException

from core.alerts import send_teams
from core.modeling import (
    fit_model,
    inference_time_ms,
    score_f1,
    significant_drift,
    training_feature_stats,
)
from core.promotion import promotion_decision
from core.registry import (
    champion_version,
    load_champion,
    load_version,
    log_decision,
    register_model,
    set_champion,
)
from core.repository import (
    baseline_admission_grade,
    insert_training_stats,
    promote_baseline,
    serving_admission_mean,
)

GOOD_DIR = Path(os.getenv("GOOD_DATA_DIR", "/opt/airflow/data/good_data"))
ARCHIVED_DIR = Path(os.getenv("ARCHIVED_DATA_DIR", "/opt/airflow/data/archived_data"))


@dag(
    dag_id="training",
    schedule="*/15 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    params={"require_drift": False, "min_files": 5},
    tags=["defense-2"],
)
def training():
    loaded = load_data()
    trained = train_model(loaded)
    saved = save_training_stats(trained)
    decision = evaluate_candidate(trained, saved)
    promoted = promote_to_champion(decision)
    notify_promotion_failed(decision)
    notify_api_reload(promoted)
    archive_data(loaded, promoted)


@task
def load_data() -> dict:
    params = get_current_context()["params"]
    min_files = int(params.get("min_files", 5))
    files = sorted(GOOD_DIR.glob("*.csv"))
    if len(files) < min_files:
        raise AirflowSkipException(
            f"Need at least {min_files} new files in good_data, found {len(files)}"
        )
    if _drift_required(params) and champion_version() is not None and not _drift_detected():
        raise AirflowSkipException("Drift is below the threshold, so retraining waits")
    return {"files": [str(path) for path in files]}


@task
def train_model(loaded: dict) -> dict:
    frames = [pd.read_csv(os.environ["REFERENCE_TRAIN"])]
    frames.extend(pd.read_csv(path) for path in loaded["files"])
    data = pd.concat(frames, ignore_index=True)
    version, run_id = register_model(fit_model(data), run_name="training_dag")
    return {
        "model_version": version,
        "run_id": run_id,
        "stats": training_feature_stats(data),
    }


@task
def save_training_stats(trained: dict) -> str:
    connection = _connection()
    try:
        insert_training_stats(
            connection,
            trained["model_version"],
            trained["stats"],
            baseline=False,
        )
    finally:
        connection.close()
    return trained["model_version"]


@task
def evaluate_candidate(trained: dict, saved_version: str) -> dict:
    if saved_version != trained["model_version"]:
        raise RuntimeError("Training stats were saved for a different model version")
    test = pd.read_csv(os.environ["REFERENCE_TEST"])
    candidate = load_version(trained["model_version"])
    champion_f1 = None
    if champion_version() is not None:
        champion_f1 = score_f1(load_champion(), test)
    decision = promotion_decision(
        candidate_f1=score_f1(candidate, test),
        champion_f1=champion_f1,
        inference_ms=inference_time_ms(candidate, test, rows=10),
        threshold_ms=float(os.getenv("INFERENCE_TIME_THRESHOLD_MS", "500")),
    )
    decision["model_version"] = trained["model_version"]
    decision["run_id"] = trained["run_id"]
    log_decision(trained["run_id"], decision)
    return decision


@task
def promote_to_champion(decision: dict) -> str:
    if not decision["promote"]:
        raise AirflowSkipException(decision["reason"])
    set_champion(decision["model_version"])
    connection = _connection()
    try:
        promote_baseline(connection, decision["model_version"])
    finally:
        connection.close()
    return decision["model_version"]


@task
def notify_promotion_failed(decision: dict) -> None:
    if decision["promote"]:
        raise AirflowSkipException("Candidate was promoted")
    send_teams(
        os.getenv("TEAMS_WEBHOOK_ML"),
        "Model was not promoted",
        decision["reason"],
    )


@task
def notify_api_reload(model_version: str) -> None:
    del model_version
    response = requests.post(
        f"{os.environ['API_URL'].rstrip('/')}/reload-model",
        timeout=120,
    )
    response.raise_for_status()


@task
def archive_data(loaded: dict, model_version: str) -> None:
    del model_version
    ARCHIVED_DIR.mkdir(parents=True, exist_ok=True)
    for name in loaded["files"]:
        source = Path(name)
        if source.exists():
            shutil.move(str(source), str(ARCHIVED_DIR / source.name))


def _connection():
    return PostgresHook(postgres_conn_id="dsp_postgres").get_conn()


def _drift_required(params: dict) -> bool:
    value = params.get("require_drift", False)
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes"}
    return bool(value)


def _drift_detected() -> bool:
    connection = _connection()
    try:
        mean, std = baseline_admission_grade(connection)
        serving = serving_admission_mean(connection)
    finally:
        connection.close()
    return significant_drift(mean, std, serving)


training()
