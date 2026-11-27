from core.errors import inject_errors
from core.validation import validate_frame


def test_clean_file_has_no_criticality(clean_frame, tmp_path):
    summary = validate_frame(clean_frame, tmp_path / "docs", base_url="http://localhost:8080")
    assert summary["criticality"] == "none"
    assert summary["invalid_rows"] == 0
    assert summary["schema_failure"] is False
    assert summary["report_filename"].startswith("report_")
    assert (tmp_path / "docs" / summary["report_filename"]).exists()
    assert (tmp_path / "docs" / "index.html").exists()


def test_null_ids_are_completeness_errors(clean_frame, tmp_path):
    corrupted = inject_errors(clean_frame, {"null_learner_id": 1}, seed=4)
    summary = validate_frame(corrupted, tmp_path / "docs")
    assert summary["criticality"] == "high"
    assert summary["invalid_rows"] == len(clean_frame)
    categories = {row["category"] for row in summary["error_counts"]}
    assert "completeness" in categories


def test_missing_column_is_a_schema_failure(clean_frame, tmp_path):
    corrupted = clean_frame.drop(columns=["admission_grade"])
    summary = validate_frame(corrupted, tmp_path / "docs")
    assert summary["schema_failure"] is True
    assert summary["criticality"] == "high"
    assert summary["invalid_rows"] == len(clean_frame)
