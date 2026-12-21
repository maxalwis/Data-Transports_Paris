from unittest.mock import MagicMock

import pytest

from pipeline.common.verify import verify_table


def test_verify_table_success():
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (100,)

    verify_table(conn, "routes", 100)

    cursor.execute.assert_called_once()


def test_verify_table_failure():
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (90,)

    with pytest.raises(ValueError, match="90 lignes trouvees"):
        verify_table(conn, "routes", 100)
