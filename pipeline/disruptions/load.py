from datetime import datetime

import pandas as pd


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
        # Creation du snapshot
        source_updated = dataframes["last_updated"]

        if pd.isna(source_updated):
            raise ValueError(
                "Date de mise a jour PRIM manquante."
            )

        result = conn.execute(
            """
            INSERT INTO disruption_snapshots (source_updated_at)
            VALUES (%s)
            ON CONFLICT (source_updated_at) DO NOTHING
            RETURNING id
            """,
            (source_updated,)
        )

        snapshot = result.fetchone()

        if snapshot is None:
            print("Version PRIM deja enregistree.")
            return

        snapshot_id = snapshot[0]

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
