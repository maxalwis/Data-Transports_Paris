#!/usr/bin/env bash
set -euo pipefail

airflow db migrate
airflow pools set transport_db 1 "Serialise les taches ETL et dbt"

# Construire le graphe complet avant les selections partielles des DAGs.
dbt_executable="${DBT_EXECUTABLE:-/opt/airflow/dbt-venv/bin/dbt}"
"$dbt_executable" build --project-dir /app/dbt --profiles-dir /app/dbt
