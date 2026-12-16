from ingestion.extract import extract_file, extract_validations
from transformations.transform import (
    optimize_dtypes_stop_times,
    validate_primary_key,
    validate_composite_primary_key,
    validate_foreign_key
)
from database.connection import get_connection
from pipeline.load import load_tables
from pipeline.verify_load import verify_load

def main():
    """Execute le pipeline ETL GTFS."""

    conn = None

    try:
        print("Debut du pipeline ETL...")

        # EXTRACT
        print("\nExtraction des donnees...")

        routes = extract_file("routes.txt")
        stops = extract_file("stops.txt")
        trips = extract_file("trips.txt")
        stop_times = extract_file("stop_times.txt")

        validations = extract_validations()

        if validations is None:
            raise ValueError("Extraction des validations impossible.")

        # TRANSFORM
        print("\nTransformation des donnees...")

        stop_times = optimize_dtypes_stop_times(stop_times)

        # VALIDATION
        print("\nValidation des donnees...")

        checks = [
            validate_primary_key(routes, "route_id"),
            validate_primary_key(stops, "stop_id"),
            validate_primary_key(trips, "trip_id"),
            validate_composite_primary_key(
                stop_times,
                ["trip_id", "stop_sequence"]
            ),
            validate_foreign_key(
                trips, "route_id", routes, "route_id"
            ),
            validate_foreign_key(
                stop_times, "trip_id", trips, "trip_id"
            ),
            validate_foreign_key(
                stop_times, "stop_id", stops, "stop_id"
            )
        ]

        if not all(checks):
            raise ValueError("Les validations ont echoue.")

        # LOAD
        print("\nChargement dans PostgreSQL...")

        dataframes = {
            "routes": routes,
            "stops": stops,
            "trips": trips,
            "stop_times": stop_times,
            "validations": validations
        }

        conn = get_connection()
        load_tables(conn, dataframes)

        print("\nVerification du chargement...")
        verify_load(conn, dataframes)

        print("\nPipeline ETL termine avec succes !")

    except Exception as error:
        print(f"\nErreur dans le pipeline ETL : {error}")
        raise

    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
