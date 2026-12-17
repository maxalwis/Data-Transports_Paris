from datetime import datetime, timedelta

from airflow.sdk import dag, task
from pipeline.disruptions.etl import main


@dag(
    dag_id="disruptions_etl_pipeline",
    description="Pipeline ETL perturbations PRIM",
    start_date=datetime(2026, 1, 1),
    schedule="*/15 * * * *",
    catchup=False,
    max_active_runs=1,
    tags=["PRIM", "DISRUPTIONS", "ETL"],
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=2)
    }
)
def disruptions_etl_pipeline():
    """Orchestre le pipeline ETL des perturbations."""

    @task
    def execute_etl():
        """Telecharge et traite les perturbations PRIM."""

        main()

    execute_etl()


disruptions_etl_pipeline()
