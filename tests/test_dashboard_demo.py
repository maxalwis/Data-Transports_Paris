"""Tests du mode démo : aucune base de données ni API nécessaire."""
from datetime import date, datetime, timezone
from decimal import Decimal
import json

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import snapshot
from scripts import export_demo


@pytest.fixture
def frames():
    day = date(2026, 4, 1)
    local = datetime(2026, 4, 1, 13, 30)
    utc = datetime(2026, 4, 1, 11, 30, tzinfo=timezone.utc)

    def frame(columns, *rows):
        return pd.DataFrame(rows, columns=columns.split())

    mode = ("Métro", 3, 1, Decimal("33.33"))
    mode_columns = "transport_mode nb_total_routes nb_disrupted_routes disruption_percentage"
    metrics = {
        "rows": {"routes": 3, "private_path": "SECRET_TEST"},
        "row_count_type": "verified",
        "quality": {"key_checks": {"routes_pk": {
            "missing_values": {"route_id": 0, "private_path": "SECRET_TEST"},
            "duplicate_rows": 0,
        }}},
        "source_updated_at": utc.isoformat(),
        "error_message": "SECRET_TEST",
    }
    monitoring = frame(
        "id pipeline_name stage started_at finished_at duration_seconds status metrics",
        (2, "gtfs", "dbt", utc, utc, Decimal("5.25"), "SUCCESS",
         {"artifact_available": True, "tests_total": 3,
          "test_status_counts": {"pass": 3, "private_path": "SECRET_TEST"}}),
        (1, "gtfs", "etl", utc, utc, Decimal("10.50"), "SUCCESS", metrics),
    )
    return {
        "network": frame("routes stops trips", (3, 20, 50)),
        "routes_by_type": frame("route_type transport_type nb_routes", (1, "Métro", 3)),
        "validations_date": frame("jour total_validations", (day, Decimal("1000"))),
        "validations_network_date": frame("jour network total_validations",
                                          (day, "Surface", Decimal("1000")),
                                          (day, "Ferre", Decimal("2000"))),
        "rail_stations": frame("id_zdc station_name total_validations date_debut date_fin",
                               ("001", "Station test", Decimal("2000"), day, day)),
        "validations_weekday": frame("weekday weekday_name avg_validations nb_days",
                                     (3, "Mercredi", Decimal("1000.25"), 1)),
        "validations_ticket": frame("ticket_category total_validations",
                                    ("NAVIGO", Decimal("1000"))),
        "validations_line": frame("code_stif_trns code_stif_res code_stif_ligne line_name total_validations",
                                  ("001", "002", "003", "Ligne test", Decimal("1000"))),
        "disruption_metrics": frame("nb_disruptions", (2,)),
        "disruption_period": frame("first_collected_local last_collected_local nb_snapshots",
                                   (local, local, 1)),
        "disrupted_history": frame(mode_columns, mode),
        "disrupted_daily": frame("observation_date " + mode_columns +
                                 " nb_snapshots first_collected_local last_collected_local",
                                 (day, *mode, 1, local, local)),
        "disrupted_current": frame("observed_at_local " + mode_columns, (local, *mode)),
        "disruptions_line": frame("route_id route_short_name route_long_name route_type "
                                  "nb_direct_disruptions nb_potential_stop_disruptions",
                                  ("IDFM:C001", "1", "Ligne test", 1, 2, 1)),
        "causes": frame("disruption_cause nb_disruptions", ("TRAVAUX", 2)),
        "severity": frame("disruption_severity nb_disruptions", ("PERTURBEE", 2)),
        "monitoring_history": monitoring,
        "monitoring_latest": monitoring.copy(),
    }


def test_round_trip(frames, tmp_path):
    path = snapshot.write_snapshot(frames, tmp_path / "snapshot.json")
    raw = path.read_text()
    assert "SECRET_TEST" not in raw
    assert "error_message" not in raw
    result = snapshot.load_snapshot(path)
    assert result.exported_at.tzinfo is not None
    data = result.frames
    assert set(data) == set(frames)
    assert data["rail_stations"].iloc[0]["id_zdc"] == "001"
    assert data["validations_line"].iloc[0]["code_stif_ligne"] == "003"
    assert data["validations_date"].iloc[0]["total_validations"] == 1000
    assert data["validations_weekday"].iloc[0]["avg_validations"] == 1000.25
    assert data["disrupted_daily"].iloc[0]["observation_date"] == pd.Timestamp("2026-04-01")
    assert str(data["monitoring_latest"]["started_at"].dt.tz) == "UTC"
    assert data["monitoring_history"]["metrics"].tolist() == [{}, {}]
    assert data["monitoring_latest"].iloc[0]["metrics"]["test_status_counts"] == {"pass": 3}
    assert data["monitoring_latest"].iloc[1]["metrics"]["quality"] == {
        "key_checks": {"routes_pk": {"missing_values": {"route_id": 0}, "duplicate_rows": 0}}
    }


def test_empty_frames(frames, tmp_path):
    for name in ("disrupted_daily", "causes", "monitoring_history", "monitoring_latest"):
        frames[name] = frames[name].iloc[:0]
    data = snapshot.load_snapshot(snapshot.write_snapshot(frames, tmp_path / "snapshot.json")).frames
    for name in ("disrupted_daily", "causes", "monitoring_history", "monitoring_latest"):
        assert data[name].empty
        assert list(data[name].columns) == list(frames[name].columns)


def test_failed_export_preserves_snapshot(frames, tmp_path, monkeypatch):
    path = snapshot.write_snapshot(frames, tmp_path / "snapshot.json")
    previous = path.read_bytes()
    with pytest.raises(ValueError, match="incomplets"):
        snapshot.write_snapshot({}, path)
    monkeypatch.setattr(snapshot, "MAX_BYTES", 1)
    with pytest.raises(ValueError, match="supérieur"):
        snapshot.write_snapshot(frames, path)
    assert path.read_bytes() == previous


def test_incompatible_version(frames, tmp_path):
    path = snapshot.write_snapshot(frames, tmp_path / "snapshot.json")
    payload = json.loads(path.read_text())
    payload["schema_version"] = 999
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="incompatible"):
        snapshot.load_snapshot(path)


def test_export_read_only(frames, tmp_path, monkeypatch):
    from unittest.mock import MagicMock

    connection = MagicMock()
    connection.__enter__.return_value = connection
    monkeypatch.setattr(export_demo, "get_connection", lambda: connection)
    monkeypatch.setattr(export_demo, "get_dashboard_data", lambda conn: {
        name: frames[name] for name in snapshot.ANALYTICS_QUERIES
    })
    monkeypatch.setattr(export_demo, "MONITORING_QUERIES", {
        name: lambda conn, name=name: frames[name] for name in snapshot.MONITORING_QUERIES
    })
    path = tmp_path / "snapshot.json"
    monkeypatch.setattr(snapshot, "SNAPSHOT_PATH", path)
    export_demo.export_demo()
    connection.execute.assert_called_once_with(
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
    )
    assert path.is_file()


def test_all_demo_pages_without_database(frames, tmp_path, monkeypatch):
    from dashboard import database

    def unexpected_connection():
        pytest.fail("Le mode démo ne doit pas ouvrir de connexion PostgreSQL")

    monkeypatch.setattr(database, "get_connection", unexpected_connection)
    monkeypatch.setenv("DASHBOARD_MODE", "demo")
    monkeypatch.setattr(snapshot, "SNAPSHOT_PATH",
                        snapshot.write_snapshot(frames, tmp_path / "snapshot.json"))
    app = AppTest.from_file("../streamlit_app.py", default_timeout=20).run()
    assert not app.exception
    assert "Mode démonstration" in app.info[0].value
    for page in range(1, 4):
        app.sidebar.button(key=f"navigate_{page}").click().run()
        assert not app.exception
        if page == 2:
            for period in ("Historique", "Par jour", "Dernier relevé"):
                app.radio(key="disrupted_routes_period").set_value(period).run()
                assert not app.exception
        if page == 3:
            assert any("État des pipelines" in item.value for item in app.subheader)
            for pipeline in ("validations", "disruptions"):
                app.selectbox(key="monitoring_pipeline").set_value(pipeline).run()
                assert not app.exception


def test_missing_snapshot(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHBOARD_MODE", "demo")
    monkeypatch.setattr(snapshot, "SNAPSHOT_PATH", tmp_path / "missing.json")
    app = AppTest.from_file("../streamlit_app.py", default_timeout=20).run()
    assert not app.exception
    assert "absent ou invalide" in app.error[0].value


def test_live_mode_still_uses_database(frames, monkeypatch):
    from unittest.mock import MagicMock
    from dashboard import database, queries
    import streamlit as st

    connection = MagicMock()
    get_connection = MagicMock(return_value=connection)
    get_data = MagicMock(return_value=frames)
    monkeypatch.setattr(database, "get_connection", get_connection)
    monkeypatch.setattr(queries, "get_dashboard_data", get_data)
    monkeypatch.delenv("DASHBOARD_MODE", raising=False)
    st.cache_data.clear()
    try:
        app = AppTest.from_file("../dashboard/app.py", default_timeout=20).run()
        assert not app.exception
        assert not any("Mode démonstration" in item.value for item in app.info)
        get_connection.assert_called_once()
        get_data.assert_called_once_with(connection.__enter__.return_value)
    finally:
        st.cache_data.clear()
