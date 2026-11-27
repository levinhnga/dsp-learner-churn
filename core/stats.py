"""Aggregate ingestion error counts for the database and Grafana."""

from __future__ import annotations


def aggregate_error_counts(rows: list[dict]) -> list[dict]:
    """Sum counts that share a category and error type."""
    totals: dict[tuple[str, str], int] = {}
    for row in rows:
        key = (str(row["category"]), str(row["error_type"]))
        totals[key] = totals.get(key, 0) + int(row["count"])
    return [
        {"category": category, "error_type": error_type, "count": count}
        for (category, error_type), count in sorted(totals.items())
    ]
