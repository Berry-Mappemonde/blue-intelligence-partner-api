# blue-intelligence-partner-api

Read-only partner API and open agentic website with the public maritime layers of
[Blue Intelligence](https://www.blueintelligence.online), built for
[NaviBoat](https://github.com/Berry-Mappemonde/NaviBoat) and the Open Agentic Web Challenge.
It is a frozen, trimmed copy: it does not call Blue Intelligence at run time and does not
write anywhere.

Production: `https://api.blueintelligence.online` (live; see
[docs/DEPLOY.md](docs/DEPLOY.md)).

## What it serves

Every route below is public and keyless. `server/app.py` registers GET handlers only and
has no API-key, bearer, or other credential check, so no endpoint needs a key. FastAPI's
default schema routes (`/openapi.json`, `/docs`, `/redoc`) stay enabled and are keyless
too.

| Path | What |
|---|---|
| `GET /api/health` | Status and counts |
| `GET /api/marinas/near?lat=&lon=&radius_km=&limit=` | Marinas and harbours near a position (31,780, OpenStreetMap) |
| `GET /api/ports-of-entry?country=&mrgid=` | Official ports of entry of a country (ISO2) or an EEZ (1,280 in all) |
| `GET /api/ports-of-entry/near?lat=&lon=` | Ports of entry near a position |
| both ports-of-entry routes with `&certified=true` | Only the ports proven by a recorded run, with their proof |
| `GET /api/zones?q=` | The 285 EEZs (Marine Regions v12), with an optional word filter |
| `GET /api/zones/{mrgid}` | One EEZ |
| `GET /api/zones/at?lat=&lon=` | EEZ containing a position, or high seas |
| `GET /api/zones.geojson` | EEZ polygons (simplified) |
| `/` | Agentic website: `agent-manifest.json`, `blue_intelligence_partner.network.json`, `links.json`, `bridge/action-bridge.html` |

```
curl -sS https://api.blueintelligence.online/api/health
curl -sS "https://api.blueintelligence.online/api/marinas/near?lat=46.15&lon=-1.17&radius_km=10"
```

On 7 December 2026 both returned HTTP 200. The marina request sent no key.

Every response carries `Access-Control-Allow-Origin: *` and answers `OPTIONS` preflights
(GET and OPTIONS only, no credentials). The agent network `blue_intelligence_partner` shares
five reads with every site through its bridge: `find_marinas_near`, `find_ports_of_entry`,
`find_ports_of_entry_near`, `list_zones`, `find_eez_at`.

## What is not copied

No `.env`, key, token or credential; no Blue Intelligence history, pipeline log or AI-session
log; no funders, projects or science data; no personal data. Marina images and Google place
links are dropped. Marine-protected-area points (ProtectedSeas) are left out until their
license is confirmed.

## Run

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn server.app:app --port 8812
pytest -q
```

Not for navigation. Confirm entry formalities with the country's official sources.

## Certified ports of entry

Both ports-of-entry routes return a top-level `snapshot`: the date of the list they read. A port
is `validated` only if at least one of its `source_urls` is an https link.

With `certified=true`, the routes serve only the ports that a recorded, replayable run proved from
an official source. Without it, they serve the same ports as before. Each certified port has these
fields:

| Field | Meaning |
|---|---|
| `certified_on` | Date of the run that proved the port |
| `source_quote` | Exact words of the official source that name this port |
| `source_urls` | The page that holds the quote, at least one https link |
| `position_kind` | What the position is: harbour, quay, marina, town or bay |

A port that is missing from the answer is unknown, not closed.

```
curl -sS "https://api.blueintelligence.online/api/ports-of-entry/near?lat=-17.54&lon=-149.57&certified=true"
```

## License

Code: Apache License 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). Data keeps its own
licenses: OpenStreetMap data under ODbL 1.0, Marine Regions data under CC-BY 4.0.
