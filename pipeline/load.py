import os
import tempfile

from datetime import datetime

import pandas as pd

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


def clean_value(value):
    """Remplace les valeurs manquantes par None."""

    if pd.isna(value):
        return None

    return value


def convert_period(value):
    """Convertit une date PRIM au format datetime."""

    if pd.isna(value):
        return None

    return datetime.strptime(
        str(value),
        "%Y%m%dT%H%M%S"
    )


def load_disruptions(conn, dataframes):
    """Charge un snapshot de perturbations PRIM dans PostgreSQL."""

    disruptions = dataframes["disruptions"]
    periods = dataframes["periods"]
    objects = dataframes["impacted_objects"]
    relations = dataframes["relations"]

    disruption_ids = {}
    object_ids = {}

    with conn.transaction():
        # Création du snapshot
        result = conn.execute(
            """
            INSERT INTO disruption_snapshots (source_updated_at)
            VALUES (%s)
            RETURNING id
            """,
            (dataframes["last_updated"],)
        )

        snapshot_id = result.fetchone()[0]

        # Chargement des perturbations
        for _, row in disruptions.iterrows():
            result = conn.execute(
                """
                INSERT INTO disruptions (
                    snapshot_id,
                    prim_id,
                    title,
                    message,
                    cause,
                    severity,
                    short_message,
                    last_update
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    snapshot_id,
                    clean_value(row["prim_id"]),
                    clean_value(row["title"]),
                    clean_value(row["message"]),
                    clean_value(row["cause"]),
                    clean_value(row["severity"]),
                    clean_value(row["short_message"]),
                    clean_value(row["last_update"])
                )
            )

            disruption_ids[row["prim_id"]] = result.fetchone()[0]

        # Chargement des périodes
        for _, row in periods.iterrows():
            disruption_id = disruption_ids[row["prim_id"]]

            conn.execute(
                """
                INSERT INTO disruption_periods (
                    disruption_id,
                    period_begin,
                    period_end
                )
                VALUES (%s, %s, %s)
                """,
                (
                    disruption_id,
                    convert_period(row["period_begin"]),
                    convert_period(row["period_end"])
                )
            )

        # Chargement des objets impactés
        for _, row in objects.iterrows():
            result = conn.execute(
                """
                INSERT INTO impacted_objects (
                    snapshot_id,
                    prim_id,
                    name,
                    type,
                    mode,
                    network_id
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    snapshot_id,
                    clean_value(row["prim_id"]),
                    clean_value(row["name"]),
                    clean_value(row["type"]),
                    clean_value(row["mode"]),
                    clean_value(row["network_id"])
                )
            )

            object_ids[row["prim_id"]] = result.fetchone()[0]

        # Chargement des relations
        for _, row in relations.iterrows():
            object_id = object_ids[row["impacted_object_prim_id"]]
            disruption_id = disruption_ids[row["disruption_prim_id"]]

            conn.execute(
                """
                INSERT INTO disruption_impacted_objects (
                    disruption_id,
                    impacted_object_id
                )
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (disruption_id, object_id)
            )

    print(f"Snapshot {snapshot_id} charge avec succes !")
    print(f"{len(disruptions)} perturbations chargees.")
    print(f"{len(periods)} periodes chargees.")
    print(f"{len(objects)} objets impactes charges.")
    print(f"{len(relations)} relations traitees.")


def load_tables(conn, dataframes):
    """Charge les tables GTFS et les validations dans PostgreSQL."""

    with conn.transaction():
        conn.execute(
            """
            TRUNCATE TABLE
                stop_times,
                trips,
                stops,
                routes,
                validations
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

        load_dataframe(
            conn,
            dataframes["validations"],
            "validations",
            [
                "jour",
                "code_stif_trns",
                "code_stif_res",
                "code_stif_ligne",
                "libelle_ligne",
                "id_groupoflines",
                "categorie_titre",
                "nb_vald"
            ]
        )

    print("Chargement des donnees termine !")
