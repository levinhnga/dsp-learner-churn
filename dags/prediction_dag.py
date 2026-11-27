"""Score newly ingested good files with one API call. Files stay in good_data."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException

from core.records import prediction_records
from core.repository import mark_processed, processed_file_names

GOOD_DIR = Path(os.getenv("GOOD_DATA_DIR", "/opt/airflow/data/good_data"))


@dag(
    dag_id="prediction",
    schedule="*/2 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["defense-1"],
)
def prediction():
    make_predictions(check_for_new_data())


@task
def check_for_new_data() -> list[str]:
    files = sorted(GOOD_DIR.glob("*.csv"))
    hook = PostgresHook(postgres_conn_id="dsp_postgres")
    connection = hook.get_conn()
    try:
        done = processed_file_names(connection)
    finally:
        connection.close()
    fresh = [str(path) for path in files if path.name not in done]
    if not fresh:
        raise AirflowSkipException("No new files in good_data")
    return fresh


@task
def make_predictions(paths: list[str]) -> None:
    frames = [pd.read_csv(path) for path in paths]
    features = prediction_records(pd.concat(frames, ignore_index=True))
    response = requests.post(
        f"{os.environ['API_URL'].rstrip('/')}/predict",
        json={"source": "scheduled", "features": features},
        timeout=120,
    )
    response.raise_for_status()
    hook = PostgresHook(postgres_conn_id="dsp_postgres")
    connection = hook.get_conn()
    try:
        mark_processed(connection, [Path(path).name for path in paths])
    finally:
        connection.close()


prediction()
