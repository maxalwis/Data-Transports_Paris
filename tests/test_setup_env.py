"""Tests de l'initialisation locale sans Docker."""

import os
import re
import stat
from pathlib import Path

import pytest

from scripts.setup_env import setup_env


TEMPLATE = Path(__file__).resolve().parents[1] / ".env.example"


def read_config(path):
    return dict(
        line.split("=", 1)
        for line in path.read_text().splitlines()
        if line and not line.startswith("#")
    )


def test_setup_env_creates_private_config(tmp_path):
    template = tmp_path / ".env.example"
    template.write_bytes(TEMPLATE.read_bytes())

    assert setup_env(tmp_path) is True

    env_path = tmp_path / ".env"
    values = read_config(env_path)
    defaults = read_config(template)
    secret_keys = ("DB_PASSWORD", "AIRFLOW_DB_PASSWORD", "AIRFLOW_JWT_SECRET")

    for key in secret_keys:
        assert re.fullmatch(r"[a-f0-9]{64}", values[key])
    assert len({values[key] for key in secret_keys}) == len(secret_keys)
    assert values["AIRFLOW_UID"] == str(os.getuid())
    assert values["PRIM_API_KEY"] == ""
    assert values.keys() == defaults.keys()
    for key in defaults:
        if key not in (*secret_keys, "AIRFLOW_UID"):
            assert values[key] == defaults[key]
    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600
    assert template.read_bytes() == TEMPLATE.read_bytes()


def test_setup_env_preserves_existing_config(tmp_path):
    env_path = tmp_path / ".env"
    original = b"DB_PASSWORD=existing\nPRIM_API_KEY=existing\n"
    env_path.write_bytes(original)

    assert setup_env(tmp_path) is False
    assert env_path.read_bytes() == original


def test_setup_env_generates_different_secrets_per_installation(tmp_path):
    configs = []
    for name in ("first", "second"):
        project = tmp_path / name
        project.mkdir()
        (project / ".env.example").write_bytes(TEMPLATE.read_bytes())
        assert setup_env(project) is True
        configs.append(read_config(project / ".env"))

    for key in ("DB_PASSWORD", "AIRFLOW_DB_PASSWORD", "AIRFLOW_JWT_SECRET"):
        assert configs[0][key] != configs[1][key]


def test_setup_env_rejects_incomplete_template(tmp_path):
    (tmp_path / ".env.example").write_text("DB_PASSWORD=change_me\n")

    with pytest.raises(ValueError, match="AIRFLOW_JWT_SECRET"):
        setup_env(tmp_path)

    assert not (tmp_path / ".env").exists()
