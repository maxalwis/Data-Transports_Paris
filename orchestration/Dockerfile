FROM apache/airflow:3.4.1-python3.12

USER airflow

COPY orchestration/requirements.txt /requirements.txt

RUN pip install --no-cache-dir \
    "apache-airflow==3.4.1" \
    -r /requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt"

# Installation de dbt dans un environnement isole
COPY dbt/requirements.txt /dbt-requirements.txt

RUN python -m venv /opt/airflow/dbt-venv \
    && PIP_USER=false /opt/airflow/dbt-venv/bin/python -m pip install \
        --no-cache-dir -r /dbt-requirements.txt

WORKDIR /app

COPY --chown=airflow:root orchestration/init_airflow.sh /app/orchestration/init_airflow.sh

COPY --chown=airflow:root database/ /app/database/
COPY --chown=airflow:root ingestion/ /app/ingestion/
COPY --chown=airflow:root transformations/ /app/transformations/
COPY --chown=airflow:root pipeline/ /app/pipeline/
COPY --chown=airflow:root dbt/ /app/dbt/

ENV PYTHONPATH=/app
ENV DBT_PROFILES_DIR=/app/dbt
ENV DBT_LOG_PATH=/tmp/dbt-logs
ENV DBT_TARGET_PATH=/tmp/dbt-target
