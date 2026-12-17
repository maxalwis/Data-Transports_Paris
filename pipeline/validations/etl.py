from time import perf_counter

from ingestion.extract import extract_validations
from database.connection import get_connection
from pipeline.validations.load import load_validations
from pipeline.validations.verify import verify_validations
from pipeline.utils import measure_time, print_duration

def main():
    """Execute le pipeline ETL de frequentation."""

    conn = None
    start = perf_counter()

    try:
        print("Debut du pipeline ETL frequentation...")

        # EXTRACT
        print("\nExtraction des donnees de frequentation...")

        validations = measure_time(
            "Extraction frequentation",
            extract_validations
        )

        if validations is None:
            raise ValueError("Extraction des validations impossible.")

        # LOAD
        print("\nChargement dans PostgreSQL...")

        conn = measure_time(
            "Connexion PostgreSQL", get_connection
        )

        measure_time(
            "Chargement frequentation",
            load_validations,
            conn,
            validations
        )

        # VERIFICATION
        print("\nVerification de la frequentation...")

        measure_time(
            "Verification frequentation",
            verify_validations,
            conn,
            validations
        )

        print("\nPipeline frequentation termine avec succes !")

    except Exception as error:
        print(f"\nErreur dans le pipeline frequentation : {error}")
        raise

    finally:
        if conn is not None:
            conn.close()

        print_duration(start)


if __name__ == "__main__":
    main()
