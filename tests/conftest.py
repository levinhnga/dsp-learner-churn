"""Shared fixtures for core and API tests."""

from __future__ import annotations

import pandas as pd
import pytest


def sample_row(learner_id: str = "LRN-0001", **overrides) -> dict:
    row = {
        "learner_id": learner_id,
        "age_at_enrollment": 20,
        "sem1_approved": 5,
        "sem2_approved": 4,
        "sem2_enrolled": 6,
        "admission_grade": 130.0,
        "sem1_grade": 12.0,
        "sem2_grade": 11.0,
        "gender": "Female",
        "attendance": "Daytime",
        "scholarship": "No",
        "tuition_up_to_date": "Yes",
        "debtor": "No",
        "displaced": "No",
        "Churn": "No",
    }
    row.update(overrides)
    return row


@pytest.fixture
def clean_frame() -> pd.DataFrame:
    rows = []
    for index in range(10):
        churn = "Yes" if index % 2 else "No"
        rows.append(
            sample_row(
                learner_id=f"LRN-{index + 1:04d}",
                age_at_enrollment=18 + index,
                admission_grade=120.0 + index,
                sem2_approved=index % 5,
                sem2_enrolled=6,
                Churn=churn,
                scholarship="Yes" if index % 3 == 0 else "No",
            )
        )
    return pd.DataFrame(rows)
