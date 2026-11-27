"""Inject configurable data-quality errors into a clean learner frame."""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.constants import LEARNER_ID

ROW_ERROR_TYPES = (
    "null_learner_id",
    "invalid_age",
    "invalid_scholarship",
    "bad_age_type",
    "bad_learner_id_format",
    "duplicate_learner_id",
    "cross_field_progress",
    "outlier_admission_grade",
)
FILE_ERROR_TYPES = ("drop_admission_grade",)
ERROR_TYPES = ROW_ERROR_TYPES + FILE_ERROR_TYPES


def inject_errors(
    frame: pd.DataFrame,
    probabilities: dict[str, float] | None = None,
    seed: int = 0,
) -> pd.DataFrame:
    """Return a copy with each error type applied at its own probability.

    ``drop_admission_grade`` is file-level: one draw decides whether the
    column is removed from the whole frame. Every other type is row-level.
    """
    probabilities = probabilities or {}
    unknown = set(probabilities) - set(ERROR_TYPES)
    if unknown:
        raise ValueError(f"Unknown error types: {sorted(unknown)}")
    rng = np.random.default_rng(seed)
    out = frame.copy()
    if len(out) == 0:
        return out
    original_ids = out[LEARNER_ID].astype(str).tolist() if LEARNER_ID in out.columns else []
    if float(probabilities.get("bad_age_type", 0.0)) > 0 and "age_at_enrollment" in out.columns:
        out["age_at_enrollment"] = out["age_at_enrollment"].astype(object)
    indexes = list(out.index)
    for position, index in enumerate(indexes):
        if _hit(rng, probabilities, "invalid_age"):
            out.at[index, "age_at_enrollment"] = int(rng.choice([-5, 200]))
        if _hit(rng, probabilities, "bad_age_type"):
            out.at[index, "age_at_enrollment"] = "abc"
        if _hit(rng, probabilities, "invalid_scholarship"):
            out.at[index, "scholarship"] = "XYZ"
        if _hit(rng, probabilities, "outlier_admission_grade"):
            out.at[index, "admission_grade"] = 999999
        if _hit(rng, probabilities, "cross_field_progress"):
            _break_progress(out, index)
        if _hit(rng, probabilities, "null_learner_id"):
            out.at[index, LEARNER_ID] = None
        elif _hit(rng, probabilities, "bad_learner_id_format"):
            out.at[index, LEARNER_ID] = "not-an-id"
        if _hit(rng, probabilities, "duplicate_learner_id") and original_ids:
            donor = 0 if position != 0 else min(1, len(original_ids) - 1)
            out.at[index, LEARNER_ID] = original_ids[donor]
    if _hit(rng, probabilities, "drop_admission_grade") and "admission_grade" in out.columns:
        out = out.drop(columns=["admission_grade"])
    return out


def _hit(rng: np.random.Generator, probabilities: dict[str, float], name: str) -> bool:
    probability = float(probabilities.get(name, 0.0))
    if probability <= 0:
        return False
    if probability >= 1:
        return True
    return bool(rng.random() < probability)


def _break_progress(frame: pd.DataFrame, index) -> None:
    """Make approved units larger than enrolled units."""
    enrolled = frame.at[index, "sem2_enrolled"]
    try:
        enrolled_value = int(enrolled)
    except (TypeError, ValueError):
        enrolled_value = 4
        frame.at[index, "sem2_enrolled"] = enrolled_value
    frame.at[index, "sem2_approved"] = enrolled_value + 5
