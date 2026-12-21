from time import perf_counter
from pipeline.common.monitoring import monitor_run

from ingestion.extract import extract_file
from transformations.transform import (
    optimize_dtypes_stop_times,
    validate_primary_key,
    validate_composite_primary_key,
    validate_foreign_key
)
from database.connection import get_connection
from pipeline.gtfs.load import load_tables
from pipeline.gtfs.verify import verify_gtfs
from pipeline.utils import measure_time, print_duration

def main():
    with monitor_run("gtfs") as metrics:
        execute_pipeline(metrics)


def execute_pipeline(metrics):
    """Execute le pipeline ETL GTFS."""

    conn = None
    start = perf_counter()

    try:
        print("Debut du pipeline ETL GTFS...")

        # EXTRACT
        print("\nExtraction des donnees GTFS...")

        routes = measure_time(
            "Extraction routes", extract_file, "routes.txt"
        )

        stops = measure_time(
            "Extraction stops", extract_file, "stops.txt"
        )

        trips = measure_time(
            "Extraction trips", extract_file, "trips.txt"
        )

        stop_times = measure_time(
            "Extraction stop_times", extract_file, "stop_times.txt"
        )

        if any(
            df is None or df.empty
            for df in (routes, stops, trips, stop_times)
        ):
            raise ValueError("Extraction GTFS impossible ou donnees vides.")

        # TRANSFORM
        print("\nTransformation des donnees GTFS...")

        stop_times = measure_time(
            "Optimisation stop_times",
            optimize_dtypes_stop_times,
            stop_times
        )

        # VALIDATION
        print("\nValidation des donnees GTFS...")

        quality = {}
        metrics["quality"] = {"key_checks": quality}

        checks = [
            measure_time(
                "PK routes",
                validate_primary_key,
                routes, "route_id",
                quality.setdefault("routes_pk", {})
            ),
            measure_time(
                "PK stops",
                validate_primary_key,
                stops, "stop_id",
                quality.setdefault("stops_pk", {})
            ),
            measure_time(
                "PK trips",
                validate_primary_key,
                trips, "trip_id",
                quality.setdefault("trips_pk", {})
            ),
            measure_time(
                "PK stop_times",
                validate_composite_primary_key,
                stop_times, ["trip_id", "stop_sequence"],
                quality.setdefault("stop_times_pk", {})
            ),
            measure_time(
                "FK trips -> routes",
                validate_foreign_key,
                trips, "route_id", routes, "route_id",
                quality.setdefault("trips_routes_fk", {})
            ),
            measure_time(
                "FK stop_times -> trips",
                validate_foreign_key,
                stop_times, "trip_id", trips, "trip_id",
                quality.setdefault("stop_times_trips_fk", {})
            ),
            measure_time(
                "FK stop_times -> stops",
                validate_foreign_key,
                stop_times, "stop_id", stops, "stop_id",
                quality.setdefault("stop_times_stops_fk", {})
            )
        ]


        metrics["checks_total"] = len(checks)
        metrics["checks_passed"] = sum(bool(check) for check in checks)

        if not all(checks):
            raise ValueError("Les validations GTFS ont echoue.")

        # LOAD
        print("\nChargement GTFS dans PostgreSQL...")

        dataframes = {
            "routes": routes,
            "stops": stops,
            "trips": trips,
            "stop_times": stop_times
        }

        conn = measure_time(
            "Connexion PostgreSQL", get_connection
        )

        with conn.transaction():
            measure_time(
                "Chargement GTFS",
                load_tables,
                conn,
                dataframes
            )

            # VERIFICATION
            print("\nVerification du chargement GTFS...")

            measure_time(
                "Verification GTFS",
                verify_gtfs,
                conn,
                dataframes
            )

        metrics["rows"] = {}

        for name, df in dataframes.items():
            metrics["rows"][name] = len(df)

        metrics["row_count_type"] = "verified"

        print("\nPipeline ETL GTFS termine avec succes !")

    except Exception as error:
        print(f"\nErreur dans le pipeline GTFS : {error}")
        raise

    finally:
        if conn is not None:
            conn.close()

        print_duration(start)


if __name__ == "__main__":
    main()
