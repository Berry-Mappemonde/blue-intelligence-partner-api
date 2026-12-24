"""Ports of entry as the API serves them: the frozen copy, or the certified ports.

The frozen copy (``data/ports_of_entry.geojson``) is the default answer.

``data/certified_ports.json`` is not a copy of the live service. It lists the ports that a
recorded, replayable run of the Blue Intelligence ports-of-entry engine proved from an
official source: exact quote, https link, checked position. Only a caller that asks for
``certified=true`` gets this list, so an app that reads the default answer keeps the same
ports.
"""

from __future__ import annotations

from typing import Any
from uuid import NAMESPACE_URL, uuid5


def has_https_source(port: dict[str, Any]) -> bool:
    """Whether a crew can open at least one source of the port."""
    return any(url.startswith("https://") for url in port["source_urls"] or [])


def frozen_ports(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The ports of the frozen copy. One without an https source is not validated."""
    return [
        {**record, "validated": record["validated"] and has_https_source(record)}
        for record in records
    ]


def certified_ports(certified: dict[str, Any], zones: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The certified ports, each with its zone, the date of its run and its proof."""
    by_mrgid = {zone["mrgid"]: zone for zone in zones}
    records = []
    for port in certified["ports"]:
        zone = by_mrgid[port["mrgid"]]
        records.append(
            {
                "id": str(uuid5(NAMESPACE_URL, f"{zone['mrgid']}/{port['name']}")),
                "name": port["name"],
                "mrgid": zone["mrgid"],
                "zone_name": zone["name"],
                "country_iso2": zone["iso2"],
                "validated": has_https_source(port),
                "source_urls": port["source_urls"],
                "source_quote": port["source_quote"],
                "certified_on": certified["snapshot"],
                "position_kind": port["position_kind"],
                "lat": port["lat"],
                "lon": port["lon"],
            }
        )
    return records
