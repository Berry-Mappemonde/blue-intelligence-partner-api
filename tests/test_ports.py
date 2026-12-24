from datetime import date

import pytest
from fastapi.testclient import TestClient

from server.app import app, flat, load, port_records
from server.ports import has_https_source
from server.zee import eez_at

client = TestClient(app)
CERTIFIED = port_records(True)


@pytest.mark.parametrize("port", CERTIFIED, ids=lambda port: port["name"])
def test_near_finds_each_certified_port_with_its_date_and_proof(port: dict) -> None:
    query = {"lat": port["lat"], "lon": port["lon"], "certified": True}
    body = client.get("/api/ports-of-entry/near", params=query).json()
    found = {item["id"]: item for item in body["items"]}[port["id"]]
    assert found["distanceFromQueryKm"] == 0
    assert found["validated"] and found["source_quote"] and found["position_kind"]
    assert date.fromisoformat(body["snapshot"]) >= date.fromisoformat(found["certified_on"])


def test_certified_ports_are_distinct_and_never_in_another_zone() -> None:
    assert len({port["id"] for port in CERTIFIED}) == len(CERTIFIED) > 0
    for port in CERTIFIED:
        zone = eez_at(port["lat"], port["lon"])
        assert zone is None or zone["mrgid"] == port["mrgid"], port["name"]


def test_a_zone_lists_its_certified_ports() -> None:
    for mrgid in {port["mrgid"] for port in CERTIFIED}:
        query = {"mrgid": mrgid, "certified": True}
        body = client.get("/api/ports-of-entry", params=query).json()
        assert body["count"] == sum(port["mrgid"] == mrgid for port in CERTIFIED)


@pytest.mark.parametrize("certified", [False, True])
def test_every_validated_port_has_an_https_source(certified: bool) -> None:
    validated = [port for port in port_records(certified) if port["validated"]]
    assert validated and all(has_https_source(port) for port in validated)


def test_the_default_answer_keeps_the_ports_of_the_frozen_copy() -> None:
    frozen = [flat(feature) for feature in load("ports_of_entry.geojson")["features"]]
    served = port_records(False)
    assert len(served) == len(frozen)
    for before, after in zip(frozen, served, strict=True):
        assert after == {**before, "validated": after["validated"]}
        assert after["validated"] == (before["validated"] and has_https_source(before))
    for port in CERTIFIED:
        query = {"lat": port["lat"], "lon": port["lon"], "limit": 100}
        body = client.get("/api/ports-of-entry/near", params=query).json()
        assert date.fromisoformat(body["snapshot"])
        assert port["id"] not in {item["id"] for item in body["items"]}
