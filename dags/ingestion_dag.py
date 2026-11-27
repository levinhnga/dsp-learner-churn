"""Ingest one raw file per minute: validate, alert, save stats, and split."""

from __future__ import annotations

import os
import random
from datetime import datetime
from io import StringIO
from pathlib import Path

import pandas as pd
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import dag, task
from airflow.sdk.exceptions import AirflowSkipException

from core.alerts import send_teams
from core.criticality import should_alert
from core.repository import insert_ingestion
from core.splitting import split_frame, without_helpers
from core.validation import prepare_validation_frame, validate_frame

RAW_DIR = Path(os.getenv("RAW_DATA_DIR", "/opt/airflow/data/raw_data"))
GOOD_DIR = Path(os.getenv("GOOD_DATA_DIR", "/opt/airflow/data/good_data"))
BAD_DIR = Path(os.getenv("BAD_DATA_DIR", "/opt/airflow/data/bad_data"))
DOCS_DIR = Path(os.getenv("DATA_DOCS_DIR", "/opt/airflow/data_docs"))


@dag(
    dag_id="ingestion",
    schedule="* * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["defense-1"],
)
def ingestion():
    payload = read_data()
    summary = validate_data(payload)
    save_statistics(summary)
    send_alerts(summary)
    split_and_save_data(summary)


@task
def read_data() -> dict:
    files = sorted(RAW_DIR.glob("*.csv"))
    if not files:
        raise AirflowSkipException("raw_data has no CSV files")
    chosen = random.choice(files)
    text = chosen.read_text(encoding="utf-8")
    name = chosen.name
    chosen.unlink()
    return {"file_name": name, "csv_text": text}


@task
def validate_data(payload: dict) -> dict:
    frame = pd.read_csv(StringIO(payload["csv_text"]))
    summary = validate_frame(
        frame,
        DOCS_DIR,
        base_url=os.getenv("DATA_DOCS_BASE_URL", "http://localhost:8080"),
    )
    prepared = prepare_validation_frame(frame)
    summary["file_name"] = payload["file_name"]
    summary["csv_text"] = prepared.to_csv(index=False)
    return summary


@task
def save_statistics(summary: dict) -> None:
    hook = PostgresHook(postgres_conn_id="dsp_postgres")
    connection = hook.get_conn()
    try:
        insert_ingestion(connection, summary)
    finally:
        connection.close()


@task
def send_alerts(summary: dict) -> None:
    level = summary["criticality"]
    if not should_alert(level):
        return
    counts = ", ".join(
        f"{row['error_type']}={row['count']}" for row in summary["error_counts"]
    ) or "none"
    text = (
        f"Criticality: {level}\n\n"
        f"File: {summary['file_name']}\n\n"
        f"Invalid rows: {summary['invalid_rows']} / {summary['total_rows']}\n\n"
        f"Errors: {counts}\n\n"
        f"Report: {summary['report_url']}"
    )
    send_teams(os.getenv("TEAMS_WEBHOOK_DATA_QUALITY"), f"Data quality {level}", text)


@task
def split_and_save_data(summary: dict) -> None:
    frame = pd.read_csv(StringIO(summary["csv_text"]))
    good, bad = split_frame(
        frame,
        summary["invalid_row_ids"],
        summary["schema_failure"],
    )
    stem = Path(summary["file_name"]).stem
    GOOD_DIR.mkdir(parents=True, exist_ok=True)
    BAD_DIR.mkdir(parents=True, exist_ok=True)
    if len(good):
        without_helpers(good).to_csv(GOOD_DIR / f"{stem}.csv", index=False)
    if len(bad):
        without_helpers(bad).to_csv(BAD_DIR / f"{stem}.csv", index=False)


ingestion()
