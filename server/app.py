"""Blue Intelligence partner API for NaviBoat (Open Agentic Web Challenge).

Read-only. Serves a frozen, trimmed copy of Blue Intelligence's public maritime layers:
marinas (OpenStreetMap), ports of entry and EEZ zones (Marine Regions v12), plus an EEZ
point lookup and the open agentic website in site/. Every response carries CORS headers
so that agentic websites can call it from the browser.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from server.ports import certified_ports, frozen_ports
from server.zee import eez_at, eez_count

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"
EARTH_KM = 6371.0088
SEARCH_KEYS = ("name", "label", "geoname", "sovereign", "iso2")
CERTIFIED_HELP = "Only the ports proven by a recorded run, each with its quote and its date."
COAST_NOTE = (
    "Simplified Marine Regions v12 polygons: a point within a few miles of a coast"
    " or on land can read as high seas. Not for navigation."
)


def allowed_origins() -> list[str]:
    """Origins allowed by CORS. Public read-only data: '*' unless restricted by env."""
    raw = os.environ.get("PARTNER_ALLOWED_ORIGINS", "*")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(title="Blue Intelligence partner API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
    max_age=600,
)


@lru_cache(maxsize=4)
def load(name: str) -> dict[str, Any]:
    """Read one frozen data file."""
    return json.loads((DATA / name).read_text())


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(a))


def flat(feature: dict[str, Any]) -> dict[str, Any]:
    """A point feature as one flat record with lat and lon."""
    lon, lat = feature["geometry"]["coordinates"]
    return {**feature["properties"], "lat": lat, "lon": lon}


@lru_cache(maxsize=2)
def port_records(certified: bool) -> list[dict[str, Any]]:
    """Ports of entry as flat records: the frozen copy, or only the certified ports."""
    if certified:
        return certified_ports(load("certified_ports.json"), load("zones.json")["items"])
    return frozen_ports([flat(feature) for feature in load("ports_of_entry.geojson")["features"]])


def ports_answer(certified: bool, items: list[dict[str, Any]], count: int) -> dict[str, Any]:
    """The body of both ports-of-entry routes, with the date of the list they read."""
    source = load("certified_ports.json" if certified else "ports_of_entry.geojson")
    return {
        "attribution": source["attribution"],
        "snapshot": source["snapshot"][:10],
        "count": count,
        "items": items,
    }


def nearest(
    records: Iterable[dict[str, Any]], lat: float, lon: float, radius_km: float, limit: int
) -> list[dict[str, Any]]:
    """Flat records within radius_km of a position, nearest first."""
    found = []
    for record in records:
        km = distance_km(lat, lon, record["lat"], record["lon"])
        if km <= radius_km:
            found.append({**record, "distanceFromQueryKm": round(km, 2)})
    found.sort(key=lambda record: record["distanceFromQueryKm"])
    return found[:limit]


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "marinas": len(load("marinas.geojson")["features"]),
        "portsOfEntry": len(load("ports_of_entry.geojson")["features"]),
        "zones": len(load("zones.json")["items"]),
        "eezPolygons": eez_count(),
    }


@app.get("/api/marinas/near")
def marinas_near(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(25, gt=0, le=200),
    limit: int = Query(20, ge=1, le=100),
) -> dict[str, Any]:
    """Marinas (OpenStreetMap) near a position."""
    marinas = load("marinas.geojson")
    items = nearest(map(flat, marinas["features"]), lat, lon, radius_km, limit)
    return {"attribution": marinas["attribution"], "count": len(items), "items": items}


@app.get("/api/ports-of-entry")
def ports_of_entry(
    country: str | None = Query(None, min_length=2, max_length=2),
    mrgid: int | None = None,
    limit: int = Query(100, ge=1, le=500),
    certified: bool = Query(False, description=CERTIFIED_HELP),
) -> dict[str, Any]:
    """Ports of entry, filtered by country ISO2 code or EEZ mrgid."""
    if not country and mrgid is None:
        raise HTTPException(status_code=400, detail="Give a country ISO2 code or an EEZ mrgid.")
    items = []
    for record in port_records(certified):
        if country and (record.get("country_iso2") or "").upper() != country.upper():
            continue
        if mrgid is not None and record.get("mrgid") != mrgid:
            continue
        items.append(record)
    return ports_answer(certified, items[:limit], len(items))


@app.get("/api/ports-of-entry/near")
def ports_of_entry_near(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(100, gt=0, le=500),
    limit: int = Query(20, ge=1, le=100),
    certified: bool = Query(False, description=CERTIFIED_HELP),
) -> dict[str, Any]:
    """Ports of entry near a position."""
    items = nearest(port_records(certified), lat, lon, radius_km, limit)
    return ports_answer(certified, items, len(items))


@app.get("/api/zones")
def zones(q: str | None = Query(None, max_length=80)) -> dict[str, Any]:
    """EEZ zones, optionally filtered by a word in their name, sovereign or ISO2 code."""
    items = load("zones.json")["items"]
    if q:
        needle = q.lower()
        items = [
            zone
            for zone in items
            if needle in " ".join(str(zone.get(key) or "") for key in SEARCH_KEYS).lower()
        ]
    return {"attribution": load("zones.json")["attribution"], "count": len(items), "items": items}


@app.get("/api/zones/at")
def zone_at(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> dict[str, Any]:
    """The EEZ containing a position, or high seas."""
    zone = eez_at(lat, lon)
    return {"lat": lat, "lon": lon, "eez": zone, "highSeas": zone is None, "note": COAST_NOTE}


@app.get("/api/zones/{mrgid}")
def zone(mrgid: int) -> dict[str, Any]:
    """One EEZ zone by its Marine Regions id."""
    for item in load("zones.json")["items"]:
        if item["mrgid"] == mrgid:
            return item
    raise HTTPException(status_code=404, detail=f"No zone with mrgid {mrgid}.")


@app.get("/api/zones.geojson")
def zones_geojson() -> FileResponse:
    """EEZ polygons (simplified Marine Regions v12)."""
    return FileResponse(DATA / "eez_v12.geojson", media_type="application/geo+json")


app.mount("/", StaticFiles(directory=SITE, html=True), name="site")
