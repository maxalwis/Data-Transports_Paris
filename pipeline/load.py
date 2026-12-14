
import os
import tempfile

from psycopg import sql


def load_dataframe(conn, df, table, columns):
    """Charge un DataFrame dans une table PostgreSQL."""

    df = df.loc[:, columns]

    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as temp:
        temp_path = temp.name

    try:
        df.to_csv(
            temp_path,
            index=False,
            header=False,
            chunksize=100_000
        )

        copy_query = sql.SQL(
            "COPY {} ({}) FROM STDIN WITH (FORMAT CSV)"
        ).format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, columns))
        )

        with conn.cursor() as cur:
            with cur.copy(copy_query) as copy:
                with open(temp_path, "r", encoding="utf-8") as file:
                    while True:
                        data = file.read(1024 * 1024)

                        if not data:
                            break

                        copy.write(data)

        print(f"{table} : {len(df)} lignes chargees.")

    finally:
        os.unlink(temp_path)


def load_tables(conn, dataframes):
    """Charge les quatre tables GTFS dans PostgreSQL."""

    with conn.transaction():
        conn.execute(
            """
            TRUNCATE TABLE
                stop_times,
                trips,
                stops,
                routes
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

    print("Chargement des donnees termine !")
