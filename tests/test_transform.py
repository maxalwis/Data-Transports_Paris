import pandas as pd
import pytest

from transformations.transform import (
    optimize_dtypes_stop_times,
    validate_primary_key,
    validate_foreign_key,
    validate_composite_primary_key
)


@pytest.mark.parametrize("values, expected", [
    ([1, 2, 3], True),
    ([1, 1, 2], False),
    ([1, None, 3], False)
])
def test_primary_key(values, expected):
    df = pd.DataFrame({"id": values})

    assert validate_primary_key(df, "id") is expected


def test_primary_key_missing_column():
    df = pd.DataFrame({"name": ["Paris"]})

    assert validate_primary_key(df, "id") is False


def test_primary_key_quality_metrics():
    df = pd.DataFrame({"id": [1, 1, 2]})
    quality = {}

    validate_primary_key(df, "id", quality)

    assert quality["duplicate_rows"] == 1
    assert quality["missing_values"]["id"] == 0


@pytest.mark.parametrize("values, expected", [
    ([1, 2, 1], True),
    ([1, 99], False),
    ([1, None], False)
])
def test_foreign_key(values, expected):
    df = pd.DataFrame({"route_id": values})
    reference = pd.DataFrame({"id": [1, 2, 3]})

    assert validate_foreign_key(
        df, "route_id", reference, "id"
    ) is expected


@pytest.mark.parametrize("rows, expected", [
    ([(1, 1), (1, 2), (2, 1)], True),
    ([(1, 1), (1, 1)], False),
    ([(1, None), (2, 1)], False)
])
def test_composite_primary_key(rows, expected):
    df = pd.DataFrame(
        rows,
        columns=["trip_id", "stop_sequence"]
    )

    assert validate_composite_primary_key(
        df, ["trip_id", "stop_sequence"]
    ) is expected


def test_optimize_dtypes():
    df = pd.DataFrame({
        "pickup_type": [0, 1],
        "drop_off_type": [0, 1],
        "timepoint": [0, 1],
        "stop_sequence": [1, 300],
        "pickup_booking_rule_id": ["A", "B"],
        "drop_off_booking_rule_id": ["A", "B"]
    })

    result = optimize_dtypes_stop_times(df)

    for column in ["pickup_type", "drop_off_type", "timepoint"]:
        assert str(result[column].dtype) == "uint8"

    assert str(result["stop_sequence"].dtype) == "uint16"
    assert result["stop_sequence"].tolist() == [1, 300]

    assert str(result["pickup_booking_rule_id"].dtype) == "category"
    assert str(result["drop_off_booking_rule_id"].dtype) == "category"
