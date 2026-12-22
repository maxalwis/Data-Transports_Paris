"""Tests des metriques et des statuts du monitoring."""

from unittest.mock import MagicMock, Mock

import pytest

from pipeline.common import monitoring


@pytest.fixture
def fake_monitor(monkeypatch):
    start = Mock(return_value=42)
    finish = Mock()
    monkeypatch.setattr(monitoring, "start_run", start)
    monkeypatch.setattr(monitoring, "finish_run", finish)
    monkeypatch.setattr(
        monitoring, "perf_counter", Mock(side_effect=[10.0, 12.0])
    )
    return start, finish


def test_monitor_run_success(fake_monitor):
    start, finish = fake_monitor

    with monitoring.monitor_run("gtfs") as metrics:
        metrics["rows"] = 10

    start.assert_called_once_with("gtfs", "etl")
    finish.assert_called_once_with(42, "SUCCESS", 2.0, {"rows": 10})


@pytest.mark.parametrize("monitoring_failure", [False, True])
def test_monitor_run_preserves_original_error(fake_monitor, monitoring_failure):
    start, finish = fake_monitor
    error = ValueError("x" * 2100)
    if monitoring_failure:
        finish.side_effect = RuntimeError("Erreur monitoring")

    with pytest.raises(ValueError) as caught:
        with monitoring.monitor_run("disruptions", "dbt") as metrics:
            metrics["rows"] = 3
            raise error

    assert caught.value is error
    start.assert_called_once_with("disruptions", "dbt")
    finish.assert_called_once_with(42, "FAILED", 2.0, {"rows": 3}, "x" * 2000)


def test_start_run_insert(monkeypatch):
    connect = MagicMock()
    conn = connect.return_value.__enter__.return_value
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (42,)
    monkeypatch.setattr(monitoring, "get_connection", connect)

    assert monitoring.start_run("gtfs", "etl") == 42
    query, params = cursor.execute.call_args.args
    assert "INSERT INTO monitoring.pipeline_runs" in query
    assert params == ("gtfs", "etl")


def test_finish_run_update(monkeypatch):
    connect = MagicMock()
    conn = connect.return_value.__enter__.return_value
    cursor = conn.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(monitoring, "get_connection", connect)

    monitoring.finish_run(42, "SUCCESS", 1.2345, {"rows": 10})

    query, params = cursor.execute.call_args.args
    assert "UPDATE monitoring.pipeline_runs" in query
    assert params[:2] == (1.23, "SUCCESS")
    assert params[2].obj == {"rows": 10}
    assert params[3:] == (None, 42)
