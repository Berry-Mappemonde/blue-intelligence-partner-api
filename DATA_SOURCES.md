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
(not generated yet). Ports carry a `validated` flag.

Excluded: ProtectedSeas marine protected areas (license to confirm), `/api/funders`,
`/api/projects`, `/api/science`, every private or internal file.
