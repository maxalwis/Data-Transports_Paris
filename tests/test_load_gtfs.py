from unittest.mock import MagicMock, Mock

import pandas as pd
import pytest

from pipeline.gtfs import load as gtfs_load


EXPECTED_COLUMNS = {
    "routes": [
        "route_id", "agency_id", "route_short_name", "route_long_name",
        "route_type", "route_color", "route_text_color"
    ],
    "stops": [
        "stop_id", "stop_name", "stop_lon", "stop_lat", "location_type",
        "parent_station", "wheelchair_boarding"
    ],
    "trips": [
        "trip_id", "route_id", "service_id", "trip_headsign", "direction_id",
        "shape_id", "wheelchair_accessible", "bikes_allowed"
    ],
    "stop_times": [
        "trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time",
        "pickup_type", "drop_off_type", "timepoint"
    ]
}

EXPECTED_QUERIES = [
    "TRUNCATE TABLE stop_times, trips, stops, routes",
    "ALTER TABLE stop_times DROP CONSTRAINT stop_times_pkey, "
    "DROP CONSTRAINT stop_times_trip_id_fkey, "
    "DROP CONSTRAINT stop_times_stop_id_fkey",
    "ALTER TABLE stop_times ADD CONSTRAINT stop_times_pkey "
    "PRIMARY KEY (trip_id, stop_sequence)",
    "ALTER TABLE stop_times ADD CONSTRAINT stop_times_trip_id_fkey "
    "FOREIGN KEY (trip_id) REFERENCES trips(trip_id), "
    "ADD CONSTRAINT stop_times_stop_id_fkey "
    "FOREIGN KEY (stop_id) REFERENCES stops(stop_id)"
]


@pytest.fixture
def gtfs_dataframes():
    # L'ordre de ce dictionnaire ne doit pas determiner l'ordre de chargement.
    return {
        table: pd.DataFrame({column: ["test"] for column in columns})
        for table, columns in reversed(list(EXPECTED_COLUMNS.items()))
    }


@pytest.fixture
def database(monkeypatch):
    connection = MagicMock()
    loader = Mock()
    connection.attach_mock(loader, "load")
    monkeypatch.setattr(gtfs_load, "load_dataframe", loader)
    return connection


def test_load_gtfs_tables(database, gtfs_dataframes):
    gtfs_load.load_tables(database, gtfs_dataframes)

    assert [" ".join(call.args[0].split()) for call in database.execute.call_args_list] == EXPECTED_QUERIES
    assert [call[0] for call in database.mock_calls] == [
        "transaction", "transaction().__enter__",
        "execute", "execute",
        "load", "load", "load", "load",
        "execute", "execute",
        "transaction().__exit__"
    ]
    assert [call.args[2] for call in database.load.call_args_list] == list(EXPECTED_COLUMNS)
    for call in database.load.call_args_list:
        connection, df, table, columns = call.args
        assert connection is database
        assert df is gtfs_dataframes[table]
        assert columns == EXPECTED_COLUMNS[table]

    database.transaction.return_value.__exit__.assert_called_once_with(None, None, None)
    database.close.assert_not_called()


LOAD_STEPS = [
    "truncate", "drop_constraints", "routes", "stops", "trips", "stop_times",
    "rebuild_pk", "rebuild_fk"
]


@pytest.mark.parametrize("failed_step", LOAD_STEPS)
def test_load_gtfs_failure(database, gtfs_dataframes, failed_step):
    failure = RuntimeError("Erreur PostgreSQL simulee")
    events = []
    sql_steps = iter(["truncate", "drop_constraints", "rebuild_pk", "rebuild_fk"])

    def execute_step(step):
        events.append(step)
        if step == failed_step:
            raise failure

    database.execute.side_effect = lambda query: execute_step(next(sql_steps))
    database.load.side_effect = lambda conn, df, table, columns: execute_step(table)

    with pytest.raises(RuntimeError, match="Erreur PostgreSQL simulee") as error:
        gtfs_load.load_tables(database, gtfs_dataframes)

    assert error.value is failure
    assert events == LOAD_STEPS[:LOAD_STEPS.index(failed_step) + 1]
    exit_args = database.transaction.return_value.__exit__.call_args.args
    assert exit_args[0] is RuntimeError
    assert exit_args[1] is failure
    database.close.assert_not_called()


def test_missing_gtfs_dataframe(database, gtfs_dataframes):
    gtfs_dataframes.pop("stops")

    with pytest.raises(KeyError, match="stops") as error:
        gtfs_load.load_tables(database, gtfs_dataframes)

    assert database.execute.call_count == 2
    assert database.load.call_count == 1
    assert database.load.call_args.args[2] == "routes"
    exit_args = database.transaction.return_value.__exit__.call_args.args
    assert exit_args[0] is KeyError
    assert exit_args[1] is error.value
