"""Two-page Streamlit app. All data goes through the model API."""

from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Learner churn", layout="wide")
pages = Path(__file__).parent / "pages"
navigation = st.navigation(
    [
        st.Page(pages / "prediction.py", title="Prediction", default=True),
        st.Page(pages / "past_predictions.py", title="Past predictions"),
    ]
)
navigation.run()
