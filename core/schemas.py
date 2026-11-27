"""Pydantic models shared by the API and the unit tests."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LearnerFeatures(BaseModel):
    """One inference row. A Churn label is ignored if a client still sends it."""

    model_config = ConfigDict(extra="ignore")

    learner_id: str | None = None
    age_at_enrollment: int = Field(ge=17, le=70)
    sem1_approved: int = Field(ge=0, le=30)
    sem2_approved: int = Field(ge=0, le=30)
    sem2_enrolled: int = Field(ge=0, le=30)
    admission_grade: float = Field(ge=0, le=200)
    sem1_grade: float = Field(ge=0, le=20)
    sem2_grade: float = Field(ge=0, le=20)
    gender: Literal["Female", "Male"]
    attendance: Literal["Daytime", "Evening"]
    scholarship: Literal["Yes", "No"]
    tuition_up_to_date: Literal["Yes", "No"]
    debtor: Literal["Yes", "No"]
    displaced: Literal["Yes", "No"]


class PredictRequest(BaseModel):
    source: Literal["webapp", "scheduled"]
    features: list[LearnerFeatures]


class PredictionResult(BaseModel):
    features: dict[str, Any]
    churn_prediction: Literal["Yes", "No"]
    churn_probability: float


class PredictResponse(BaseModel):
    model_version: str
    predictions: list[PredictionResult]


class PastPrediction(BaseModel):
    id: int
    predicted_at: datetime
    source: Literal["webapp", "scheduled"]
    model_version: str
    churn_prediction: Literal["Yes", "No"]
    churn_probability: float
    features: dict[str, Any]


class PastPredictionsResponse(BaseModel):
    predictions: list[PastPrediction]


class ReloadResponse(BaseModel):
    status: Literal["reloaded"]
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["healthy"]
