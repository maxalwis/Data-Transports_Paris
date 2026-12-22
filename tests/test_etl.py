import pandas as pd
import pytest
from unittest.mock import MagicMock, Mock

from pipeline.gtfs import etl as gtfs
from pipeline.validations import etl as validations
from pipeline.disruptions import etl as disruptions
from pipeline.utils import measure_time


@pytest.mark.parametrize("data", [None, pd.DataFrame()])
def test_gtfs_invalid_extraction(monkeypatch, data):
    connection = Mock()

    monkeypatch.setattr(gtfs, "extract_file", lambda filename: data)
    monkeypatch.setattr(gtfs, "get_connection", connection)

    with pytest.raises(ValueError, match="Extraction GTFS"):
        gtfs.execute_pipeline({})

    connection.assert_not_called()


@pytest.fixture
def gtfs_dataframes():
    return {
        "routes": pd.DataFrame({"route_id": ["R1"]}),
        "stops": pd.DataFrame({"stop_id": ["S1"]}),
        "trips": pd.DataFrame({"trip_id": ["T1"], "route_id": ["R1"]}),
        "stop_times": pd.DataFrame({
            "trip_id": ["T1"],
            "stop_id": ["S1"],
            "stop_sequence": [1],
            "pickup_type": [0],
            "drop_off_type": [0],
            "timepoint": [1],
            "pickup_booking_rule_id": ["A"],
            "drop_off_booking_rule_id": ["B"]
        })
    }


@pytest.fixture
def gtfs_database(monkeypatch, gtfs_dataframes):
    database = MagicMock()

    monkeypatch.setattr(
        gtfs, "extract_file",
        lambda filename: gtfs_dataframes[filename.removesuffix(".txt")]
    )
    monkeypatch.setattr(gtfs, "get_connection", database.connect)
    monkeypatch.setattr(gtfs, "load_tables", database.load)
    monkeypatch.setattr(gtfs, "verify_gtfs", database.verify)

    return database


def test_gtfs_successful_pipeline(gtfs_database):
    metrics = {}
    gtfs.execute_pipeline(metrics)

    assert metrics["checks_total"] == metrics["checks_passed"] == 7
    assert len(metrics["quality"]["key_checks"]) == 7
    assert metrics["rows"] == {
        "routes": 1, "stops": 1, "trips": 1, "stop_times": 1
    }
    assert metrics["row_count_type"] == "verified"

    assert [call[0] for call in gtfs_database.mock_calls] == [
        "connect",
        "connect().transaction",
        "connect().transaction().__enter__",
        "load",
        "verify",
        "connect().transaction().__exit__",
        "connect().close"
    ]

    loaded_data = gtfs_database.load.call_args.args[1]
    assert str(loaded_data["stop_times"]["stop_sequence"].dtype) == "uint16"
    assert gtfs_database.verify.call_args.args[1] is loaded_data
    transaction = gtfs_database.connect.return_value.transaction.return_value
    transaction.__exit__.assert_called_once_with(None, None, None)


@pytest.mark.parametrize("invalid_key", ["primary", "foreign"])
def test_gtfs_invalid_keys(gtfs_database, gtfs_dataframes, invalid_key):
    if invalid_key == "primary":
        gtfs_dataframes["routes"] = pd.DataFrame({"route_id": ["R1", "R1"]})
    else:
        gtfs_dataframes["stop_times"]["stop_id"] = "UNKNOWN"

    metrics = {}
    with pytest.raises(ValueError, match="Les validations GTFS ont echoue"):
        gtfs.execute_pipeline(metrics)

    assert metrics["checks_total"] == 7
    assert metrics["checks_passed"] == 6
    gtfs_database.connect.assert_not_called()


@pytest.mark.parametrize("failed_step", ["load", "verify"])
def test_gtfs_database_failure(gtfs_database, failed_step):
    failure = RuntimeError("Erreur PostgreSQL simulee")
    getattr(gtfs_database, failed_step).side_effect = failure

    metrics = {}
    with pytest.raises(RuntimeError, match="Erreur PostgreSQL simulee"):
        gtfs.execute_pipeline(metrics)

    connection = gtfs_database.connect.return_value
    exit_args = connection.transaction.return_value.__exit__.call_args.args
    assert exit_args[0] is RuntimeError
    assert exit_args[1] is failure
    connection.close.assert_called_once_with()
    assert "rows" not in metrics
    assert "row_count_type" not in metrics

    if failed_step == "load":
        gtfs_database.verify.assert_not_called()


@pytest.mark.parametrize("data", [None, pd.DataFrame()])
def test_validations_invalid_extraction(monkeypatch, data):
    connection = Mock()

    monkeypatch.setattr(validations, "extract_validations", lambda: data)
    monkeypatch.setattr(validations, "get_connection", connection)

    with pytest.raises(ValueError, match="Extraction des validations"):
        validations.execute_pipeline({})

    connection.assert_not_called()


@pytest.mark.parametrize("data", [None, pd.DataFrame()])
def test_rail_validations_empty(monkeypatch, data):
    connection = Mock()

    monkeypatch.setattr(
        validations,
        "extract_validations",
        lambda: pd.DataFrame({"nb_vald": [100]})
    )
    monkeypatch.setattr(
        validations,
        "extract_rail_validations",
        lambda: data
    )
    monkeypatch.setattr(validations, "get_connection", connection)

    with pytest.raises(ValueError, match="validations ferrees"):
        validations.execute_pipeline({})

    connection.assert_not_called()


@pytest.fixture
def validations_database(monkeypatch):
    surface = pd.DataFrame({
        "libelle_ligne": ["A", "A", None],
        "nb_vald": [100, 100, 200]
    })
    rail = pd.DataFrame({
        "libelle_arret": ["Gare", "Gare", "Station"],
        "nb_vald": pd.Series([50, 50, pd.NA], dtype="Int64"),
        "nb_vald_raw": ["50", "50", "ND"]
    })
    database = MagicMock()

    monkeypatch.setattr(validations, "extract_validations", lambda: surface)
    monkeypatch.setattr(validations, "extract_rail_validations", lambda: rail)
    monkeypatch.setattr(validations, "get_connection", database.connect)
    monkeypatch.setattr(validations, "load_validations", database.load_surface)
    monkeypatch.setattr(validations, "load_rail_validations", database.load_rail)
    monkeypatch.setattr(validations, "verify_validations", database.verify_surface)
    monkeypatch.setattr(validations, "verify_rail_validations", database.verify_rail)

    return database


def test_validations_successful_pipeline(validations_database):
    metrics = {}
    validations.execute_pipeline(metrics)

    assert metrics["quality"] == {
        "validations": {
            "missing_values": {"libelle_ligne": 1, "nb_vald": 0},
            "duplicate_rows": 1
        },
        "validations_rail": {
            "missing_values": {"libelle_arret": 0, "nb_vald": 1, "nb_vald_raw": 0},
            "duplicate_rows": 1,
            "non_numeric_validations": 1
        }
    }
    assert metrics["rows"] == {"validations": 3, "validations_rail": 3}
    assert metrics["row_count_type"] == "verified"

    assert [call[0] for call in validations_database.mock_calls] == [
        "connect",
        "connect().transaction",
        "connect().transaction().__enter__",
        "load_surface",
        "load_rail",
        "verify_surface",
        "verify_rail",
        "connect().transaction().__exit__",
        "connect().close"
    ]

    surface = validations_database.load_surface.call_args.args[1]
    rail = validations_database.load_rail.call_args.args[1]
    assert validations_database.verify_surface.call_args.args[1] is surface
    assert validations_database.verify_rail.call_args.args[1] is rail
    transaction = validations_database.connect.return_value.transaction.return_value
    transaction.__exit__.assert_called_once_with(None, None, None)


@pytest.mark.parametrize("failed_step", [
    "load_surface", "load_rail", "verify_surface", "verify_rail"
])
def test_validations_database_failure(validations_database, failed_step):
    failure = RuntimeError("Erreur PostgreSQL simulee")
    getattr(validations_database, failed_step).side_effect = failure

    metrics = {}
    with pytest.raises(RuntimeError, match="Erreur PostgreSQL simulee"):
        validations.execute_pipeline(metrics)

    connection = validations_database.connect.return_value
    exit_args = connection.transaction.return_value.__exit__.call_args.args
    assert exit_args[0] is RuntimeError
    assert exit_args[1] is failure
    connection.close.assert_called_once_with()
    assert "rows" not in metrics
    assert "row_count_type" not in metrics

    steps = ["load_surface", "load_rail", "verify_surface", "verify_rail"]
    for step in steps[steps.index(failed_step) + 1:]:
        getattr(validations_database, step).assert_not_called()


def test_disruptions_download_failure(monkeypatch):
    connection = Mock()

    monkeypatch.setattr(disruptions, "download_disruptions", lambda: False)
    monkeypatch.setattr(disruptions, "get_connection", connection)

    with pytest.raises(ValueError, match="Telechargement"):
        disruptions.execute_pipeline({})

    connection.assert_not_called()


def test_measure_time_returns_result():
    assert measure_time("Addition", lambda a, b: a + b, 2, 3) == 5


def test_measure_time_propagates_error():
    function = Mock(side_effect=ValueError("Erreur"))

    with pytest.raises(ValueError, match="Erreur"):
        measure_time("Test", function)
