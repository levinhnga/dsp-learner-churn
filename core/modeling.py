"""Train, score, and describe the learner churn pipeline."""

from __future__ import annotations

import time

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from core.constants import (
    CATEGORICAL_FEATURES,
    DRIFT_CATEGORICAL,
    DRIFT_NUMERIC,
    FEATURE_COLUMNS,
    INTEGER_FEATURES,
    LABEL,
    NUMERIC_FEATURES,
)


def build_pipeline() -> Pipeline:
    preprocess = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
        ]
    )
    return Pipeline(
        steps=[
            ("prep", preprocess),
            (
                "clf",
                LogisticRegression(max_iter=1000, class_weight="balanced"),
            ),
        ]
    )


def prepare_features(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    missing = [column for column in FEATURE_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    for column in NUMERIC_FEATURES:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    features = data[FEATURE_COLUMNS]
    if features.isna().any().any():
        raise ValueError("Feature columns contain non-numeric or missing values")
    features = features.copy()
    for column in INTEGER_FEATURES:
        features[column] = features[column].astype(int)
    return features


def labels_from(frame: pd.DataFrame) -> pd.Series:
    if LABEL not in frame.columns:
        raise ValueError(f"Missing label column: {LABEL}")
    return (frame[LABEL].astype(str) == "Yes").astype(int)


def fit_model(frame: pd.DataFrame) -> Pipeline:
    model = build_pipeline()
    model.fit(prepare_features(frame), labels_from(frame))
    return model


def positive_probabilities(model: Pipeline, features: pd.DataFrame) -> list[float]:
    probabilities = model.predict_proba(features)
    classes = list(model.named_steps["clf"].classes_)
    if 1 not in classes:
        return [0.0] * len(features)
    column = classes.index(1)
    return [float(value) for value in probabilities[:, column]]


def prediction_labels(probabilities: list[float], threshold: float = 0.5) -> list[str]:
    return ["Yes" if value >= threshold else "No" for value in probabilities]


def score_f1(model: Pipeline, frame: pd.DataFrame) -> float:
    features = prepare_features(frame)
    probabilities = positive_probabilities(model, features)
    predicted = [1 if label == "Yes" else 0 for label in prediction_labels(probabilities)]
    return float(f1_score(labels_from(frame), predicted, zero_division=0))


def inference_time_ms(model: Pipeline, frame: pd.DataFrame, rows: int = 10) -> float:
    features = prepare_features(frame).iloc[:rows]
    started = time.perf_counter()
    model.predict(features)
    return (time.perf_counter() - started) * 1000


def training_feature_stats(frame: pd.DataFrame) -> list[dict]:
    """Baseline stats for admission grade and scholarship."""
    grades = pd.to_numeric(frame[DRIFT_NUMERIC], errors="coerce")
    std = float(grades.std(ddof=0))
    stats = [
        {
            "feature_name": DRIFT_NUMERIC,
            "stat_name": "mean",
            "stat_value": float(grades.mean()),
        },
        {
            "feature_name": DRIFT_NUMERIC,
            "stat_name": "std",
            "stat_value": std,
        },
    ]
    proportions = frame[DRIFT_CATEGORICAL].astype(str).value_counts(normalize=True)
    for name, value in proportions.items():
        stats.append(
            {
                "feature_name": DRIFT_CATEGORICAL,
                "stat_name": f"proportion:{name}",
                "stat_value": float(value),
            }
        )
    return stats


def significant_drift(
    train_mean: float | None,
    train_std: float | None,
    serving_mean: float | None,
    z_threshold: float = 2.0,
) -> bool:
    if train_mean is None or train_std is None or serving_mean is None:
        return False
    if train_std <= 0:
        return False
    return abs(serving_mean - train_mean) / train_std > z_threshold
