"""Lecture et sérialisation des données analytiques de démonstration."""

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from dashboard.queries import ANALYTICS_QUERIES, MONITORING_QUERIES


SNAPSHOT_PATH = Path(__file__).resolve().parent / "demo" / "snapshot.json"
SCHEMA_VERSION = 1
MAX_BYTES = 10 * 1024 * 1024

NUMERIC_COLUMNS = {
    "routes", "stops", "trips", "route_type", "nb_routes",
    "total_validations", "weekday", "avg_validations", "nb_days",
    "nb_disruptions", "nb_snapshots", "nb_total_routes",
    "nb_disrupted_routes", "disruption_percentage",
    "nb_direct_disruptions", "nb_potential_stop_disruptions",
    "id", "duration_seconds",
}
LOCAL_DATE_COLUMNS = {
    "jour", "date_debut", "date_fin", "observation_date",
    "first_collected_local", "last_collected_local", "observed_at_local",
}
UTC_DATE_COLUMNS = {"started_at", "finished_at"}

DATASETS = {
    "routes", "stops", "trips", "stop_times", "validations",
    "validations_rail", "disruptions", "periods", "impacted_objects",
    "relations",
}
QUALITY_KEYS = DATASETS | {
    "key_checks", "routes_pk", "stops_pk", "trips_pk", "stop_times_pk",
    "trips_routes_fk", "stop_times_trips_fk", "stop_times_stops_fk",
    "missing_values", "duplicate_rows", "invalid_references",
    "rows_before", "rows_after", "duplicates_removed",
    "non_numeric_validations",
    "jour", "code_stif_trns", "code_stif_res", "code_stif_ligne",
    "libelle_ligne", "id_groupoflines", "categorie_titre", "nb_vald",
    "nb_vald_raw", "code_stif_arret", "id_zdc", "libelle_arret",
    "route_id", "stop_id", "trip_id", "stop_sequence",
    "prim_id", "cause", "severity", "title",
}
MONITORING_COLUMNS = [
    "id", "pipeline_name", "stage", "started_at", "finished_at",
    "duration_seconds", "status", "metrics",
]
SOURCE_NOTICE = (
    "Données : Île-de-France Mobilités (GTFS, validations et PRIM). "
    "Résultats agrégés, non actualisés en temps réel. "
    "Licences : https://prim.iledefrance-mobilites.fr/fr/licences"
)


@dataclass
class Snapshot:
    exported_at: pd.Timestamp
    frames: dict


def is_demo_mode():
    return os.getenv("DASHBOARD_MODE", "live") == "demo"


def _counts(values, allowed_keys):
    """Ne conserve que les compteurs entiers et les clés connues."""
    if not isinstance(values, dict):
        return {}
    result = {}
    for key, value in values.items():
        if key in allowed_keys and type(value) is int and value >= 0:
            result[key] = value
    return result


def _quality_tree(values):
    """Filtre les noms des contrôles et les valeurs numériques autorisées."""
    if not isinstance(values, dict):
        return {}
    result = {}
    for key, value in values.items():
        if key not in QUALITY_KEYS:
            continue
        if isinstance(value, dict):
            result[key] = _quality_tree(value)
        elif type(value) is int and value >= 0:
            result[key] = value
    return result


def public_metrics(metrics):
    """Exclut les messages, chemins, sélecteurs et autres données libres."""
    if not isinstance(metrics, dict):
        return {}
    result = {
        "rows": _counts(metrics.get("rows"), DATASETS),
        "quality": _quality_tree(metrics.get("quality")),
        "test_status_counts": _counts(
            metrics.get("test_status_counts"),
            {"pass", "fail", "warn", "error", "skipped", "success", "unknown"},
        ),
    }
    if metrics.get("row_count_type") in ("verified", "processed"):
        result["row_count_type"] = metrics["row_count_type"]
    if type(metrics.get("artifact_available")) is bool:
        result["artifact_available"] = metrics["artifact_available"]
    result.update(_counts(metrics, {"tests_total"}))
    try:
        updated = pd.Timestamp(metrics.get("source_updated_at"))
        if pd.notna(updated) and updated.tzinfo is not None:
            result["source_updated_at"] = updated.isoformat()
    except (ValueError, TypeError, OverflowError):
        pass
    return result


def public_monitoring(frame, *, include_metrics):
    """Conserve les statuts et durées, sans les détails internes."""
    frame = frame.loc[:, MONITORING_COLUMNS].copy()
    if include_metrics:
        frame["metrics"] = frame["metrics"].map(public_metrics)
    else:
        frame["metrics"] = [{} for _ in range(len(frame))]
    return frame


def _frame_payload(frame):
    # Le format split conserve aussi les intitulés d'un tableau vide.
    return json.loads(frame.to_json(
        orient="split", index=False, date_format="iso",
        date_unit="us", double_precision=15,
    ))


def _restore_frame(payload):
    frame = pd.DataFrame(payload["data"], columns=payload["columns"])
    for column in frame.columns:
        if column in NUMERIC_COLUMNS:
            # PostgreSQL peut retourner les agrégats NUMERIC en Decimal.
            frame[column] = pd.to_numeric(frame[column], errors="raise")
        elif column in LOCAL_DATE_COLUMNS | UTC_DATE_COLUMNS:
            frame[column] = pd.to_datetime(
                frame[column], format="mixed", errors="raise",
                utc=column in UTC_DATE_COLUMNS,
            )
    return frame


def _expected_keys():
    return set(ANALYTICS_QUERIES) | set(MONITORING_QUERIES)


def write_snapshot(frames, path=None):
    """Écrit un instantané complet ; conserve l'ancien si l'export échoue."""
    path = SNAPSHOT_PATH if path is None else Path(path)
    if set(frames) != _expected_keys():
        raise ValueError("Jeux de données analytiques incomplets.")

    public_frames = frames.copy()
    public_frames["monitoring_history"] = public_monitoring(
        frames["monitoring_history"], include_metrics=False,
    )
    public_frames["monitoring_latest"] = public_monitoring(
        frames["monitoring_latest"], include_metrics=True,
    )
    payload = {
        "schema_version": SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "source": SOURCE_NOTICE,
        "frames": {name: _frame_payload(frame) for name, frame in public_frames.items()},
    }

    content = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if len(content.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Export supérieur à 10 Mio ; réduire le périmètre avant publication.")

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False,
        ) as file:
            temporary = Path(file.name)
            file.write(content + "\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path


def load_snapshot(path=None):
    """Charge un export sans ouvrir de connexion ni appeler une API."""
    path = SNAPSHOT_PATH if path is None else Path(path)
    if path.stat().st_size > MAX_BYTES + 1:
        raise ValueError("Instantané trop volumineux.")
    payload = json.loads(path.read_text(encoding="utf-8"))

    if payload["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Version de l'instantané incompatible.")
    if set(payload["frames"]) != _expected_keys():
        raise ValueError("Instantané incomplet.")
    exported_at = pd.Timestamp(payload["exported_at"])
    if pd.isna(exported_at) or exported_at.tzinfo is None:
        raise ValueError("Date d'export invalide.")

    frames = {
        name: _restore_frame(frame) for name, frame in payload["frames"].items()
    }
    return Snapshot(exported_at, frames)
