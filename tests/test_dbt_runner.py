"""Tests du lancement et de la collecte des resultats dbt."""

import io
import json
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest

from pipeline.common import dbt_runner


@pytest.mark.parametrize("pipeline_name", ["gtfs", None])
def test_run_dbt_records_selector(monkeypatch, pipeline_name):
    monitor = MagicMock()
    metrics = {}
    monitor.return_value.__enter__.return_value = metrics
    execute = Mock()
    monkeypatch.setattr(dbt_runner, "monitor_run", monitor)
    monkeypatch.setattr(dbt_runner, "execute_dbt", execute)

    selector = "path:models/staging/gtfs+"
    dbt_runner.run_dbt(selector, pipeline_name)

    monitor.assert_called_once_with(pipeline_name or selector, "dbt")
    assert metrics == {"selector": selector}
    execute.assert_called_once_with(selector, metrics)


@pytest.mark.parametrize(
    "return_code, artifact, expected",
    [
        (0, {"results": [
            {"unique_id": "model.transport.stg_routes", "status": "success"},
            {"unique_id": "test.transport.first", "status": "pass"},
            {"unique_id": "test.transport.second", "status": "pass"},
        ]}, {"artifact_available": True, "tests_total": 2,
             "test_status_counts": {"pass": 2}}),
        (1, {"results": [
            {"unique_id": "test.transport.invalid", "status": "fail"},
            {"unique_id": "test.transport.other"},
        ]}, {"artifact_available": True, "tests_total": 2,
             "test_status_counts": {"fail": 1, "unknown": 1}}),
        (0, None, {"artifact_available": False}),
        (0, "invalid json", {"artifact_available": False}),
    ],
)
def test_execute_dbt_metrics(monkeypatch, return_code, artifact, expected):
    process = MagicMock()
    process.__enter__.return_value = process
    process.stdout = io.StringIO("Execution dbt simulee\n")
    process.wait.return_value = return_code

    def fake_popen(command, *, env, **kwargs):
        if artifact is not None:
            target = Path(env["DBT_TARGET_PATH"])
            target.mkdir()
            content = (
                json.dumps(artifact) if isinstance(artifact, dict) else artifact
            )
            (target / "run_results.json").write_text(content)
        return process

    popen = Mock(side_effect=fake_popen)
    monkeypatch.setattr(dbt_runner.subprocess, "Popen", popen)
    monkeypatch.setenv("DBT_TARGET_PATH", "/original/target")

    selector = "path:models/staging/gtfs+"
    metrics = {}
    if return_code:
        with pytest.raises(RuntimeError, match="dbt a echoue avec le code 1"):
            dbt_runner.execute_dbt(selector, metrics)
    else:
        dbt_runner.execute_dbt(selector, metrics)

    assert metrics == {"return_code": return_code, **expected}
    popen.assert_called_once()
    assert popen.call_args.args[0] == [
        "/opt/airflow/dbt-venv/bin/dbt", "build",
        "--project-dir", "/app/dbt", "--profiles-dir", "/app/dbt",
        "--select", selector,
    ]
    env = popen.call_args.kwargs["env"]
    assert Path(env["DBT_LOG_PATH"]).parent == Path(env["DBT_TARGET_PATH"]).parent
    assert not Path(env["DBT_TARGET_PATH"]).parent.exists()
    assert dbt_runner.os.environ["DBT_TARGET_PATH"] == "/original/target"
