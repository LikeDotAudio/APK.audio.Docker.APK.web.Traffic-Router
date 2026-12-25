# Architecture — WEB.Traffic-Router

Caddy 2 with one baked `Caddyfile`: the web tier's only published port (`Portal-Gateway`, image
`portal-gateway:local`). The route table is in the [README](../../README.md#web-traffic-router); this page is how it
works.

## Use

```bash
# normally, with the portal broker (its compose file include:s this stack)
docker compose -f PODS/POD.databus/DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml up -d
# alone
docker compose -f PODS/POD.THIN/WEB.Traffic-Router/Docker/docker-compose.yml up -d --build
```

Open `https://apk.local/` (FrontEnd) or `https://apk.local/APK:OS/`. Both names need to resolve to the host and the
local CA (in the `apkaudio_gateway-data` volume) must be trusted by hand — `skip_install_trust` is set.

Writes need the credential: mint a hash with `docker run --rm portal-gateway:local caddy hash-password`, export
`APK_GATEWAY_PASSWORD_HASH` (and optionally `APK_GATEWAY_USER`, default `apk`).

## Files

| File | Role |
|---|---|
| `SRC/Caddyfile` | everything: global options, seven snippets, the `apk.local` site, the `apk-sound.local` site |
| `Docker/Dockerfile` | `caddy:2.11.4-alpine@sha256:…` (pinned by tag and digest) + `COPY SRC/Caddyfile` + `caddy validate` |
| `SRC/tests/` | the route contract test: `routes.tsv` (the table), `run.sh` (build + throwaway network + check), `stub.py` (every upstream), `check.py` (the client) |
| `Docker/docker-compose.yml` | service `gateway`, project `apk-audio`, port, pass-through env, two volumes |
| `Docker/docker-compose.host.yml` | overlay for host networking: `extra_hosts` + `APK_MQTT_UPSTREAM=host.docker.internal:9001` |

## Inside the Caddyfile

1. **Global block** — `skip_install_trust`, `admin off`, `auto_https disable_redirects` (only 443 is published).
2. **Snippets** — `bench_credentials` (user + hash), `local_site` (`tls internal`, compression,
   `Origin-Agent-Cluster: ?1`), `guard_writes` (a `@writes` matcher on method → `basic_auth`), `os_api`
   (`/api/os/*` → `os-api:8080`), `web_static` (catch-all → `web-static:80`, imported last), `plugin_pages`
   (`/plugins/<token>/ui/*` → the relay's `<token>.sock`, imported inside `/plugins*`), `node_roster_read`
   (`/agents`, `/status`, read only).
3. **`apk.local`** — an access log that skips everything but legacy `/api/*`; then, in order: the Softapps tree's
   writable overlay (`PUT …Softapps/*` → os-api; `GET`/`HEAD` `…Softapps/**/*.json` → os-api first, web-static on
   404 or when os-api is down — no softapp named); `/api/frames/*` → `unix//run/apk-frames/frames.sock`;
   `os_api`; `/discovery*` → os-api; `APK-Bus` header and `/mqtt` → `broker:9001`; `/manager*` → 404 text; `/plugins*` → first the
   `plugin_pages` snippet (`/plugins/<token>/ui/*` → `<token>.sock`, by prefix), else `node.sock`;
   `/plugins/snmp/api/*` → `snmp:8140` (SNMP has no page: its `ui_path` is the NETWORK.Switch softapp);
   `/scan-api/<name>.php` and `…/api/<name>.php` → `scan-api:9000` by FastCGI, by prefix; `/agents` and `/status` read only, `/agents/*` 404; `/api/files/*` → `Storage-Portal:80` (the file store; `ifc/` and `bcf/` take GET/HEAD/PUT only); `/library*` → `bim:8160`, read only; `/api/bim/*` → `bim:8150` (DATABASE.server.BIM, the device library — reads open, writes guarded); `/api/tree.json`,
   `/api/grabbag` → web-static; legacy `/api/*` → os-api with `Deprecation`/`Sunset` headers; everything else →
   web-static.
4. **`apk-sound.local`** — only `local_site`, `guard_writes`, `os_api`, `web_static`.

## Data flow

```
browser ──https:443──▶ Portal-Gateway ─┬─ os-api:8080          (WEB.OsApi)
                                       ├─ web-static:80        (WEB.Frontend-Assets)
                                       ├─ broker:9001 /mqtt    (DATABUS.Broker.MQTT, Broker-Mosquitto)
                                       ├─ scan-api:9000        (Scanalyzer php-fpm)
                                       ├─ snmp:8140            (PLUGIN.SNMP)
                                       ├─ Storage-Portal:80 /api/files/  (DATABASE.server.SQL)
                                       ├─ bim:8150 /api/bim/   (DATABASE.server.BIM — the device library)
                                       └─ /run/apk-frames/*.sock ─▶ frames-relay (NODE.BareMetal)
                                              frames.sock → orchestrator 127.0.0.1:$APK_FRAMES_PORT
                                              node.sock   → supervisor :8100 (/plugins only)
                                              <token>.sock → a plugin's page (aes67.sock → PLUGIN.AES67 loopback)
```

The relay sockets exist because a host firewall drops bridge → host connections; `APK_FRAMES_PORT` is read by the
relay, not by this container.

## Checked live (2026-10-30)

`GET /` 200, `GET /manager` 404, `GET /api/os/health` 200, `GET /plugins` 200, `POST /api/os/x` 401; responses carry
`apk-bus: /mqtt` and `origin-agent-cluster: ?1`.
