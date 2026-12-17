from time import perf_counter
from pipeline.common.load import load_dataframe

def load_tables(conn, dataframes):
    """Charge les tables GTFS et les validations dans PostgreSQL."""

    with conn.transaction():
        conn.execute (
            """
            TRUNCATE TABLE
                stop_times,
                trips,
                stops,
                routes
            """
        )
        conn.execute (
            """
            ALTER TABLE stop_times
                DROP CONSTRAINT stop_times_pkey,
                DROP CONSTRAINT stop_times_trip_id_fkey,
                DROP CONSTRAINT stop_times_stop_id_fkey
            """
        )

        load_dataframe(
            conn,
            dataframes["routes"],
            "routes",
            [
                "route_id",
                "agency_id",
                "route_short_name",
                "route_long_name",
                "route_type",
                "route_color",
                "route_text_color"
            ]
        )

        load_dataframe(
            conn,
            dataframes["stops"],
            "stops",
            [
                "stop_id",
                "stop_name",
                "stop_lon",
                "stop_lat",
                "location_type",
                "parent_station",
                "wheelchair_boarding"
            ]
        )

        load_dataframe(
            conn,
            dataframes["trips"],
            "trips",
            [
                "trip_id",
                "route_id",
                "service_id",
                "trip_headsign",
                "direction_id",
                "shape_id",
                "wheelchair_accessible",
                "bikes_allowed"
            ]
        )

        load_dataframe(
            conn,
            dataframes["stop_times"],
            "stop_times",
            [
                "trip_id",
                "stop_id",
                "stop_sequence",
                "arrival_time",
                "departure_time",
                "pickup_type",
                "drop_off_type",
                "timepoint"
            ]
        )
        start = perf_counter()

        conn.execute(
            """
            ALTER TABLE stop_times
                ADD CONSTRAINT stop_times_pkey
                    PRIMARY KEY (trip_id, stop_sequence)
            """
        )

        print(
            f"[TIMER] Reconstruction PK : "
            f"{perf_counter() - start:.2f}s",
            flush=True
        )

        start = perf_counter()

        conn.execute(
            """
            ALTER TABLE stop_times
                ADD CONSTRAINT stop_times_trip_id_fkey
                    FOREIGN KEY (trip_id) REFERENCES trips(trip_id),
                ADD CONSTRAINT stop_times_stop_id_fkey
                    FOREIGN KEY (stop_id) REFERENCES stops(stop_id)
            """
        )

        print(
            f"[TIMER] Reconstruction FK : "
            f"{perf_counter() - start:.2f}s",
            flush=True
        )

    print("Chargement des donnees termine !")
