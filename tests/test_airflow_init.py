"""Tests du bootstrap Airflow et dbt sans serveur ni base de donnees."""

import os
from pathlib import Path
import subprocess

import pytest


INIT_SCRIPT = (
    Path(__file__).resolve().parents[1] / "orchestration" / "init_airflow.sh"
)
DBT_COMMAND = "dbt build --project-dir /app/dbt --profiles-dir /app/dbt"
POOL_COMMAND = "airflow pools set transport_db 1 Serialise les taches ETL et dbt"


@pytest.fixture
def fake_cli(tmp_path):
    """Simule les CLI Airflow et dbt et enregistre leurs commandes."""
    for name in ("airflow", "dbt"):
        executable = tmp_path / name
        executable.write_text(
            '#!/bin/sh\n'
            'name=${0##*/}\n'
            'printf "%s %s\\n" "$name" "$*" >> "$INIT_TEST_LOG"\n'
            'case "$name $*" in\n'
            '    "$INIT_TEST_FAIL"*) exit 7 ;;\n'
            'esac\n'
        )
        executable.chmod(0o755)
    log = tmp_path / "commands.log"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "DBT_EXECUTABLE": str(tmp_path / "dbt"),
        "INIT_TEST_LOG": str(log),
        "INIT_TEST_FAIL": "no failure",
    }
    return env, log


def test_init_airflow_migrates_before_creating_pool_and_building_dbt(fake_cli):
    env, log = fake_cli

    result = subprocess.run(["bash", str(INIT_SCRIPT)], env=env)

    assert result.returncode == 0
    assert log.read_text().splitlines() == [
        "airflow db migrate",
        POOL_COMMAND,
        DBT_COMMAND,
    ]


def test_init_airflow_stops_if_migration_fails(fake_cli):
    env, log = fake_cli
    env["INIT_TEST_FAIL"] = "airflow db migrate"

    result = subprocess.run(["bash", str(INIT_SCRIPT)], env=env)

    assert result.returncode == 7
    assert log.read_text().splitlines() == ["airflow db migrate"]


def test_init_airflow_stops_if_pool_creation_fails(fake_cli):
    env, log = fake_cli
    env["INIT_TEST_FAIL"] = "airflow pools set"

    result = subprocess.run(["bash", str(INIT_SCRIPT)], env=env)

    assert result.returncode == 7
    assert log.read_text().splitlines() == [
        "airflow db migrate",
        POOL_COMMAND,
    ]


def test_init_airflow_fails_if_dbt_build_fails(fake_cli):
    env, log = fake_cli
    env["INIT_TEST_FAIL"] = "dbt build"

    result = subprocess.run(["bash", str(INIT_SCRIPT)], env=env)

    assert result.returncode == 7
    assert log.read_text().splitlines() == [
        "airflow db migrate",
        POOL_COMMAND,
        DBT_COMMAND,
    ]
