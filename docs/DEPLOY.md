# Deployment

The partner API is live in production.

| | |
|---|---|
| Base URL | `https://api.blueintelligence.online` |
| Process | One process, `uvicorn server.app:app`, serves `/api/` and the agentic website (`site/`) at `/` |
| Host | Render web service `blue-intelligence-partner-api` |
| Plan | `0.5c-512mb`, paid (formerly named `starter`), since 6 December 2026 |

Agent sites reach the API and the website on this same HTTPS origin.

`render.yaml` holds the service settings: build `pip install -r requirements.txt`, start
`uvicorn server.app:app --host 0.0.0.0 --port $PORT`, health check `/api/health`.

Keep the service on a paid plan. A free Render service sleeps after 15 minutes without a
request and needs about a minute to wake up, while the apps that read this API give up after a
few seconds. On the paid plan it stays awake: on 25 December 2026, after 5 h 44 min without any
request, the first two calls took 12 and 23 ms on the server.

No Render Blueprint reads `render.yaml` (checked on 25 December 2026). Render takes the live
settings from its dashboard, so change them there and copy them here. On that date the live
service had no health check path.

On 7 December 2026, `api.blueintelligence.online` was a CNAME to
`blue-intelligence-partner-api.onrender.com`. `GET /api/health` on both names returned
HTTP 200 and the same JSON body. Responses included `x-render-origin-server: uvicorn`.
A request with `Origin: https://example.org` included `access-control-allow-origin: *`.

## Access

Every endpoint is public and keyless. `server/app.py` registers GET routes only. It reads
no API key, checks no `Authorization` header, and attaches no security dependency. This
service has no keyed route. The same applies to FastAPI's default schema routes and to the
static site mounted at `/`.

| Method and path | Access |
|---|---|
| `GET /api/health` | public, no key |
| `GET /api/marinas/near` | public, no key |
| `GET /api/ports-of-entry` | public, no key |
| `GET /api/ports-of-entry/near` | public, no key |
| `GET /api/zones` | public, no key |
| `GET /api/zones/at` | public, no key |
| `GET /api/zones/{mrgid}` | public, no key |
| `GET /api/zones.geojson` | public, no key |
| `GET /openapi.json`, `GET /docs`, `GET /redoc` | public, no key |
| `GET /` and the agent files under it | public, no key |

`GET /api/ports-of-entry` requires a `country` ISO2 code or an `mrgid` in the query. With
neither, the handler returns HTTP 400. The route stays keyless.

## Examples

```
curl -sS https://api.blueintelligence.online/api/health
curl -sS "https://api.blueintelligence.online/api/marinas/near?lat=46.15&lon=-1.17&radius_km=10"
```

On 7 December 2026 the health call returned HTTP 200:

```
{"status":"ok","marinas":31780,"portsOfEntry":1280,"zones":285,"eezPolygons":285}
```

The marina call, with no key, returned HTTP 200 and ten marinas within 10 km of 46.15 N, 1.17 W.
The same day, these keyless GETs also returned HTTP 200: `/api/zones?q=martinique`,
`/api/ports-of-entry?country=FR&limit=1`, `/api/zones/at?lat=14.6&lon=-61.0`, `/`,
`/openapi.json`, `/docs`, and `/redoc`.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `PARTNER_ALLOWED_ORIGINS` | `*` | Comma-separated CORS origins. The data is public, so `*` is the intended value. |

CORS allows `GET` and `OPTIONS` only, with no credentials. Recheck the live header with:

```
curl -sI -H "Origin: https://example.org" https://api.blueintelligence.online/api/health
```

The answer must include `access-control-allow-origin: *`.

## Check from an agent site

```
node agentify-website/scripts/check_partner.mjs https://api.blueintelligence.online/blue_intelligence_partner --origin https://<calling site>
```

## Render (production)

Production follows this layout:

1. A Render web service from this repository (Python runtime), with the settings in
   `render.yaml`.
2. Custom domain `api.blueintelligence.online` on that service.
3. DNS, in place on 7 December 2026:

   | Name | Type | Value |
   |---|---|---|
   | `api.blueintelligence.online` | CNAME | `blue-intelligence-partner-api.onrender.com` |

   `GET https://blue-intelligence-partner-api.onrender.com/api/health` returned the same
   body as the custom domain.

## Spare layout: Contabo VPS behind Caddy

These steps stand by for a move off Render onto a Contabo VPS. The live host is the Render service above.

1. On the VPS: `git clone`, `python3 -m venv .venv`, `.venv/bin/pip install -r requirements.txt`,
   then run `uvicorn server.app:app --host 127.0.0.1 --port 8812` as a systemd service.
2. Reverse proxy with automatic TLS (Caddy):

   ```
   api.blueintelligence.online {
       reverse_proxy 127.0.0.1:8812
   }
   ```

3. DNS, replacing the Render CNAME:

   | Name | Type | Value | TTL |
   |---|---|---|---|
   | `api.blueintelligence.online` | A | the VPS's public IPv4 address | 3600 |
   | `api.blueintelligence.online` | AAAA | the VPS's public IPv6 address, if it has one | 3600 |

   Remove the Render CNAME before adding these records. A name cannot keep both.
