from datetime import datetime
from unittest.mock import MagicMock, Mock

import pandas as pd
import pytest

from pipeline.disruptions.load import load_disruptions


@pytest.fixture
def disruption_dataframes():
    return {
        "last_updated": "2026-12-19T12:00:00Z",
        "disruptions": pd.DataFrame({
            "prim_id": ["D1", "D2"],
            "title": ["Travaux", None],
            "message": ["Interruption", None],
            "cause": ["TRAVAUX", None],
            "severity": ["BLOQUANTE", "PERTURBEE"],
            "short_message": ["Travaux", None],
            "last_update": ["20261219T120000", None]
        }),
        "periods": pd.DataFrame({
            "prim_id": ["D1", "D2"],
            "period_begin": ["20261219T120000", None],
            "period_end": ["20261219T180000", None]
        }),
        "impacted_objects": pd.DataFrame({
            "prim_id": ["L1", "S1"],
            "name": ["Ligne", None],
            "type": ["line", "stop_point"],
            "mode": ["Bus", "Bus"],
            "network_id": ["N1", None]
        }),
        "relations": pd.DataFrame({
            "disruption_prim_id": ["D1", "D1", "D2"],
            "impacted_object_prim_id": ["L1", "S1", "L1"]
        })
    }


def _query_results():
    return [
        Mock(**{"fetchone.return_value": (identifier,) if identifier is not None else None})
        for identifier in (10, 21, 22, None, None, 31, 32, None, None, None)
    ]


@pytest.fixture
def connection():
    conn = MagicMock()
    conn.execute.side_effect = _query_results()
    return conn


def _assert_transaction_error(connection, error):
    args = connection.transaction.return_value.__exit__.call_args.args
    assert args[0] is type(error)
    assert args[1] is error


def test_load_snapshot(connection, disruption_dataframes):
    load_disruptions(connection, disruption_dataframes)

    queries = [" ".join(call.args[0].split()) for call in connection.execute.call_args_list]
    params = [call.args[1] for call in connection.execute.call_args_list]

    assert [query.split()[2] for query in queries] == [
        "disruption_snapshots",
        "disruptions", "disruptions",
        "disruption_periods", "disruption_periods",
        "impacted_objects", "impacted_objects",
        "disruption_impacted_objects", "disruption_impacted_objects",
        "disruption_impacted_objects"
    ]
    assert "ON CONFLICT (source_updated_at) DO NOTHING" in queries[0]
    assert all("ON CONFLICT DO NOTHING" in query for query in queries[-3:])
    assert params == [
        ("2026-12-19T12:00:00Z",),
        (10, "D1", "Travaux", "Interruption", "TRAVAUX", "BLOQUANTE", "Travaux", "20261219T120000"),
        (10, "D2", None, None, None, "PERTURBEE", None, None),
        (21, datetime(2026, 12, 19, 12), datetime(2026, 12, 19, 18)),
        (22, None, None),
        (10, "L1", "Ligne", "line", "Bus", "N1"),
        (10, "S1", None, "stop_point", "Bus", None),
        (21, 31), (21, 32), (22, 31)
    ]

    connection.transaction.assert_called_once_with()
    connection.transaction.return_value.__exit__.assert_called_once_with(None, None, None)
    connection.close.assert_not_called()


def test_duplicate_snapshot(connection, disruption_dataframes):
    connection.execute.side_effect = [Mock(**{"fetchone.return_value": None})]

    load_disruptions(connection, disruption_dataframes)

    connection.execute.assert_called_once()
    connection.transaction.return_value.__exit__.assert_called_once_with(None, None, None)


@pytest.mark.parametrize("timestamp", [None, float("nan")])
def test_missing_snapshot_timestamp(connection, disruption_dataframes, timestamp):
    disruption_dataframes["last_updated"] = timestamp

    with pytest.raises(ValueError, match="Date de mise a jour PRIM manquante") as error:
        load_disruptions(connection, disruption_dataframes)

    connection.execute.assert_not_called()
    _assert_transaction_error(connection, error.value)


@pytest.mark.parametrize("column", ["disruption_prim_id", "impacted_object_prim_id"])
def test_missing_relation_reference(connection, disruption_dataframes, column):
    disruption_dataframes["relations"].loc[0, column] = "UNKNOWN"

    with pytest.raises(KeyError) as error:
        load_disruptions(connection, disruption_dataframes)

    assert connection.execute.call_count == 7
    _assert_transaction_error(connection, error.value)


@pytest.mark.parametrize("failed_query", [0, 1, 3, 5, 7])
def test_snapshot_database_failure(connection, disruption_dataframes, failed_query):
    failure = RuntimeError("Erreur PostgreSQL simulee")
    results = _query_results()
    results[failed_query] = failure
    connection.execute.side_effect = results

    with pytest.raises(RuntimeError, match="Erreur PostgreSQL simulee") as error:
        load_disruptions(connection, disruption_dataframes)

    assert connection.execute.call_count == failed_query + 1
    _assert_transaction_error(connection, error.value)


def test_invalid_period(connection, disruption_dataframes):
    disruption_dataframes["periods"].loc[0, "period_begin"] = "invalid"

    with pytest.raises(ValueError) as error:
        load_disruptions(connection, disruption_dataframes)

    assert connection.execute.call_count == 3
    _assert_transaction_error(connection, error.value)
