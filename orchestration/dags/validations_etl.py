from datetime import datetime, timedelta

from airflow.sdk import dag, task
from ingestion.download_validations import download_validations, download_rail_validations
from pipeline.validations.etl import main
from pipeline.common.dbt_runner import run_dbt

@dag(
    dag_id="validations_etl_pipeline",
    description="Pipeline ETL frequentation Ile-de-France",
    start_date=datetime(2026, 1, 1),
    schedule="0 5 * * 1",
    catchup=False,
    max_active_runs=1,
    tags=["VALIDATIONS", "ETL"],
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5)
    }
)
def validations_etl_pipeline():
    """Orchestre le pipeline ETL de frequentation."""

    @task
    def download_data():
        """Telecharge les donnees de frequentation."""

        if not download_validations():
            raise RuntimeError(
                "Telechargement des validations impossible."
            )

        if not download_rail_validations():
            raise RuntimeError(
                "Telechargement des validations ferrees impossible."
            )

    @task(pool="transport_db")
    def execute_etl():
        """Execute le pipeline ETL de frequentation."""
        main()

    @task(pool="transport_db")
    def execute_dbt():
        """Actualise les modeles dbt de frequentation."""
        run_dbt("path:models/staging/validations+", "validations")

    download_data() >> execute_etl() >> execute_dbt()


validations_etl_pipeline()
