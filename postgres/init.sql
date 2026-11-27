CREATE DATABASE airflow;
CREATE DATABASE mlflow;

CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    predicted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source VARCHAR(16) NOT NULL,
    model_version VARCHAR(64) NOT NULL,
    churn_prediction VARCHAR(3) NOT NULL,
    churn_probability DOUBLE PRECISION NOT NULL,
    admission_grade DOUBLE PRECISION,
    age_at_enrollment DOUBLE PRECISION,
    scholarship VARCHAR(64),
    features JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS predictions_predicted_at_idx ON predictions (predicted_at);
CREATE INDEX IF NOT EXISTS predictions_source_idx ON predictions (source);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id SERIAL PRIMARY KEY,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    file_name VARCHAR(512) NOT NULL,
    total_rows INTEGER NOT NULL,
    valid_rows INTEGER NOT NULL,
    invalid_rows INTEGER NOT NULL,
    invalid_ratio DOUBLE PRECISION NOT NULL,
    criticality VARCHAR(16) NOT NULL,
    schema_failure BOOLEAN NOT NULL DEFAULT FALSE,
    report_filename VARCHAR(512)
);
CREATE INDEX IF NOT EXISTS ingestion_runs_ingested_at_idx ON ingestion_runs (ingested_at);

CREATE TABLE IF NOT EXISTS ingestion_error_counts (
    id SERIAL PRIMARY KEY,
    ingestion_id INTEGER NOT NULL,
    category VARCHAR(32) NOT NULL,
    error_type VARCHAR(64) NOT NULL,
    error_count INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ingestion_error_counts_ingestion_idx
    ON ingestion_error_counts (ingestion_id);

CREATE TABLE IF NOT EXISTS training_feature_stats (
    id SERIAL PRIMARY KEY,
    trained_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_version VARCHAR(64) NOT NULL,
    is_baseline BOOLEAN NOT NULL DEFAULT FALSE,
    feature_name VARCHAR(64) NOT NULL,
    stat_name VARCHAR(128) NOT NULL,
    stat_value DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS training_feature_stats_baseline_idx
    ON training_feature_stats (is_baseline, feature_name);

CREATE TABLE IF NOT EXISTS processed_files (
    id SERIAL PRIMARY KEY,
    file_name VARCHAR(512) NOT NULL UNIQUE,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
