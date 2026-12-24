# Data sources

Snapshot made with `scripts/build_snapshot.py` (GET only) on 2026-12-04 03:50 UTC.

| File | Source (GET) | Kept | License |
|---|---|---|---|
| `data/marinas.geojson` | `https://www.blueintelligence.online/api/marinas` | Position, OSM id, name, website (31,780 points). Dropped: image, Google Maps links, internal fields; access keys and session ids removed from link query strings | ODbL 1.0, © OpenStreetMap contributors |
| `data/ports_of_entry.geojson` | `/api/poe/ports` | Position, name, city, note, EEZ mrgid and name, country, validated flag, distance to the geocoded point, source links (1,280). Dropped: pipeline and confidence fields | CC-BY 4.0 (Marine Regions) and ODbL (Nominatim geocoding) |
| `data/zones.json` | `/api/poe/zones` | 285 EEZs: ids, names, sovereign, area, bounding box, anchor, `status`, number of ports of entry. Dropped: errors, whitelists, timestamps | CC-BY 4.0 (Marine Regions) |
| `data/eez_v12.geojson` | `/api/poe/zones/geojson` | Copied as is | CC-BY 4.0 (Marine Regions) |

`status` tells how Blue Intelligence built the zone's ports-of-entry list: `ia` (AI-assisted
extraction from sources), `ia_sans_source` (AI-assisted, no source found), `non_generee`
(not generated yet). Ports carry a `validated` flag. The API clears it for a port without an https
source link.

`data/certified_ports.json` is not a copy of the live service. It lists the ports that a recorded
run of the ports-of-entry engine proved from an official source (law, customs, immigration or port
authority), with the exact quote, the https link, the position and the id of the run. The routes
serve it only with `certified=true`. The weekly refresh below never changes this file.

Excluded: ProtectedSeas marine protected areas (license to confirm), `/api/funders`,
`/api/projects`, `/api/science`, every private or internal file.

## Refresh (how new world-run data gets in)

The snapshot is refreshed only from the **live, promoted** collections, never from a run in
progress or a failed run. `.github/workflows/refresh-snapshot.yml` (weekly, or by hand):

1. GETs `https://www.blueintelligence.online/api/marinas`, `/api/poe/ports` and `/api/poe/zones`
   (the endpoints that read the live collections; isolated world runs are not exposed there);
2. runs `scripts/snapshot_guard.py`, which refuses the snapshot if a port name is a link or
   Markdown fragment, an airport, a truncated lower-case fragment, if any field says `sample`,
   `deterministic-heuristic` or `fallback`, if a port points to an unknown EEZ, if there are not
   285 zones, or if ports or marinas drop by more than 2 %;
3. opens a pull request with the new `data/` files when something changed beyond the timestamp.

Merging that pull request is the promotion step for the partner API: Render redeploys `main`.
Merge only after the world run behind the new rows has been validated and promoted in Blue
Intelligence.
