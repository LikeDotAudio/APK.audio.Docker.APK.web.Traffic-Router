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

Writes need the credential: mint a hash with `docker run --rm caddy:2-alpine caddy hash-password`, export
`APK_GATEWAY_PASSWORD_HASH` (and optionally `APK_GATEWAY_USER`, default `apk`).

## Files

| File | Role |
|---|---|
| `SRC/Caddyfile` | everything: global options, five snippets, the `apk.local` site, the `apk-sound.local` site |
| `Docker/Dockerfile` | `caddy:2-alpine` + `COPY SRC/Caddyfile` + `caddy validate` |
| `Docker/docker-compose.yml` | service `gateway`, project `apk-audio`, port, pass-through env, two volumes |
| `Docker/docker-compose.host.yml` | overlay for host networking: `extra_hosts` + `APK_MQTT_UPSTREAM=host.docker.internal:9001` |

## Inside the Caddyfile

1. **Global block** — `skip_install_trust`, `admin off`, `auto_https disable_redirects` (only 443 is published).
2. **Snippets** — `bench_credentials` (user + hash), `local_site` (`tls internal`, compression,
   `Origin-Agent-Cluster: ?1`), `guard_writes` (a `@writes` matcher on method → `basic_auth`), `os_api`
   (`/api/os/*` → `os-api:8080`), `web_static` (catch-all → `web-static:80`, imported last).
3. **`apk.local`** — in order: GANTT `PUT` saves → os-api; GANTT project reads (`GET`/`HEAD` `*.json` in the folder) → os-api, 404 → web-static's baked copy; `/api/frames/*` → `unix//run/apk-frames/frames.sock`;
   `os_api`; `APK-Bus` header and `/mqtt` → `broker:9001`; `/manager*` → 404 text; `/plugins*` → `node.sock`;
   `/plugins/aes67/ui/*` → `aes67.sock`; `/plugins/snmp/api/*` → `snmp:8140`; `/plugins/snmp/ui*` → 302 to the
   NETWORK.Switch softapp; Scanalyzer's three
   `.php` names → `scan-api:9000` by FastCGI; `/api/tree.json`, `/api/grabbag` → web-static; legacy `/api/*` →
   os-api; everything else → web-static.
4. **`apk-sound.local`** — only `local_site`, `guard_writes`, `os_api`, `web_static`.

## Data flow

```
browser ──https:443──▶ Portal-Gateway ─┬─ os-api:8080          (WEB.OsApi)
                                       ├─ web-static:80        (WEB.Frontend-Assets)
                                       ├─ broker:9001 /mqtt    (DATABUS.Broker.MQTT, Portal-Broker)
                                       ├─ scan-api:9000        (Scanalyzer php-fpm)
                                       ├─ snmp:8140            (PLUGIN.SNMP)
                                       └─ /run/apk-frames/*.sock ─▶ frames-relay (NODE.BareMetal)
                                              frames.sock → orchestrator 127.0.0.1:$APK_FRAMES_PORT
                                              node.sock   → supervisor :8100 (/plugins only)
                                              aes67.sock  → PLUGIN.AES67 loopback
```

The relay sockets exist because a host firewall drops bridge → host connections; `APK_FRAMES_PORT` is read by the
relay, not by this container.

## Checked live (2026-10-30)

`GET /` 200, `GET /manager` 404, `GET /api/os/health` 200, `GET /plugins` 200, `POST /api/os/x` 401; responses carry
`apk-bus: /mqtt` and `origin-agent-cluster: ?1`.
