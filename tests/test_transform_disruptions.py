import pytest

from transformations.transform_disruptions import transform_disruptions


@pytest.fixture
def prim_data():
    impacted_object = {
        "id": "line:IDFM:C01727",
        "name": "RER C",
        "type": "line",
        "disruptionIds": ["D1"]
    }

    return {
        "last_updated": "2026-12-19T12:00:00Z",
        "disruptions": [
            {
                "id": "D1",
                "title": "Travaux",
                "message": "Trafic interrompu",
                "cause": "TRAVAUX",
                "severity": "BLOQUANTE",
                "lastUpdate": "20261219T120000",
                "shortMessage": "Travaux",
                "applicationPeriods": [
                    {
                        "begin": "20261219T120000",
                        "end": "20261219T180000"
                    },
                    {
                        "begin": "20261220T120000",
                        "end": "20261220T180000"
                    }
                ],
                "impactedSections": [],
                "tags": []
            }
        ],
        "lines": [
            {
                "mode": "RapidTransit",
                "networkId": "N1",
                "impactedObjects": [
                    impacted_object,
                    impacted_object.copy()
                ]
            }
        ]
    }


def test_disruptions_transformation(prim_data):
    result = transform_disruptions(prim_data)
    disruptions = result["disruptions"]

    assert len(disruptions) == 1
    assert disruptions.iloc[0]["prim_id"] == "D1"
    assert "last_update" in disruptions.columns
    assert "short_message" in disruptions.columns
    assert "applicationPeriods" not in disruptions.columns


def test_periods_transformation(prim_data):
    periods = transform_disruptions(prim_data)["periods"]

    assert len(periods) == 2
    assert periods.iloc[0]["period_begin"] == "20261219T120000"
    assert periods.iloc[0]["period_end"] == "20261219T180000"


def test_impacted_objects_deduplication(prim_data):
    objects = transform_disruptions(prim_data)["impacted_objects"]

    assert len(objects) == 1
    assert objects.iloc[0]["prim_id"] == "line:IDFM:C01727"


def test_relations_deduplication(prim_data):
    relations = transform_disruptions(prim_data)["relations"]

    assert len(relations) == 1
    assert relations.iloc[0]["disruption_prim_id"] == "D1"
    assert relations.iloc[0]["impacted_object_prim_id"] == "line:IDFM:C01727"


def test_quality_metrics(prim_data):
    quality = {}
    transform_disruptions(prim_data, quality)

    assert quality["impacted_objects"]["duplicates_removed"] == 1
    assert quality["relations"]["duplicates_removed"] == 1
    assert quality["disruptions"]["missing_values"]["prim_id"] == 0


def test_source_timestamp(prim_data):
    result = transform_disruptions(prim_data)

    assert result["last_updated"] == prim_data["last_updated"]
