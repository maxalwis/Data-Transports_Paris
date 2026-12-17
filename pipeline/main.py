from time import perf_counter

from pipeline.gtfs.etl import main as run_gtfs
from pipeline.validations.etl import main as run_validations
from pipeline.disruptions.etl import main as run_disruptions
from pipeline.utils import print_duration


def main():
    """Execute l'ensemble des pipelines ETL."""

    start = perf_counter()

    try:
        print("Debut du pipeline ETL global...")

        run_gtfs()
        run_validations()
        run_disruptions()

        print("\nTous les pipelines ont termine avec succes !")

    except Exception as error:
        print(f"\nErreur dans le pipeline global : {error}")
        raise

    finally:
        print_duration(start)


if __name__ == "__main__":
    main()
