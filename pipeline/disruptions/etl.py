from time import perf_counter

from ingestion.download_disruptions import download_disruptions
from ingestion.extract import extract_disruptions
from transformations.transform_disruptions import transform_disruptions
from database.connection import get_connection
from pipeline.disruptions.load import load_disruptions
from pipeline.utils import measure_time, print_duration

def main():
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

        dataframes = measure_time(
            "Transformation PRIM",
            transform_disruptions,
            disruptions_data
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
