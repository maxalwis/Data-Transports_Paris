from time import perf_counter
from pipeline.common.load import load_dataframe


GTFS_COLUMNS = {
    "routes": [
        "route_id",
        "agency_id",
        "route_short_name",
        "route_long_name",
        "route_type",
        "route_color",
        "route_text_color"
    ],
    "stops": [
        "stop_id",
        "stop_name",
        "stop_lon",
        "stop_lat",
        "location_type",
        "parent_station",
        "wheelchair_boarding"
    ],
    "trips": [
        "trip_id",
        "route_id",
        "service_id",
        "trip_headsign",
        "direction_id",
        "shape_id",
        "wheelchair_accessible",
        "bikes_allowed"
    ],
    "stop_times": [
        "trip_id",
        "stop_id",
        "stop_sequence",
        "arrival_time",
        "departure_time",
        "pickup_type",
        "drop_off_type",
        "timepoint"
    ],
}


def _prepare_tables(conn):
    """Vide les tables GTFS et retire temporairement les contraintes."""

    conn.execute(
        """
        TRUNCATE TABLE
            stop_times,
            trips,
            stops,
            routes
        """
    )
    conn.execute(
        """
        ALTER TABLE stop_times
            DROP CONSTRAINT stop_times_pkey,
            DROP CONSTRAINT stop_times_trip_id_fkey,
            DROP CONSTRAINT stop_times_stop_id_fkey
        """
    )


def _restore_constraints(conn):
    """Reconstruit les cles primaire et etrangeres de stop_times."""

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


def load_tables(conn, dataframes):
    """Charge les quatre tables GTFS dans PostgreSQL."""

    with conn.transaction():
        _prepare_tables(conn)

        for table, columns in GTFS_COLUMNS.items():
            load_dataframe(conn, dataframes[table], table, columns)

        _restore_constraints(conn)

    print("Chargement des donnees termine !")
