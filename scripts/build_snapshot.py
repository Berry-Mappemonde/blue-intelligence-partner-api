"""Build the frozen Blue Intelligence data files in data/ from the public API.

Reads only, with GET, from https://www.blueintelligence.online/api. It keeps the public
fields that agent sites need and drops the rest (images, Google place links, internal
pipeline fields). Run it again to refresh the snapshot:

    python scripts/build_snapshot.py
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

API = "https://www.blueintelligence.online/api"
DATA = Path(__file__).resolve().parent.parent / "data"

MARINA_FIELDS = ("id", "name", "website")
PORT_FIELDS = (
    "id",
    "name",
    "city",
    "note",
    "mrgid",
    "zone_name",
    "country_iso2",
    "validated",
    "distance_km",
    "source_urls",
)
ZONE_FIELDS = (
    "mrgid",
    "name",
    "label",
    "geoname",
    "sovereign",
    "iso2",
    "sov_iso2",
    "pol_type",
    "area_km2",
    "bbox",
    "anchor",
    "status",
    "poe_count",
)


def get_json(path: str) -> dict:
    """GET one public JSON document from the Blue Intelligence API."""
    request = Request(f"{API}{path}", headers={"User-Agent": "blue-intelligence-partner-api"})
    with urlopen(request, timeout=120) as response:
        return json.load(response)


SESSION_PARAMS = {"key", "token", "cfid", "cftoken", "jsessionid", "phpsessid", "sessionid"}
HEX_SESSION = re.compile(r"^[0-9a-f]{16,}$", re.IGNORECASE)


def clean_url(url: str | None) -> str | None:
    """Drop access keys and session ids from a public link's query string."""
    if not url:
        return url
    parts = urlsplit(url)
    query = [
        (name, value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
        if name.lower() not in SESSION_PARAMS
        and not (name.lower() == "sid" and HEX_SESSION.match(value))
    ]
    return urlunsplit(parts._replace(query=urlencode(query)))


def keep(properties: dict, fields: tuple[str, ...]) -> dict:
    """Return only the listed fields, with cleaned links."""
    kept = {key: properties.get(key) for key in fields}
    if "website" in kept:
        kept["website"] = clean_url(kept["website"])
    if kept.get("source_urls"):
        kept["source_urls"] = [clean_url(url) for url in kept["source_urls"]]
    return kept


def point_features(collection: dict, fields: tuple[str, ...]) -> list[dict]:
    """Trim a point FeatureCollection to its geometry and the listed fields."""
    features = []
    for feature in collection.get("features") or []:
        geometry = feature.get("geometry") or {}
        if geometry.get("type") != "Point":
            continue
        lon, lat = geometry["coordinates"][:2]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                "properties": keep(feature.get("properties") or {}, fields),
            }
        )
    return features


def write(name: str, payload: dict) -> None:
    """Write one compact JSON file."""
    (DATA / name).write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))


def main() -> None:
    """Fetch, trim and write every data file."""
    DATA.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    marinas = get_json("/marinas")
    write(
        "marinas.geojson",
        {
            "type": "FeatureCollection",
            "attribution": marinas.get("attribution"),
            "snapshot": stamp,
            "features": point_features(marinas, MARINA_FIELDS),
        },
    )
    ports = get_json("/poe/ports")
    write(
        "ports_of_entry.geojson",
        {
            "type": "FeatureCollection",
            "attribution": ports.get("attribution"),
            "snapshot": stamp,
            "features": point_features(ports, PORT_FIELDS),
        },
    )
    zones = get_json("/poe/zones")
    write(
        "zones.json",
        {
            "attribution": zones.get("attribution"),
            "snapshot": stamp,
            "items": [keep(item, ZONE_FIELDS) for item in zones.get("items") or []],
        },
    )
    print("marinas, ports of entry and zones written; copy eez_v12.geojson from /poe/zones/geojson")


if __name__ == "__main__":
    main()
