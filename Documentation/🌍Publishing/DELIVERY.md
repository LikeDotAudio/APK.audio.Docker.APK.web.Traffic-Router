# Delivery — WEB.Traffic-Router

| | |
|---|---|
| **Built by** | `docker compose … build` on the bench, from the stack root (`context: ..`). Nothing else is copied in. |
| **Tested by** | `PODS/POD.THIN/WEB.Traffic-Router/SRC/tests/run.sh` — the route contract (`SRC/tests/routes.tsv`) against the built image, on a throwaway network with stub upstreams; and `RUN caddy validate` in `Docker/Dockerfile` — a Caddyfile that does not parse fails the build. The monorepo's smoke run records its result in [SMOKE.md](../🧩Manual%20and%20Artifacts/SMOKE.md). |
| **Started by** | `DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml` (`include:`), DockTor, or `WEB.Frontend-Assets/SRC/launcher/launch.py` (adds `docker-compose.host.yml` on host networking). |
| **Lands at** | container `Portal-Gateway`, image `portal-gateway:local`, `127.0.0.1:443` by default; `https://apk.local/` and `https://apk-sound.local/`. Volumes `apkaudio_gateway-data` (local CA) and `apkaudio_frames-socket` (shared with NODE.BareMetal's frames-relay). |
| **Source** | https://github.com/LikeDotAudio/APK.audio.Docker.APK.web.Gateway.git, a submodule of APK.audio under `PODS/POD.THIN/`. Pushed by the root's `.apk.scripts/deploy_all.py`. |

## Not automated

- No CI workflow (the route test is run by hand before push, like the root's checks) and no registry: the image is built locally and never pushed anywhere.
- No public URL: `apk.local` is a bench name; resolving it and trusting the local CA are manual steps.
- The password hash is set by hand in the environment; nothing provisions it.
- Changing a route means rebuilding and recreating the container (`admin off`).

## Delivered 2026-11-04 – 2026-11-06

From this repository's own commits (the commit message is the record):

- feat(gateway): route /api/bim/* to the BIM library (DATABASE.server.BIM) (`cbc0ac4`)
- docs(gateway): the /api/bim route (`4b5766a`)
- ROAD-3578: the BIM library app through the gateway, read only — /library[/*] and its wss socket (`db6e2ab`)
- ROAD-3583: the model archive through the gateway — /api/files/ifc/* and /api/files/bcf/* to Storage-Portal, GET/HEAD/PUT only (405 otherwise), 256 MiB body; 16 route rows (`efbea9f`)

## Delivered from the 2026-10-30 audit
- **Remote renamed and first release tagged** — `APK.audio.Docker.APK.web.Gateway` → `APK.audio.Docker.APK.web.Traffic-Router` (redirect kept) and tag `v1.0.0`, 2026-10-31 with the owner's go-ahead.

The gateway is the web tier's one published port in the THIN pod (`Portal-Gateway`, started with the portal broker's compose project `apk-audio`).

- **Route contract test** — `SRC/tests/run.sh` builds the image and sends the 56 rows of `SRC/tests/routes.tsv` ((site, method, path, credential) → status, upstream, path seen / redirect target) through it on a throwaway internal network, with `SRC/tests/stub.py` answering as every upstream (HTTP, the relay's unix sockets, a minimal FastCGI responder). Covers 401 for every unauthenticated write on both sites, the overlay fallback, plugin pages, scan-api, `/manager` and the legacy shim, and checks the access log. Verified: `run.sh` → 56/56, PASS; a single local command, not CI (the root verifies nothing on purpose).
- **Caddy pinned** — `Docker/Dockerfile` is `FROM caddy:2.11.4-alpine@sha256:6aeddd44…` (the version the bench built on) with the bump recipe beside it; hash-password hints use the built image. Verified: `docker build` + `caddy validate`.
- **GANTT special case → the Softapps tree's writable overlay** — `SRC/Caddyfile` sends every `PUT …Softapps/*` to os-api (server.py's `do_PUT` decides which paths it accepts) and reads `…Softapps/**/*.json` from os-api first, falling back to web-static on a 404 *or when os-api is down* (`lb_policy first`). No softapp or folder is named, so the router no longer mirrors `GANTT_URL_DIRS`. Verified: route rows for both spellings, `%3A`, saved and unsaved reads.
- **Scan-api and plugin pages by prefix** — `/scan-api/<name>.php` and `…/api/<name>.php` reach scan-api for any `[A-Za-z0-9_-]+` name (scan-api owns its list; no `.php` reaches web-static); `/plugins/<token>/ui/*` dials the relay's `<token>.sock` (`plugin_pages` snippet, inside `/plugins*`; `APK_PLUGIN_UI_DIR` replaces `APK_AES67_UPSTREAM`). Verified: route rows incl. a new script name, a missing plugin (502) and a traversal attempt. The SNMP `ui` redirect stays for old links until PLUGIN.SNMP advertises the softapp as its `ui_path` (handoff filed).
- **Legacy `/api/*` dated and logged** — every hit carries `Deprecation`, `Sunset: Sat, 01 May 2027` and a `successor-version` link to `/api/os/`, and the access log (stderr, JSON) records only legacy hits, tagged `legacy_api`. Verified: header rows and the log check in `run.sh`.
- **Which broker `/mqtt` reaches under the host overlay** — settled in `Docker/docker-compose.host.yml` and the README: Broker-Mosquitto's host listener on 9001, the one broker (Storage-Broker and Portal-Broker are decommissioned). The overlay order (after the broker's host overlay) is inherent to compose overlays and launch.py passes both.
- **SNMP page redirect dropped (final round)** — PLUGIN.SNMP advertises the NETWORK.Switch softapp as its `ui_path` in incoming/api (f86b147), so `SRC/Caddyfile` no longer names the softapp path; `/plugins/snmp/ui/` falls to the generic plugin-page route (no `snmp.sock`: 502). Verified: `SRC/tests/run.sh` 56/56.

## Delivered after the audit

- **`/api/files/*` → Storage-Portal's file store (owner's decision 2026-10-30, for SampleConversion)** — `SRC/Caddyfile` routes it, path kept, to `Storage-Portal:80` (`APK_FILES_UPSTREAM`); the PUT is behind the bench credential here like every write, and Storage-Portal trusts it as an in-network request. Before this, `/api/files/` fell to the legacy `/api/*` shim (os-api, 404). It is not on the sound site, and it is kept out of the legacy access log. Verified: `SRC/tests/run.sh` → 60/60 (GET open, PUT 401 without and 200 with the credential, sound site does not route it).
- **`/api/frames/*` is read-only (PLAN-3427.01)** — the orchestrator's panel save went with the shared gui-frames volume (panels are on the bus), so nothing behind `frames.sock` writes; the route stays for tree, frame, grabbag and config reads. The write-guard rows in `SRC/tests/routes.tsv` send `POST /api/frames/tree` (401 without, 200 with the credential) instead of the removed `/save`, and the `SRC/Caddyfile` auth note no longer names a panel write (`6c7a2e2`). Measured 2026-10-31: `SRC/tests/run.sh` → 60/60, PASS.

## Releases
- **Released `2.0.0`, tag `v2.0.0`** (2026-11-01, ROAD-3452, the owner's V2) — no SDK pin; every manifest says 2.0.0; GitHub release `v2.0.0`.
