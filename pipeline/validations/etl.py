from time import perf_counter
from pipeline.common.monitoring import monitor_run

from ingestion.extract import extract_validations, extract_rail_validations
from database.connection import get_connection
from pipeline.validations.load import load_validations, load_rail_validations
from pipeline.validations.verify import verify_validations, verify_rail_validations
from pipeline.utils import measure_time, print_duration

def main():
    with monitor_run("validations") as metrics:
        execute_pipeline(metrics)


def _extract_datasets():
    """Extrait et controle les deux jeux de donnees de frequentation."""

    print("\nExtraction des donnees de frequentation...")

    validations = measure_time(
        "Extraction frequentation",
        extract_validations
    )

    if validations is None or validations.empty:
        raise ValueError(
            "Extraction des validations impossible ou vide."
        )

    rail_validations = measure_time(
        "Extraction frequentation ferree",
        extract_rail_validations
    )

    if rail_validations is None or rail_validations.empty:
        raise ValueError(
            "Extraction des validations ferrees impossible ou vide."
        )

    return validations, rail_validations


def _collect_quality_metrics(validations, rail_validations, metrics):
    """Enregistre les mesures de qualite pour les deux jeux de donnees."""

    metrics["quality"] = {}

    datasets = {
        "validations": validations,
        "validations_rail": rail_validations
    }

    for name, df in datasets.items():
        missing = {}

        for column in df.columns:
            missing[column] = int(df[column].isna().sum())

        metrics["quality"][name] = {
            "missing_values": missing,
            "duplicate_rows": int(df.duplicated().sum())
        }

    metrics["quality"]["validations_rail"].update({
        "non_numeric_validations": int(
            rail_validations["nb_vald"].isna().sum()
        )
    })


def _load_and_verify_validations(conn, validations, rail_validations):
    """Charge et verifie les deux tables dans une transaction commune."""

    with conn.transaction():
        measure_time(
            "Chargement frequentation surface",
            load_validations,
            conn,
            validations
        )
        measure_time(
            "Chargement frequentation ferree",
            load_rail_validations,
            conn,
            rail_validations
        )
        measure_time(
            "Verification frequentation surface",
            verify_validations,
            conn,
            validations
        )
        measure_time(
            "Verification frequentation ferree",
            verify_rail_validations,
            conn,
            rail_validations
        )


def execute_pipeline(metrics):
    """Execute le pipeline ETL de frequentation."""

    conn = None
    start = perf_counter()

    try:
        print("Debut du pipeline ETL frequentation...")

        validations, rail_validations = _extract_datasets()

        _collect_quality_metrics(validations, rail_validations, metrics)

        # LOAD
        print("\nChargement dans PostgreSQL...")

        conn = measure_time(
            "Connexion PostgreSQL", get_connection
        )

        _load_and_verify_validations(conn, validations, rail_validations)

        metrics["rows"] = {
            "validations": len(validations),
            "validations_rail": len(rail_validations)
        }

        metrics["row_count_type"] = "verified"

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
