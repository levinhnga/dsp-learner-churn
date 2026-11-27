"""Tables shared with the Airflow jobs and Grafana."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

FEATURES = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    predicted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    churn_prediction: Mapped[str] = mapped_column(String(3), nullable=False)
    churn_probability: Mapped[float] = mapped_column(Float, nullable=False)
    admission_grade: Mapped[float | None] = mapped_column(Float)
    age_at_enrollment: Mapped[float | None] = mapped_column(Float)
    scholarship: Mapped[str | None] = mapped_column(String(64))
    features: Mapped[dict] = mapped_column(FEATURES, nullable=False)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    valid_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    invalid_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    invalid_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    criticality: Mapped[str] = mapped_column(String(16), nullable=False)
    schema_failure: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    report_filename: Mapped[str | None] = mapped_column(String(512))


class IngestionErrorCount(Base):
    __tablename__ = "ingestion_error_counts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingestion_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    error_type: Mapped[str] = mapped_column(String(64), nullable=False)
    error_count: Mapped[int] = mapped_column(Integer, nullable=False)


class TrainingFeatureStat(Base):
    __tablename__ = "training_feature_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trained_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_baseline: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    feature_name: Mapped[str] = mapped_column(String(64), nullable=False)
    stat_name: Mapped[str] = mapped_column(String(128), nullable=False)
    stat_value: Mapped[float] = mapped_column(Float, nullable=False)


class ProcessedFile(Base):
    __tablename__ = "processed_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_name: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
