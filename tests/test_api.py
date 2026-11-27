import joblib
import pytest
from fastapi.testclient import TestClient

from core.modeling import fit_model
from tests.conftest import sample_row


@pytest.fixture
def client(tmp_path, clean_frame, monkeypatch):
    model_path = tmp_path / "model.joblib"
    joblib.dump({"model": fit_model(clean_frame), "version": "test-1"}, model_path)
    monkeypatch.setenv("MODEL_SOURCE", "file")
    monkeypatch.setenv("MODEL_PATH", str(model_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'app.db'}")
    from model_service.app import database, main

    database.reset()
    with TestClient(main.app) as test_client:
        yield test_client
    database.reset()


def _payload(**overrides):
    row = sample_row(**overrides)
    row.pop("Churn")
    return row


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_predict_and_filter_past_predictions(client):
    response = client.post(
        "/predict",
        json={"source": "webapp", "features": [_payload(), _payload(learner_id="LRN-0002")]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == "test-1"
    assert len(body["predictions"]) == 2
    assert set(body["predictions"][0]) >= {"features", "churn_prediction", "churn_probability"}

    past = client.get("/past-predictions", params={"source": "webapp", "limit": 10})
    assert past.status_code == 200
    assert len(past.json()["predictions"]) == 2
    scheduled = client.get("/past-predictions", params={"source": "scheduled"})
    assert scheduled.json()["predictions"] == []


def test_empty_batch_is_400(client):
    response = client.post("/predict", json={"source": "scheduled", "features": []})
    assert response.status_code == 400


def test_invalid_feature_is_422(client):
    response = client.post(
        "/predict",
        json={"source": "webapp", "features": [_payload(scholarship="XYZ")]},
    )
    assert response.status_code == 422


def test_reload_model(client):
    response = client.post("/reload-model")
    assert response.status_code == 200
    assert response.json()["model_version"] == "test-1"
