import os
import subprocess
import logging
from tempfile import TemporaryDirectory


def run_dbt(selector):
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

            if return_code != 0:
                raise RuntimeError(
                    f"dbt a echoue avec le code {return_code}"
                )

    logger.info("Execution de dbt terminee avec succes.")
