from fastapi.testclient import TestClient

from server.app import app

client = TestClient(app)
ORIGIN = {"Origin": "https://naviboat.example"}


def test_health_counts() -> None:
    body = client.get("/api/health").json()
    assert body["marinas"] > 30000
    assert body["portsOfEntry"] > 1000
    assert body["zones"] == body["eezPolygons"] == 285


def test_marinas_near_la_rochelle_are_sorted() -> None:
    params = {"lat": 46.15, "lon": -1.17, "radius_km": 10}
    body = client.get("/api/marinas/near", params=params).json()
    assert body["count"] > 0
    distances = [item["distanceFromQueryKm"] for item in body["items"]]
    assert distances == sorted(distances)
    assert all(distance <= 10 for distance in distances)
    assert "OpenStreetMap" in body["attribution"]


def test_ports_of_entry_by_country_and_needs_a_filter() -> None:
    body = client.get("/api/ports-of-entry", params={"country": "us"}).json()
    assert body["count"] > 0
    assert all(item["country_iso2"] == "US" for item in body["items"])
    assert client.get("/api/ports-of-entry").status_code == 400


def test_zones_search_and_lookup() -> None:
    items = client.get("/api/zones", params={"q": "martinique"}).json()["items"]
    assert any(item["iso2"] == "MQ" for item in items)
    mrgid = items[0]["mrgid"]
    assert client.get(f"/api/zones/{mrgid}").json()["mrgid"] == mrgid
    assert client.get("/api/zones/1").status_code == 404
    at = client.get("/api/zones/at", params={"lat": 14.6, "lon": -61.3}).json()
    assert at["eez"]["iso2"] == "MQ"


def test_cors_on_api_and_agent_files() -> None:
    for path in (
        "/api/zones",
        "/agent-manifest.json",
        "/blue_intelligence_partner.network.json",
        "/links.json",
    ):
        response = client.get(path, headers=ORIGIN)
        assert response.status_code == 200, path
        assert response.headers["access-control-allow-origin"] == "*", path


def test_preflight() -> None:
    response = client.options(
        "/api/marinas/near",
        headers={**ORIGIN, "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] in ("*", ORIGIN["Origin"])
