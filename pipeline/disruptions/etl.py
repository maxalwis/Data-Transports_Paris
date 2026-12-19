from time import perf_counter
from pipeline.common.monitoring import monitor_run

from ingestion.download_disruptions import download_disruptions
from ingestion.extract import extract_disruptions
from transformations.transform_disruptions import transform_disruptions
from database.connection import get_connection
from pipeline.disruptions.load import load_disruptions
from pipeline.utils import measure_time, print_duration

def main():
    with monitor_run("disruptions") as metrics:
        execute_pipeline(metrics)


def execute_pipeline(metrics):
    """Execute le pipeline ETL des perturbations PRIM."""

    conn = None
    start = perf_counter()

    try:
        print("Debut du pipeline ETL PRIM...")

        # EXTRACT
        print("\nTelechargement des perturbations PRIM...")

        if not measure_time(
            "Telechargement PRIM",
            download_disruptions
        ):
            raise ValueError(
                "Telechargement des perturbations impossible."
            )

        disruptions_data = measure_time(
            "Extraction PRIM",
            extract_disruptions
        )

        if disruptions_data is None:
            raise ValueError("Extraction des perturbations impossible.")

        # TRANSFORM
        print("\nTransformation des perturbations...")

        metrics["quality"] = {}

        dataframes = measure_time(
            "Transformation PRIM",
            transform_disruptions,
            disruptions_data,
            metrics["quality"]
        )

        # LOAD
        print("\nChargement dans PostgreSQL...")

        conn = measure_time(
            "Connexion PostgreSQL", get_connection
        )

        measure_time(
            "Chargement PRIM",
            load_disruptions,
            conn,
            dataframes
        )

        metrics["rows"] = {}

        for name in (
            "disruptions",
            "periods",
            "impacted_objects",
            "relations"
        ):
            metrics["rows"][name] = len(dataframes[name])

        metrics["row_count_type"] = "processed"

        source_updated = dataframes["last_updated"]

        metrics["source_updated_at"] = (
            str(source_updated) if source_updated is not None else None
        )

        print("\nPipeline ETL PRIM termine avec succes !")

    except Exception as error:
        print(f"\nErreur dans le pipeline PRIM : {error}")
        raise

    finally:
        if conn is not None:
            conn.close()

        print_duration(start)


if __name__ == "__main__":
    main()
