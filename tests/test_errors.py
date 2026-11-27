from core.errors import inject_errors


def test_each_required_error_type_can_be_forced(clean_frame):
    nulls = inject_errors(clean_frame, {"null_learner_id": 1}, seed=1)
    assert nulls["learner_id"].isna().all()

    ages = inject_errors(clean_frame, {"invalid_age": 1}, seed=1)
    assert set(ages["age_at_enrollment"].tolist()) <= {-5, 200}

    scholarships = inject_errors(clean_frame, {"invalid_scholarship": 1}, seed=1)
    assert (scholarships["scholarship"] == "XYZ").all()

    typed = inject_errors(clean_frame, {"bad_age_type": 1}, seed=1)
    assert (typed["age_at_enrollment"].astype(str) == "abc").all()

    formatted = inject_errors(clean_frame, {"bad_learner_id_format": 1}, seed=1)
    assert (formatted["learner_id"] == "not-an-id").all()

    duplicated = inject_errors(clean_frame, {"duplicate_learner_id": 1}, seed=1)
    assert duplicated["learner_id"].duplicated().any()

    progress = inject_errors(clean_frame, {"cross_field_progress": 1}, seed=1)
    assert (progress["sem2_approved"] > progress["sem2_enrolled"]).all()

    outliers = inject_errors(clean_frame, {"outlier_admission_grade": 1}, seed=1)
    assert (outliers["admission_grade"] == 999999).all()

    missing = inject_errors(clean_frame, {"drop_admission_grade": 1}, seed=1)
    assert "admission_grade" not in missing.columns


def test_zero_probability_leaves_the_frame_unchanged(clean_frame):
    same = inject_errors(clean_frame, {}, seed=2)
    assert same.equals(clean_frame)


def test_format_error_replaces_learner_id(clean_frame):
    corrupted = inject_errors(clean_frame, {"bad_learner_id_format": 1}, seed=3)
    assert (corrupted["learner_id"] == "not-an-id").all()
