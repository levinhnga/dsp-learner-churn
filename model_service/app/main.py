"""Prediction API. The webapp and the prediction DAG both call this service."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from model_service.app.database import get_db, init_db
from model_service.app.orm import Prediction
from model_service.app.state import ModelState
from core.modeling import positive_probabilities, prediction_labels, prepare_features
from core.schemas import (
    HealthResponse,
    PastPredictionsResponse,
    PredictRequest,
    PredictResponse,
    PredictionResult,
    ReloadResponse,
)

model_state = ModelState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    model_state.load()
    yield


app = FastAPI(title="Learner churn model service", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
def health():
    if model_state.current()[0] is None:
        raise HTTPException(status_code=503, detail="model is not loaded")
    return {"status": "healthy"}


@app.post("/predict", response_model=PredictResponse)
def predict(body: PredictRequest, db: Session = Depends(get_db)):
    if not body.features:
        raise HTTPException(status_code=400, detail="features must not be empty")
    model, version = model_state.current()
    if model is None or version is None:
        raise HTTPException(status_code=503, detail="model is not loaded")
    feature_rows = [row.model_dump(mode="json") for row in body.features]
    frame = pd.DataFrame(feature_rows)
    try:
        features = prepare_features(frame)
        probabilities = positive_probabilities(model, features)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"prediction failed: {exc}") from exc
    labels = prediction_labels(probabilities)
    results = []
    for row, label, probability in zip(feature_rows, labels, probabilities):
        db.add(
            Prediction(
                source=body.source,
                model_version=version,
                churn_prediction=label,
                churn_probability=probability,
                admission_grade=row.get("admission_grade"),
                age_at_enrollment=row.get("age_at_enrollment"),
                scholarship=row.get("scholarship"),
                features=row,
            )
        )
        results.append(
            PredictionResult(
                features=row,
                churn_prediction=label,
                churn_probability=probability,
            )
        )
    db.commit()
    return PredictResponse(model_version=version, predictions=results)


@app.get("/past-predictions", response_model=PastPredictionsResponse)
def past_predictions(
    start: datetime | None = None,
    end: datetime | None = None,
    source: str = Query(default="all", pattern="^(webapp|scheduled|all)$"),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    statement = select(Prediction)
    if start is not None:
        statement = statement.where(Prediction.predicted_at >= start)
    if end is not None:
        statement = statement.where(Prediction.predicted_at < end)
    if source != "all":
        statement = statement.where(Prediction.source == source)
    statement = statement.order_by(Prediction.predicted_at.desc()).limit(limit)
    rows = db.scalars(statement).all()
    return {
        "predictions": [
            {
                "id": row.id,
                "predicted_at": row.predicted_at,
                "source": row.source,
                "model_version": row.model_version,
                "churn_prediction": row.churn_prediction,
                "churn_probability": row.churn_probability,
                "features": row.features,
            }
            for row in rows
        ]
    }


@app.post("/reload-model", response_model=ReloadResponse)
def reload_model():
    try:
        version = model_state.load()
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"model not found: {exc}") from exc
    return {"status": "reloaded", "model_version": version}


def end_of_window(day: datetime) -> datetime:
    """Exclusive end used by the webapp when a date has no time component."""
    return day + timedelta(days=1)
