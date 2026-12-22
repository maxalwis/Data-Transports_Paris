from unittest.mock import Mock

import pytest

from dashboard import database as dashboard_database
from database import connection as pipeline_database
from ingestion import download_disruptions as prim


@pytest.mark.parametrize("module", [dashboard_database, pipeline_database])
@pytest.mark.parametrize("host, port", [("localhost", "5433"), ("postgres", "5432")])
def test_database_connection_uses_current_environment(monkeypatch, module, host, port):
    monkeypatch.setenv("DB_HOST", host)
    monkeypatch.setenv("DB_PORT", port)
    monkeypatch.setenv("DB_NAME", "test_transport")
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "test_password")
    # Une ancienne configuration ne doit plus ecraser DB_HOST.
    monkeypatch.setenv("DB_HOST_DOCKER", "ancien-hote")

    connect = Mock()
    load_dotenv = Mock()
    monkeypatch.setattr(module.psycopg, "connect", connect)
    monkeypatch.setattr(module, "load_dotenv", load_dotenv)

    assert module.get_connection() is connect.return_value

    load_dotenv.assert_called_once_with(override=False)
    connect.assert_called_once_with(
        host=host,
        port=port,
        dbname="test_transport",
        user="test_user",
        password="test_password"
    )


def test_prim_requires_token_only_when_called(monkeypatch):
    monkeypatch.delenv("PRIM_API_KEY", raising=False)
    monkeypatch.setattr(prim, "load_dotenv", Mock())
    request = Mock()
    monkeypatch.setattr(prim.requests, "get", request)

    with pytest.raises(ValueError, match="Jeton PRIM introuvable"):
        prim.download_disruptions()

    request.assert_not_called()
