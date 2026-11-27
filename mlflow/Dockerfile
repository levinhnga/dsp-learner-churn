FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir mlflow psycopg2-binary

EXPOSE 5000
ENV MLFLOW_DISABLE_AGENT_HINT=1
CMD ["mlflow", "server", "--host", "0.0.0.0", "--port", "5000"]
