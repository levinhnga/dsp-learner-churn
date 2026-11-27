import pytest
from pydantic import ValidationError

from core.schemas import LearnerFeatures, PredictRequest, PredictResponse
from tests.conftest import sample_row


def _features(**overrides):
    row = sample_row(**overrides)
    row.pop("Churn")
    return row


def test_request_accepts_a_batch_and_ignores_the_label():
    payload = {
        "source": "webapp",
        "features": [{**_features(), "Churn": "Yes"}, _features(learner_id="LRN-0002")],
    }
    parsed = PredictRequest.model_validate(payload)
    assert len(parsed.features) == 2
    assert parsed.features[0].learner_id == "LRN-0001"


def test_invalid_scholarship_is_rejected():
    with pytest.raises(ValidationError):
        LearnerFeatures.model_validate(_features(scholarship="XYZ"))


def test_empty_batch_is_valid_at_the_schema_layer():
    parsed = PredictRequest.model_validate({"source": "scheduled", "features": []})
    assert parsed.features == []


def test_response_round_trip():
    response = PredictResponse.model_validate(
        {
            "model_version": "1",
            "predictions": [
                {
                    "features": {"age_at_enrollment": 20},
                    "churn_prediction": "No",
                    "churn_probability": 0.2,
                }
            ],
        }
    )
    assert response.predictions[0].churn_prediction == "No"
