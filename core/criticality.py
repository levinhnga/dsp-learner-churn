"""Map validation results to the course criticality levels."""


def invalid_ratio(total_rows: int, invalid_rows: int) -> float:
    if total_rows <= 0:
        return 1.0
    return invalid_rows / total_rows


def criticality(total_rows: int, invalid_rows: int, schema_failure: bool) -> str:
    """Return none, low, medium, or high.

    High means a missing column or more than 50% invalid rows.
    Medium is 10% through 50%. Low is above 0% and below 10%.
    """
    if schema_failure or total_rows <= 0:
        return "high"
    ratio = invalid_rows / total_rows
    if ratio > 0.5:
        return "high"
    if ratio >= 0.1:
        return "medium"
    if ratio > 0:
        return "low"
    return "none"


def should_alert(level: str) -> bool:
    """Teams is notified only for medium and high, to avoid alert fatigue."""
    return level in {"medium", "high"}
