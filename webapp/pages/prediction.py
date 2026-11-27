"""Single and batch predictions. Rows are sent as JSON, not as a file path."""

from __future__ import annotations

import math

import pandas as pd
import requests
import streamlit as st

from core.constants import (
    CATEGORICAL_VALUES,
    FLOAT_FEATURES,
    INTEGER_FEATURES,
    LABEL,
    LEARNER_ID,
)
from webapp.api_client import predict

st.title("Prediction")
st.caption(
    "The form scores one learner. A CSV scores a batch. "
    "The predict button sends JSON to the API."
)

uploaded = st.file_uploader("Batch CSV (no label required)", type=["csv"])

_INTEGER_LIMITS = {
    "age_at_enrollment": (17, 70, 20),
    "sem1_approved": (0, 30, 5),
    "sem2_approved": (0, 30, 4),
    "sem2_enrolled": (0, 30, 6),
}
_FLOAT_LIMITS = {
    "admission_grade": (0.0, 200.0, 130.0),
    "sem1_grade": (0.0, 20.0, 12.0),
    "sem2_grade": (0.0, 20.0, 12.0),
}

with st.form("single_prediction"):
    st.subheader("Single learner")
    values = {LEARNER_ID: st.text_input("learner_id", value="LRN-0001")}
    left, right = st.columns(2)
    categorical = [name for name in CATEGORICAL_VALUES if name != LABEL]
    for index, name in enumerate(categorical):
        column = left if index % 2 == 0 else right
        values[name] = column.selectbox(name, CATEGORICAL_VALUES[name])
    for name in INTEGER_FEATURES:
        low, high, default = _INTEGER_LIMITS[name]
        values[name] = int(st.number_input(name, min_value=low, max_value=high, value=default))
    for name in FLOAT_FEATURES:
        low, high, default = _FLOAT_LIMITS[name]
        values[name] = float(st.number_input(name, min_value=low, max_value=high, value=default))
    submitted = st.form_submit_button("Predict")


def _records(upload) -> list[dict] | None:
    frame = pd.read_csv(upload)
    if LABEL in frame.columns:
        frame = frame.drop(columns=[LABEL])
    if frame.empty:
        st.error("The CSV has no rows.")
        return None
    required = INTEGER_FEATURES + FLOAT_FEATURES
    missing = [column for column in required if column not in frame.columns]
    if missing:
        st.error(f"The CSV is missing columns: {', '.join(missing)}")
        return None
    records = []
    for row in frame.to_dict(orient="records"):
        clean = {}
        for key, value in row.items():
            if value is None or (isinstance(value, float) and math.isnan(value)):
                clean[key] = None
            elif hasattr(value, "item"):
                clean[key] = value.item()
            else:
                clean[key] = value
        records.append(clean)
    return records


def _show_prediction(features: list[dict]) -> None:
    try:
        response = predict(features)
    except requests.RequestException as exc:
        st.error(f"The API is unreachable: {exc}")
        return
    if response.status_code >= 400:
        st.error(f"The API rejected the request ({response.status_code}): {response.text}")
        return
    body = response.json()
    rows = []
    for item in body["predictions"]:
        row = dict(item["features"])
        row["churn_prediction"] = item["churn_prediction"]
        row["churn_probability"] = round(item["churn_probability"], 4)
        row["model_version"] = body["model_version"]
        rows.append(row)
    st.success(f"Model version {body['model_version']} scored {len(rows)} row(s).")
    st.dataframe(pd.DataFrame(rows), use_container_width=True)


if submitted:
    features = _records(uploaded) if uploaded is not None else [values]
    if features:
        _show_prediction(features)
