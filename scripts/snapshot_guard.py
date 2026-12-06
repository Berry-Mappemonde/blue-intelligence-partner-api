"""Quality gate for a refreshed Blue Intelligence snapshot.

Run after scripts/build_snapshot.py and before the new data/ files are committed. The
partner API only serves what passes this gate, so a degraded world run (heuristic
"sample" rows, Markdown fragments or airports certified as ports of entry, truncated
names) can never reach NaviBoat, even if it was promoted to the live collections by
mistake.

Usage: python scripts/snapshot_guard.py [--baseline-dir DIR] [--max-drop 0.02]
Exit code 0 when the snapshot is clean, 1 with one line per problem otherwise.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parent.parent / "data"
EXPECTED_ZONES = 285
DEGRADED_MARKERS = ("deterministic-heuristic", "sample", "nightshift", "fallback")
MARKUP = re.compile(r"\]\(|\[|https?://|www\.|\.(?:jpg|jpeg|png|pdf)\b", re.IGNORECASE)
AIRPORT = re.compile(r"\b(?:airport|a[ée]roport|aeropuerto|aeroporto|flughafen)\b", re.IGNORECASE)
MARITIME = re.compile(
    r"\b(?:ferry|terminal|port|harbou?r|marina|quay|wharf|jetty|pier|docks?)\b|码头",
    re.IGNORECASE,
)
PORT_TEXT_FIELDS = ("name", "city", "note")


def name_problem(name: Any) -> str | None:
    """Why a port name looks like a pipeline artefact rather than a place, or None."""
    if not isinstance(name, str) or len(name.strip()) < 3:
        return "empty or too short"
    text = name.strip()
    if MARKUP.search(text):
        return "contains a link or Markdown"
    if AIRPORT.search(text) and not MARITIME.search(text):
        return "an airport, not a maritime port of entry"
    if text[0].isalpha() and text[0].islower() and text.isascii():
        return "starts in lower case (truncated fragment?)"
    return None


def degraded_value(properties: dict[str, Any]) -> str | None:
    """A field whose value says it came from a fallback or sample generator, or None."""
    for key, value in properties.items():
        if key in PORT_TEXT_FIELDS or not isinstance(value, str):
            continue
        if value.strip().lower() in DEGRADED_MARKERS:
            return f"{key}={value!r}"
    return None


def check(data: Path, baseline: Path | None, max_drop: float) -> list[str]:
    """Every problem found in the snapshot in data/, compared with an optional baseline."""
    problems: list[str] = []
    ports = json.loads((data / "ports_of_entry.geojson").read_text())["features"]
    zones = json.loads((data / "zones.json").read_text())["items"]
    marinas = json.loads((data / "marinas.geojson").read_text())["features"]
    if len(zones) != EXPECTED_ZONES:
        problems.append(f"zones: {len(zones)} instead of {EXPECTED_ZONES}")
    known = {zone.get("mrgid") for zone in zones}
    for feature in ports:
        props = feature.get("properties") or {}
        label = f"port {props.get('id')} {props.get('name')!r}"
        if why := name_problem(props.get("name")):
            problems.append(f"{label}: {why}")
        if why := degraded_value(props):
            problems.append(f"{label}: degraded value {why}")
        if props.get("mrgid") not in known:
            problems.append(f"{label}: EEZ {props.get('mrgid')} is not a known zone")
    if baseline is not None:
        for name, rows in (("ports_of_entry.geojson", ports), ("marinas.geojson", marinas)):
            before = len(json.loads((baseline / name).read_text())["features"])
            if before and len(rows) < before * (1 - max_drop):
                problems.append(f"{name}: {len(rows)} rows, down from {before}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--baseline-dir", type=Path)
    parser.add_argument("--max-drop", type=float, default=0.02)
    args = parser.parse_args()
    problems = check(args.data_dir, args.baseline_dir, args.max_drop)
    for problem in problems:
        print(problem)
    print("snapshot clean" if not problems else f"{len(problems)} problem(s): not publishable")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
