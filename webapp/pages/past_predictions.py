"""Past predictions, filtered by date and by where the prediction came from."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from webapp.api_client import past_predictions

st.title("Past predictions")
st.caption("Predictions are read from the API. This page does not open the database.")

start_default = date.today() - timedelta(days=7)
selected = st.date_input("Date range", value=(start_default, date.today()))
source = st.selectbox("Prediction source", ["all", "webapp", "scheduled"])

if not isinstance(selected, tuple) or len(selected) != 2:
    st.info("Select a start date and an end date.")
    st.stop()

start, end = selected
if st.button("Load predictions"):
    try:
        response = past_predictions(
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),
            source=source,
        )
    except Exception as exc:
        st.error(f"The API is unreachable: {exc}")
        st.stop()
    if response.status_code >= 400:
        st.error(f"The API rejected the request ({response.status_code}): {response.text}")
        st.stop()
    rows = response.json()["predictions"]
    if not rows:
        st.info("No predictions in this window.")
        st.stop()
    flat = []
    for item in rows:
        row = dict(item["features"])
        row["predicted_at"] = item["predicted_at"]
        row["source"] = item["source"]
        row["model_version"] = item["model_version"]
        row["churn_prediction"] = item["churn_prediction"]
        row["churn_probability"] = round(item["churn_probability"], 4)
        flat.append(row)
    st.dataframe(pd.DataFrame(flat), use_container_width=True)
