from core.modeling import (
    fit_model,
    inference_time_ms,
    positive_probabilities,
    prediction_labels,
    score_f1,
    significant_drift,
    training_feature_stats,
)


def test_tiny_model_scores_and_returns_probabilities(clean_frame):
    model = fit_model(clean_frame)
    probabilities = positive_probabilities(model, clean_frame.drop(columns=["Churn", "learner_id"]))
    labels = prediction_labels(probabilities)
    assert len(labels) == len(clean_frame)
    assert set(labels) <= {"Yes", "No"}
    assert 0 <= score_f1(model, clean_frame) <= 1
    assert inference_time_ms(model, clean_frame) < 500


def test_training_stats_include_grade_and_scholarship(clean_frame):
    stats = training_feature_stats(clean_frame)
    names = {(row["feature_name"], row["stat_name"]) for row in stats}
    assert ("admission_grade", "mean") in names
    assert ("admission_grade", "std") in names
    assert any(name.startswith("proportion:") for _, name in names if _ == "scholarship")


def test_drift_threshold():
    assert significant_drift(50, 5, 70, z_threshold=2) is True
    assert significant_drift(50, 5, 55, z_threshold=2) is False
    assert significant_drift(None, 5, 70) is False
    assert significant_drift(50, 0, 70) is False
