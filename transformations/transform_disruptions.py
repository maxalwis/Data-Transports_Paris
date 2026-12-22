
import pandas as pd


def _transform_disruption_rows(data):
    """Normalise les perturbations et conserve les champs utiles."""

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

    return disruptions


def _transform_periods(data):
    """Transforme les périodes d'application des perturbations."""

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

    return periods


def _transform_impacted_objects(data, quality):
    """Normalise les objets impactés et mesure les doublons supprimés."""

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

    return impacted_objects


def _transform_relations(data, quality):
    """Construit les relations et mesure les doublons supprimés."""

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

    return relations


def _record_disruption_quality(disruptions, quality):
    """Enregistre le nombre de valeurs manquantes des perturbations."""

    quality["disruptions"] = {
        "missing_values": {}
    }

    for column in ("prim_id", "cause", "severity", "title"):
        if column in disruptions.columns:
            quality["disruptions"]["missing_values"][column] = int(
                disruptions[column].isna().sum()
            )


def transform_disruptions(data, quality=None):
    """Transforme les données JSON PRIM en DataFrames."""

    quality = quality if quality is not None else {}

    disruptions = _transform_disruption_rows(data)

    periods = _transform_periods(data)

    impacted_objects = _transform_impacted_objects(data, quality)

    relations = _transform_relations(data, quality)

    _record_disruption_quality(disruptions, quality)

    return {
        "disruptions": disruptions,
        "periods": periods,
        "impacted_objects": impacted_objects,
        "relations": relations,
        "last_updated": data["last_updated"]
    }
