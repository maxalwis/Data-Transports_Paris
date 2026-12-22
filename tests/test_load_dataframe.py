"""Tests de la serialisation CSV et du nettoyage du fichier temporaire."""

import csv
import io
from unittest.mock import MagicMock

import pandas as pd
import pytest

from pipeline.common import load


@pytest.mark.parametrize("failure", [False, True])
def test_load_dataframe_copies_selected_columns_and_cleans_up(
    monkeypatch, tmp_path, failure
):
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    copy = cursor.copy.return_value.__enter__.return_value
    df = pd.DataFrame({
        "name": ['Gare, Paris', 'Station "A"'],
        "id": [1, 2],
        "unused": ["x", "y"],
    })
    named_temp = load.tempfile.NamedTemporaryFile
    monkeypatch.setattr(
        load.tempfile, "NamedTemporaryFile",
        lambda **kwargs: named_temp(dir=tmp_path, **kwargs),
    )

    if failure:
        copy.write.side_effect = RuntimeError("Erreur COPY")
        with pytest.raises(RuntimeError, match="Erreur COPY"):
            load.load_dataframe(conn, df, "routes", ["id", "name"])
    else:
        load.load_dataframe(conn, df, "routes", ["id", "name"])
        csv_data = "".join(call.args[0] for call in copy.write.call_args_list)
        assert list(csv.reader(io.StringIO(csv_data))) == [
            ["1", "Gare, Paris"], ["2", 'Station "A"']
        ]

    query = cursor.copy.call_args.args[0]
    assert query.as_string() == (
        'COPY "routes" ("id", "name") FROM STDIN WITH (FORMAT CSV)'
    )
    copy.write.assert_called()
    assert list(tmp_path.iterdir()) == []
