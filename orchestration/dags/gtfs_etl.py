from datetime import datetime, timedelta

from airflow.sdk import dag, task
from ingestion.download_gtfs import download_gtfs
from pipeline.gtfs.etl import main
from pipeline.common.dbt_runner import run_dbt

@dag(
    dag_id="gtfs_etl_pipeline",
    description="Pipeline ETL GTFS Ile-de-France",
    start_date=datetime(2026, 1, 1),
    schedule="0 3 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["GTFS", "ETL"],
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5)
    }
)
def gtfs_etl_pipeline():
    """Orchestre le pipeline ETL GTFS."""

    @task
    def download_data():
        """Telecharge les dernieres donnees GTFS."""

        if not download_gtfs():
            raise RuntimeError("Telechargement GTFS impossible.")

    @task(pool="transport_db")
    def execute_etl():
        """Execute le pipeline ETL GTFS."""
        main()

    @task(pool="transport_db")
    def execute_dbt():
        """Actualise les modeles dbt dependant du GTFS."""
        run_dbt("path:models/staging/gtfs+", "gtfs")

    download_data() >> execute_etl() >> execute_dbt()


gtfs_etl_pipeline()
