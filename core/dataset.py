"""Download and clean the UCI student dropout dataset."""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from core.constants import DATASET_URL, LABEL, LEARNER_ID

SOURCE_NAME = "learner_source.csv"


def clean_learners(frame: pd.DataFrame) -> pd.DataFrame:
    """Map the UCI table to one row per learner.

    Churn is Yes when the recorded outcome is Dropout: the learner left and
    did not continue. Enrolled and Graduate stay No. Approved units never
    exceed enrolled units in the published file, which is the cross-field
    rule checked at ingestion.
    """
    data = frame.copy()
    data.columns = [str(column).strip() for column in data.columns]
    enrolled = pd.to_numeric(data["Curricular units 2nd sem (enrolled)"], errors="coerce")
    approved = pd.to_numeric(data["Curricular units 2nd sem (approved)"], errors="coerce")
    age = pd.to_numeric(data["Age at enrollment"], errors="coerce")
    admission = pd.to_numeric(data["Admission grade"], errors="coerce")
    keep = age.between(17, 70) & admission.between(0, 200) & approved.le(enrolled)
    data = data.loc[keep].reset_index(drop=True)
    cleaned = pd.DataFrame(
        {
            LEARNER_ID: [f"LRN-{index + 1:04d}" for index in range(len(data))],
            "age_at_enrollment": pd.to_numeric(
                data["Age at enrollment"], errors="coerce"
            ).astype(int),
            "sem1_approved": pd.to_numeric(
                data["Curricular units 1st sem (approved)"], errors="coerce"
            ).astype(int),
            "sem2_approved": pd.to_numeric(
                data["Curricular units 2nd sem (approved)"], errors="coerce"
            ).astype(int),
            "sem2_enrolled": pd.to_numeric(
                data["Curricular units 2nd sem (enrolled)"], errors="coerce"
            ).astype(int),
            "admission_grade": pd.to_numeric(data["Admission grade"], errors="coerce"),
            "sem1_grade": pd.to_numeric(
                data["Curricular units 1st sem (grade)"], errors="coerce"
            ),
            "sem2_grade": pd.to_numeric(
                data["Curricular units 2nd sem (grade)"], errors="coerce"
            ),
            "gender": data["Gender"].map({0: "Female", 1: "Male"}),
            "attendance": data["Daytime/evening attendance"].map({1: "Daytime", 0: "Evening"}),
            "scholarship": _yes_no(data["Scholarship holder"]),
            "tuition_up_to_date": _yes_no(data["Tuition fees up to date"]),
            "debtor": _yes_no(data["Debtor"]),
            "displaced": _yes_no(data["Displaced"]),
            LABEL: data["Target"].map(lambda value: "Yes" if value == "Dropout" else "No"),
        }
    )
    if cleaned.isna().any().any():
        raise ValueError("Learner cleaning produced missing values")
    return cleaned


def download_source(destination: Path, url: str = DATASET_URL) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return destination
    with urllib.request.urlopen(url) as response:
        payload = response.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        name = next(item for item in archive.namelist() if item.endswith(".csv"))
        frame = pd.read_csv(archive.open(name), sep=";")
    frame.columns = [str(column).strip() for column in frame.columns]
    frame.to_csv(destination, index=False)
    return destination


def write_reference_split(
    source: Path,
    train_path: Path,
    test_path: Path,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Freeze a stratified test set that is never ingested."""
    raw = pd.read_csv(source)
    clean = clean_learners(raw)
    train, test = train_test_split(
        clean,
        test_size=test_size,
        random_state=random_state,
        stratify=clean[LABEL],
    )
    train = train.reset_index(drop=True)
    test = test.reset_index(drop=True)
    train_path.parent.mkdir(parents=True, exist_ok=True)
    train.to_csv(train_path, index=False)
    test.to_csv(test_path, index=False)
    return train, test


def _yes_no(series: pd.Series) -> pd.Series:
    return series.map(lambda value: "Yes" if int(value) == 1 else "No")
