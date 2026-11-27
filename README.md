# Learner churn MLOps

A local MLOps stack for the EPITA Data Science in Production project. The model predicts whether a learner will churn: leave the program and stop engaging. The dataset is the public UCI table *Predict Students' Dropout and Academic Success* (4,424 learners). Dropout is churn. Enrolled and Graduate are not, because the learner is still continuing or has finished. Semester grades and approved units are the engagement signals. The point of the project is the platform around that model: an API, a web app, scheduled ingestion and scoring, retraining, and monitoring.

## Architecture

```
raw_data -> Airflow ingestion -> Great Expectations
                              -> good_data / bad_data
                              -> PostgreSQL ingestion stats
                              -> nginx Data Docs
                              -> Teams (medium and high only)

good_data -> Airflow prediction -> FastAPI /predict -> PostgreSQL
Streamlit -> FastAPI /predict and /past-predictions

good_data -> Airflow training -> MLflow (@champion)
                              -> /reload-model
                              -> archived_data
                              -> Teams when promotion fails

PostgreSQL -> Grafana (data quality, drift, prediction behavior)
           -> Teams (both channels)
```

The webapp never loads the model and never opens the database. Both the webapp and the prediction job call the API. The API stores each prediction with the features that produced it and the model version.

## Prerequisites

- Docker with Compose v2 (`docker compose`, not `docker-compose`)
- About 4 GB of memory for the Airflow containers
- Python 3.12 only if you want to run the unit tests or the data scripts on the host

## Run

```bash
cp .env.example .env
docker compose up --build
```

The first build installs Airflow, Great Expectations, and MLflow. It takes several minutes. Postgres creates three databases in one container: `dsp` (application), `airflow` (metadata), and `mlflow` (registry).

| Service | URL | Login |
| --- | --- | --- |
| Streamlit | http://localhost:8501 | none |
| Grafana | http://localhost:3000 | `admin` / `admin` |
| Data Docs (nginx) | http://localhost:8080 | none |
| Airflow | http://localhost:8081 | `airflow` / `airflow` |
| MLflow | http://localhost:5001 | none |

MLflow is published on host port 5001 because macOS AirPlay Receiver already listens on 5000. Inside the Docker network the service is still `http://mlflow:5000`.

The API listens on the Docker network at `http://api:8000`. It is not published on the host.

Airflow DAGs are unpaused at creation:

- `ingestion` every minute
- `prediction` every 2 minutes
- `training` every 15 minutes, and only when `good_data` holds at least 5 new files

## Environment

`.env.example` lists every variable. Copy it to `.env`. Do not commit `.env`.

`TEAMS_WEBHOOK_DATA_QUALITY` and `TEAMS_WEBHOOK_ML` are Incoming Webhook URLs for the two Teams channels. Leave them empty to run locally: the Airflow tasks log the message instead of posting it. Grafana still starts; its contact points fall back to the API health URL until you set real webhooks.

`MODEL_SOURCE=mlflow` makes the API load `models:/LearnerChurn@champion`. A one-shot `mlflow-bootstrap` container trains the frozen training split and registers that alias before the API starts.

## Data

The cleaned reference split is already in `data/reference/`. `test.csv` is the frozen evaluation set. Do not put it in `raw_data`.

Regenerate it with:

```bash
python scripts/prepare_reference.py
```

Split the training file into 10-row batches (the argument is the number of files):

```bash
python scripts/split_dataset.py \
  --input data/reference/train.csv \
  --output-dir data/raw_data \
  --n-files 30
```

Inject errors. Each flag is a probability from 0 to 1. The nine types are completeness (`null_learner_id`), validity (`invalid_age`), consistency (`invalid_scholarship`), schema (`drop_admission_grade`), type (`bad_age_type`), duplicates, id format, cross-field progress (approved units above enrolled units), and an admission-grade outlier.

```bash
python scripts/inject_errors.py \
  --input data/reference/train.csv \
  --output data/corrupted.csv \
  --p-null-learner-id 0.2 \
  --p-invalid-scholarship 0.1
```

## Defense demo

`demo_files/` holds the five files used in the defense. They are not in `raw_data`.

1. Empty `data/good_data` and `data/bad_data`.
2. Copy files into `data/raw_data` while the ingestion DAG is running:
   - `01_all_errors.csv` — high criticality, every row goes to `bad_data`
   - `02_clean.csv`, `03_clean.csv`, `04_clean.csv` — no alert, files land in `good_data`, then the prediction DAG scores them
   - `05_mixed.csv` — medium criticality, the file is split across `good_data` and `bad_data`
3. Open the report link from the Airflow log (or http://localhost:8080) and confirm the Great Expectations page renders in the browser.
4. In Streamlit, score one learner from the form and a CSV from the upload. On Past predictions, filter by date and by `webapp`, `scheduled`, or `all`.
5. Grafana dashboards are in the DSP folder. They read PostgreSQL and refresh every 10 seconds. Generate ingestion and prediction traffic before a defense so the graphs are not empty.

The training DAG compares a candidate against the champion on `data/reference/test.csv`. It promotes when F1 is at least the champion's F1 and a 10-row inference is under 500 ms. The first champion is the bootstrap model, so only the latency check applies to it. Promotion reloads the API and moves the used `good_data` files to `archived_data`. A rejected candidate is logged in MLflow and, when the webhook is set, posted to ML Alerts.

Set the DAG param `require_drift` to true to also wait for admission-grade drift (more than 2 standard deviations from the training baseline) before retraining. Leave it false for the required schedule.

## Tests and CI

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/flake8
.venv/bin/pytest
```

GitHub Actions runs flake8 and pytest as separate steps on pull requests to `develop`. A push to `main` tags a semantic version and opens a GitHub Release. `feat` bumps the minor version, `fix` bumps the patch, and `BREAKING CHANGE` or `type!` bumps the major. The first release is `v1.0.0`.

## Git workflow for the course

Use `main` for the defense and `develop` for integration. Open a feature branch from `develop` (`feature/ingestion-dag`, not a person's name), review it with a pull request, squash-merge, and delete the branch. Merge `develop` into `main` with a pull request only before a defense. The course also asks for a private GitHub repository, the collaborator `alaabakhti`, and a two-slide PDF. Those steps are outside this repository.

## Useful commands

```bash
docker compose ps
docker compose logs -f ingestion
docker compose logs -f api
docker compose exec api sh
docker compose down          # keep database and MLflow volumes
docker compose down -v       # delete volumes too
```

If an Airflow task cannot write under `data/`, `gx/`, or `data_docs/`, the init container chowns those directories to uid 50000. On Linux, set `AIRFLOW_UID` in `.env` to your user id before the first `docker compose up`.
