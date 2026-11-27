"""HTTP calls from Streamlit to the model service. No database and no model."""

from __future__ import annotations

import os

import requests

API_URL = os.getenv("API_URL", "http://api:8000")


def predict(features: list[dict], source: str = "webapp") -> requests.Response:
    return requests.post(
        f"{API_URL}/predict",
        json={"source": source, "features": features},
        timeout=60,
    )


def past_predictions(start: str, end: str, source: str, limit: int = 500) -> requests.Response:
    return requests.get(
        f"{API_URL}/past-predictions",
        params={"start": start, "end": end, "source": source, "limit": limit},
        timeout=60,
    )
