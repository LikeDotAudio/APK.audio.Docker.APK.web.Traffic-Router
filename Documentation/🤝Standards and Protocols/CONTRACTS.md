# Contracts — WEB.Traffic-Router

← [Wiki home](../README.md)

The executable contract is [`SRC/tests/routes.tsv`](../../SRC/tests/routes.tsv). `SRC/tests/run.sh` checks it against the built image.

## Sites and port

| Item | Value | Kept at |
|---|---|---|
| Port | `${APK_GATEWAY_BIND:-127.0.0.1}:${APK_GATEWAY_PORT:-443}` to 443 | `Docker/docker-compose.yml` |
| Shell site | `{$APK_SITE_ADDRESS:apk.local}` | `SRC/Caddyfile:166` |
| Sound site | `{$APK_SOUND_SITE_ADDRESS:apk-sound.local}` | `SRC/Caddyfile:492` |
| TLS | `tls internal`, HTTP/S only on 443, no redirect listener | `SRC/Caddyfile:65`, `:92` |
| Container / image / project | `Portal-Gateway` / `portal-gateway:local` / `apk-audio` | `Docker/docker-compose.yml` |

## Authentication

HTTP Basic on every method other than `GET`, `HEAD` and `OPTIONS` (`guard_writes`, `SRC/Caddyfile:105`). User `APK_GATEWAY_USER` (default `apk`), hash `APK_GATEWAY_PASSWORD_HASH` (bcrypt). The default hash cannot match any password (`SRC/Caddyfile:76`).

## Routes on the shell site

| Path | Upstream (variable, default) | Methods |
|---|---|---|
| `PUT …Softapps/*` | `APK_OS_UPSTREAM` `os-api:8080` | `PUT` with credential |
| `GET`/`HEAD` `…Softapps/**.json` | os-api, then `APK_STATIC_UPSTREAM` `web-static:80` on 404 | read |
| `/api/frames/*` | `APK_FRAMES_UPSTREAM` `unix//run/apk-frames/frames.sock` | read; writes guarded |
| `/api/os/*` | os-api | all |
| `/discovery*` | os-api | all |
| `/mqtt` (adds header `APK-Bus: /mqtt` to the site) | `APK_MQTT_UPSTREAM` `broker:9001` | WebSocket |
| `/manager*` | none, 404 with a text | all |
| `/plugins*` | `APK_NODE_UPSTREAM` `unix//run/apk-frames/node.sock` | all |
| `/plugins/<token>/ui/*` | `APK_PLUGIN_UI_DIR`/`<token>.sock`, prefix removed; `…/ui` gives 308 | all |
| `/plugins/snmp/api/*` | `APK_SNMP_UPSTREAM` `snmp:8140` | all |
| `/agents`, `/status` | supervisor through `node.sock` | `GET`/`HEAD`, else 405 |
| `/agents/*` | none, 404 | all |
| `/scan-api/<name>.php`, `…/api/<name>.php` | `APK_SCAN_API_UPSTREAM` `scan-api:9000`, FastCGI, root `/srv/scan-api` | all |
| `/api/files/ifc/*`, `/api/files/bcf/*` | `APK_FILES_UPSTREAM` `Storage-Portal:80` | `GET`/`HEAD`/`PUT`, else 405; 256 MiB body |
| `/api/files/*` | Storage-Portal | all |
| `/api/bim/*` | `APK_BIM_UPSTREAM` `bim:8150` | read open; writes guarded |
| `/library`, `/library/*` | `APK_BIM_LIBRARY_UPSTREAM` `bim:8160` | `GET`/`HEAD`, else 405 |
| `/api/tree.json`, `/api/grabbag` | web-static | read |
| `/api/*` (legacy) | os-api, with `Deprecation`, `Sunset: 2027-05-01`, `Link` | all |
| everything else | web-static | all |

## Sound site

Only `/api/os/*` and web-static, with the same credential rule.

## Environment

The compose file passes these names through: `APK_SITE_ADDRESS`, `APK_SOUND_SITE_ADDRESS`, `APK_GATEWAY_USER`, `APK_GATEWAY_PASSWORD_HASH`, `APK_FRAMES_UPSTREAM`, `APK_OS_UPSTREAM`, `APK_MQTT_UPSTREAM`, `APK_STATIC_UPSTREAM`, `APK_NODE_UPSTREAM`, `APK_PLUGIN_UI_DIR`, `APK_SNMP_UPSTREAM`, `APK_SCAN_API_UPSTREAM`, `APK_FILES_UPSTREAM`. A variable that you do not set stays unset in the container, so the Caddyfile default applies.

The Caddyfile also reads `APK_BIM_UPSTREAM` and `APK_BIM_LIBRARY_UPSTREAM`. The compose file does not pass them through.

## Volumes

| Volume | Mount | Holds |
|---|---|---|
| `apkaudio_gateway-data` | `/data` | The local certificate authority |
| `apkaudio_frames-socket` | `/run/apk-frames` | Relay sockets from NODE.BareMetal |

## Logs

JSON on stderr. Only legacy `/api/*` requests are logged, with `legacy_api: true`.

## Host network overlay

`Docker/docker-compose.host.yml` adds `host.docker.internal:host-gateway` and sets `APK_MQTT_UPSTREAM=host.docker.internal:9001`.
