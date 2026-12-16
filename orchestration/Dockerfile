FROM apache/airflow:3.4.1-python3.12

USER airflow

COPY orchestration/requirements.txt /requirements.txt

RUN pip install --no-cache-dir \
    "apache-airflow==3.4.1" \
    -r /requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt"

WORKDIR /app

COPY --chown=airflow:root database/ /app/database/
COPY --chown=airflow:root ingestion/ /app/ingestion/
COPY --chown=airflow:root transformations/ /app/transformations/
COPY --chown=airflow:root pipeline/ /app/pipeline/

ENV PYTHONPATH=/app
