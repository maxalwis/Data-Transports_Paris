import pandas as pd
import pytest
from unittest.mock import Mock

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


@pytest.mark.parametrize("data", [None, pd.DataFrame()])
def test_validations_invalid_extraction(monkeypatch, data):
    connection = Mock()

    monkeypatch.setattr(validations, "extract_validations", lambda: data)
    monkeypatch.setattr(validations, "get_connection", connection)

    with pytest.raises(ValueError, match="Extraction des validations"):
        validations.execute_pipeline({})

    connection.assert_not_called()


def test_rail_validations_empty(monkeypatch):
    connection = Mock()

    monkeypatch.setattr(
        validations,
        "extract_validations",
        lambda: pd.DataFrame({"nb_vald": [100]})
    )
    monkeypatch.setattr(
        validations,
        "extract_rail_validations",
        lambda: pd.DataFrame()
    )
    monkeypatch.setattr(validations, "get_connection", connection)

    with pytest.raises(ValueError, match="validations ferrees"):
        validations.execute_pipeline({})

    connection.assert_not_called()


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
