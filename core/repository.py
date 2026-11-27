"""SQL used by Airflow's PostgresHook. Placeholders are psycopg2 ``%s``."""

from __future__ import annotations

import os


def connect():
    """Open a psycopg2 connection from DATABASE_URL."""
    import psycopg2

    url = os.environ["DATABASE_URL"]
    url = url.replace("postgresql+psycopg2://", "postgresql://")
    url = url.replace("postgresql+psycopg://", "postgresql://")
    return psycopg2.connect(url)


def insert_ingestion(connection, summary: dict) -> int:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO ingestion_runs (
                file_name, total_rows, valid_rows, invalid_rows, invalid_ratio,
                criticality, schema_failure, report_filename
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                summary["file_name"],
                summary["total_rows"],
                summary["valid_rows"],
                summary["invalid_rows"],
                summary["invalid_ratio"],
                summary["criticality"],
                summary["schema_failure"],
                summary.get("report_filename"),
            ),
        )
        ingestion_id = int(cursor.fetchone()[0])
        for row in summary.get("error_counts", []):
            cursor.execute(
                """
                INSERT INTO ingestion_error_counts (
                    ingestion_id, category, error_type, error_count
                )
                VALUES (%s, %s, %s, %s)
                """,
                (ingestion_id, row["category"], row["error_type"], row["count"]),
            )
    connection.commit()
    return ingestion_id


def processed_file_names(connection) -> set[str]:
    with connection.cursor() as cursor:
        cursor.execute("SELECT file_name FROM processed_files")
        return {row[0] for row in cursor.fetchall()}


def mark_processed(connection, file_names: list[str]) -> None:
    with connection.cursor() as cursor:
        for name in file_names:
            cursor.execute(
                """
                INSERT INTO processed_files (file_name)
                VALUES (%s)
                ON CONFLICT (file_name) DO NOTHING
                """,
                (name,),
            )
    connection.commit()


def insert_training_stats(
    connection,
    model_version: str,
    stats: list[dict],
    baseline: bool = False,
) -> None:
    with connection.cursor() as cursor:
        for row in stats:
            cursor.execute(
                """
                INSERT INTO training_feature_stats (
                    model_version, is_baseline, feature_name, stat_name, stat_value
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    model_version,
                    baseline,
                    row["feature_name"],
                    row["stat_name"],
                    row["stat_value"],
                ),
            )
    connection.commit()


def promote_baseline(connection, model_version: str) -> None:
    with connection.cursor() as cursor:
        cursor.execute("UPDATE training_feature_stats SET is_baseline = FALSE WHERE is_baseline")
        cursor.execute(
            """
            UPDATE training_feature_stats
            SET is_baseline = TRUE
            WHERE model_version = %s
            """,
            (model_version,),
        )
    connection.commit()


def baseline_admission_grade(connection) -> tuple[float | None, float | None]:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                MAX(CASE WHEN stat_name = 'mean' THEN stat_value END),
                MAX(CASE WHEN stat_name = 'std' THEN stat_value END)
            FROM training_feature_stats
            WHERE is_baseline AND feature_name = 'admission_grade'
            """
        )
        row = cursor.fetchone()
    if row is None:
        return None, None
    mean, std = row
    return _float_or_none(mean), _float_or_none(std)


def serving_admission_mean(connection) -> float | None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT AVG(admission_grade)
            FROM predictions
            WHERE predicted_at > NOW() - INTERVAL '1 hour'
            """
        )
        row = cursor.fetchone()
    if row is None:
        return None
    return _float_or_none(row[0])


def _float_or_none(value) -> float | None:
    if value is None:
        return None
    return float(value)
