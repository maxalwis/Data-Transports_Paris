import os
import json
from pathlib import Path
from pipeline.common.monitoring import monitor_run
import subprocess
import logging
from tempfile import TemporaryDirectory


def run_dbt(selector, pipeline_name=None):
    """Surveille une execution dbt."""

    with monitor_run(pipeline_name or selector, "dbt") as metrics:
        metrics["selector"] = selector
        execute_dbt(selector, metrics)


def execute_dbt(selector, metrics):
    """Execute les modeles et les tests dbt selectionnes."""

    logger = logging.getLogger(__name__)

    command = [
        "/opt/airflow/dbt-venv/bin/dbt",
        "build",
        "--project-dir", "/app/dbt",
        "--profiles-dir", "/app/dbt",
        "--select", selector
    ]

    logger.info("Execution de dbt : %s", selector)

    with TemporaryDirectory(prefix="dbt-") as directory:
        env = os.environ.copy()
        env["DBT_LOG_PATH"] = os.path.join(directory, "logs")
        env["DBT_TARGET_PATH"] = os.path.join(directory, "target")

        with subprocess.Popen(
            command,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        ) as process:

            line = process.stdout.readline()

            while line:
                logger.info("%s", line.rstrip())
                line = process.stdout.readline()

            return_code = process.wait()

            metrics["return_code"] = return_code

            results_path = Path(
                directory, "target", "run_results.json"
            )

            try:
                results = json.loads(results_path.read_text())
                statuses = {}

                for result in results.get("results", []):
                    if result.get("unique_id", "").startswith("test."):
                        status = result.get("status", "unknown")
                        statuses[status] = statuses.get(status, 0) + 1

                metrics["test_status_counts"] = statuses
                metrics["tests_total"] = sum(statuses.values())
                metrics["artifact_available"] = True

            except (OSError, ValueError):
                metrics["artifact_available"] = False

            if return_code != 0:
                raise RuntimeError(
                    f"dbt a echoue avec le code {return_code}"
                )

    logger.info("Execution de dbt terminee avec succes.")
