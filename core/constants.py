"""Column names and allowed values for the learner churn dataset."""

LEARNER_ID = "learner_id"
LABEL = "Churn"
ROW_ID = "_row_id"
AGE_TEXT = "age_as_text"
HELPER_COLUMNS = [ROW_ID, AGE_TEXT]

INTEGER_FEATURES = [
    "age_at_enrollment",
    "sem1_approved",
    "sem2_approved",
    "sem2_enrolled",
]
FLOAT_FEATURES = ["admission_grade", "sem1_grade", "sem2_grade"]
NUMERIC_FEATURES = INTEGER_FEATURES + FLOAT_FEATURES
CATEGORICAL_FEATURES = [
    "gender",
    "attendance",
    "scholarship",
    "tuition_up_to_date",
    "debtor",
    "displaced",
]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
REQUIRED_COLUMNS = [LEARNER_ID, *FEATURE_COLUMNS, LABEL]

LEARNER_ID_PATTERN = r"^LRN-\d{4}$"
AGE_TYPE_PATTERN = r"^-?\d+$"
DRIFT_NUMERIC = "admission_grade"
DRIFT_CATEGORICAL = "scholarship"
DRIFT_CATEGORY_VALUE = "Yes"
MODEL_NAME = "LearnerChurn"

YES_NO = ["Yes", "No"]
CATEGORICAL_VALUES = {
    "gender": ["Female", "Male"],
    "attendance": ["Daytime", "Evening"],
    "scholarship": YES_NO,
    "tuition_up_to_date": YES_NO,
    "debtor": YES_NO,
    "displaced": YES_NO,
    "Churn": YES_NO,
}

DATASET_URL = (
    "https://archive.ics.uci.edu/static/public/697/"
    "predict+students+dropout+and+academic+success.zip"
)
