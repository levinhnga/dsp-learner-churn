"""Turn a dataframe into JSON-safe records for the prediction API."""

from __future__ import annotations

import math

import pandas as pd

from core.constants import HELPER_COLUMNS, LABEL


def prediction_records(frame: pd.DataFrame) -> list[dict]:
    hidden = [column for column in [LABEL, *HELPER_COLUMNS] if column in frame.columns]
    data = frame.drop(columns=hidden)
    records = []
    for row in data.to_dict(orient="records"):
        records.append({key: _json_value(value) for key, value in row.items()})
    return records


def _json_value(value):
    if value is None:
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    return value
