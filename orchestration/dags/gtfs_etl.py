from datetime import datetime, timedelta

from airflow.sdk import dag, task
from ingestion.download_gtfs import download_gtfs
from pipeline.main import main


@dag(
    dag_id="gtfs_etl_pipeline",
    description="Pipeline ETL des données GTFS Île-de-France",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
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
        """Télécharge les dernières données GTFS."""
        download_gtfs()

    @task
    def execute_etl():
        """Execute le pipeline ETL existant."""
        main()

    download_task = download_data()
    etl_task = execute_etl()

    download_task >> etl_task


gtfs_etl_pipeline()
