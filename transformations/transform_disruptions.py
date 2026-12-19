
import pandas as pd


def transform_disruptions(data, quality=None):
    """Transforme les données JSON PRIM en DataFrames."""

    quality = quality if quality is not None else {}

    # Transformation des perturbations
    disruptions = pd.json_normalize(data["disruptions"])

    disruptions = disruptions.rename(
        columns={
            "id": "prim_id",
            "lastUpdate": "last_update",
            "shortMessage": "short_message"
        }
    )

    disruptions = disruptions.drop(
        columns=[
            "applicationPeriods",
            "impactedSections",
            "tags"
        ],
        errors="ignore"
    )

    # Transformation des périodes
    periods = pd.json_normalize(data["disruptions"])[
        ["id", "applicationPeriods"]
    ]

    periods = periods.rename(columns={"id": "prim_id"})

    periods = periods.explode("applicationPeriods")

    periods = periods.dropna(subset=["applicationPeriods"])

    periods = pd.concat(
        [
            periods[["prim_id"]].reset_index(drop=True),
            pd.json_normalize(
                periods["applicationPeriods"]
            ).reset_index(drop=True)
        ],
        axis=1
    )

    periods = periods.rename(
        columns={
            "begin": "period_begin",
            "end": "period_end"
        }
    )

    # Transformation des objets impactés
    lines = pd.json_normalize(data["lines"])

    objects = lines[
        ["mode", "networkId", "impactedObjects"]
    ].explode("impactedObjects")

    objects = objects.dropna(subset=["impactedObjects"])

    impacted_objects = pd.concat(
        [
            objects[["mode", "networkId"]].reset_index(drop=True),
            pd.json_normalize(
                objects["impactedObjects"]
            ).reset_index(drop=True)
        ],
        axis=1
    )

    impacted_objects = impacted_objects.rename(
        columns={
            "id": "prim_id",
            "networkId": "network_id"
        }
    )

    # Suppression des doublons d'objets
    impacted_objects = impacted_objects.drop(
        columns=["disruptionIds"]
    )

    objects_before = len(impacted_objects)

    impacted_objects = impacted_objects.drop_duplicates(
        subset=["prim_id"]
    )

    quality["impacted_objects"] = {
        "rows_before": objects_before,
        "rows_after": len(impacted_objects),
        "duplicates_removed": objects_before - len(impacted_objects)
    }

    # Transformation des relations
    relations = pd.json_normalize(data["lines"])

    relations = relations[
        ["impactedObjects"]
    ].explode("impactedObjects")

    relations = relations.dropna(
        subset=["impactedObjects"]
    )

    relations = pd.json_normalize(
        relations["impactedObjects"]
    )

    relations = relations[
        ["id", "disruptionIds"]
    ].explode("disruptionIds")

    relations = relations.rename(
        columns={
            "id": "impacted_object_prim_id",
            "disruptionIds": "disruption_prim_id"
        }
    )

    relations_before = len(relations)

    relations = relations.drop_duplicates()

    quality["relations"] = {
        "rows_before": relations_before,
        "rows_after": len(relations),
        "duplicates_removed": relations_before - len(relations)
    }

    quality["disruptions"] = {
        "missing_values": {}
    }

    for column in ("prim_id", "cause", "severity", "title"):
        if column in disruptions.columns:
            quality["disruptions"]["missing_values"][column] = int(
                disruptions[column].isna().sum()
            )

    return {
        "disruptions": disruptions,
        "periods": periods,
        "impacted_objects": impacted_objects,
        "relations": relations,
        "last_updated": data["last_updated"]
    }
