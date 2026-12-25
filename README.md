# WEB.Traffic-Router

The web tier's front door: Caddy on one published port (`Portal-Gateway`, image `portal-gateway:local`).
It gives the editor, the OS and the bus **one origin**, so no page guesses which server it is talking to.
DockTor is deliberately *not* behind it.
The wiki — principles, architecture, delivery — is in [Documentation/](Documentation/README.md).
[Manual](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/MANUAL.md) · [Contracts](Documentation/%F0%9F%A4%9DStandards%20and%20Protocols/CONTRACTS.md) · [Character](Documentation/%F0%9F%8F%9BPhilosophy/CHARACTER.md) · [Ideas](Documentation/%F0%9F%92%A1Notes%20and%20Ideas/DEVELOPMENT-IDEAS.md)

| Path | Upstream | Auth |
|---|---|---|
| `/api/frames/*` | the orchestrator, agent #25 on the BareMetal node, through NODE.BareMetal's `frames-relay` socket (`APK_FRAMES_UPSTREAM`, default `unix//run/apk-frames/frames.sock`; the relay dials `127.0.0.1:$APK_FRAMES_PORT` from `POD.THICK/NODE.BareMetal/Docker/orchestrator.env`, 8090 today) — a socket, because a host firewall drops bridge → host connections | writes |
| `/api/os/*` | `os-api:8080` (`APK_OS_UPSTREAM`) — [WEB.OsApi](../WEB.OsApi/), whose `server.py` folds `/api/os/x` back to `/api/x` | writes |
| `PUT /APK:Softapps/*`, `PUT /Softapps/*` | `os-api:8080` — the Softapps tree's **writable overlay**; server.py's `do_PUT` decides which paths it accepts (the GANTT editor's projects today). No softapp or folder is named here | writes |
| `GET`/`HEAD` `…Softapps/**/<name>.json` (either spelling, sent as `/APK:Softapps/…`) | `os-api:8080` first — a saved file in its overlay (the `os-gantt` volume); a 404 there (never saved, or not a writable folder), or os-api down, falls back to `web-static:80`'s shipped file | — |
| `/mqtt` | `broker:9001` (`APK_MQTT_UPSTREAM`) — Broker-Mosquitto, the one broker (DATABUS.Broker.MQTT); under the host overlay its host listener `host.docker.internal:9001` | — |
| `/manager*` | not routed — a 404 that says to open DockTor at `http://127.0.0.1:8765/` on the bench (PLAN-3361.01) | — |
| `/plugins*` | the node's plugin gateway on `:8100` (NODE.BareMetal's supervisor), through the relay's `node.sock` (`APK_NODE_UPSTREAM`, default `unix//run/apk-frames/node.sock`). Only `/plugins` is routed there; the rest of `:8100` can restart agents and stays off the web (PLAN-3404.01) | writes |
| `/agents`, `/status` (exact) | the same supervisor's roster and status, each agent's `serving` word from its loopback telemetry included, through `node.sock`. **GET/HEAD only**: any other method is a 405 (after the credential's 401), and `/agents/*` — the unauthenticated start/stop/restart — is a gateway 404 for every method (ROAD-3478) | read only |
| `/plugins/<token>/ui/*` | a plugin's own page, **by prefix**: prefix stripped, through the relay's `<token>.sock` in `APK_PLUGIN_UI_DIR` (default `/run/apk-frames`); `<token>` is `[a-z0-9_-]+`, a token with no socket is a 502. Only PLUGIN.AES67 has one today (`aes67.sock`; it binds the host's loopback, PLAN-3403.01). The bare `…/ui` 308s to `…/ui/` | writes |
| `/plugins/snmp/api/*` (prefix kept) | PLUGIN.SNMP's switch engine by service name, `snmp:8140` (`APK_SNMP_UPSTREAM`); SNMP publishes no port (PLAN-3403.01) | writes |
| `/scan-api/<name>.php`, and any `…/api/<name>.php` | Scanalyzer's own php-fpm stack by FastCGI, `scan-api:9000` (`APK_SCAN_API_UPSTREAM`), root `/srv/scan-api`, **by prefix**: `<name>` is `[A-Za-z0-9_-]+` and scan-api decides which exist (an unknown one is its 404), so a new endpoint needs no edit here. The second spelling is the one the built app fetches beside its page (PLAN-3424.01) | writes |
| `/api/files/*` (path kept) | Storage-Portal's file store, `Storage-Portal:80` (`APK_FILES_UPSTREAM`, DATABASE.server.SQL) — SampleConversion's audio by URL. The PUT is authenticated **here**; Storage-Portal accepts it because it arrives from this in-network container, and owns the path rules, size cap and no-overwrite. Not on the sound site | writes |
| `/api/tree.json`, `/api/grabbag` | `web-static:80` — the editor's snapshot files, not routes | — |
| `/api/*` (legacy, unprefixed) | `os-api:8080` — **deprecated**: every answer carries `Deprecation`, `Sunset: Sat, 01 May 2027` and `Link: </api/os/>; rel="successor-version"`, and is the only request in the access log (`docker logs Portal-Gateway 2>&1 \| grep legacy_api` lists the callers still to move). Removed on the Sunset date | writes |
| everything else | `web-static:80` (`APK_STATIC_UPSTREAM`) — [WEB.Frontend-Assets](../WEB.Frontend-Assets/) | — |

"Writes" means every method except `GET`, `HEAD` and `OPTIONS`, on any path. The default credential is a lock: until
`APK_GATEWAY_PASSWORD_HASH` is set (user `APK_GATEWAY_USER`, default `apk`), every write answers **401**. Mint a hash
with `docker run --rm portal-gateway:local caddy hash-password`; in a compose `.env` write each `$` as `$$`.

Every response of the shell's site carries `APK-Bus: /mqtt`, which is how the shell knows a broker is behind this
origin (PLAN-3327.01). Every response of both sites carries `Origin-Agent-Cluster: ?1`.

| | |
|---|---|
| **Recipe** | `Docker/Dockerfile`, `Docker/docker-compose.yml`, `Docker/docker-compose.host.yml` |
| **Source** | `SRC/Caddyfile` — the routes, baked into the image (this repository: https://github.com/LikeDotAudio/APK.audio.Docker.APK.web.Gateway.git) |
| **Build context** | the stack root (`Docker/` + `SRC/`; no repo-root context, no ignore file needed). The build runs `caddy validate`, so a Caddyfile that does not parse fails the build, not the first `up`. |
| **Publishes** | `${APK_GATEWAY_BIND:-127.0.0.1}:${APK_GATEWAY_PORT:-443}` → 443, `tls internal` for `apk.local` (`APK_SITE_ADDRESS`) and `apk-sound.local` (`APK_SOUND_SITE_ADDRESS`) |
| **Volumes** | `apkaudio_gateway-data` — the local CA `tls internal` mints; `apkaudio_frames-socket` at `/run/apk-frames` — shared with NODE.BareMetal's `frames-relay`, which keeps `frames.sock`, `node.sock` and `aes67.sock` there |
| **Compose project** | `apk-audio`, so `os-api`, `web-static`, `broker` and `scan-api` resolve on `apk-audio_default` |
| **Host overlay** | `docker-compose.host.yml` keeps the gateway on the bridge, adds `host.docker.internal:host-gateway` and points `/mqtt` at `host.docker.internal:9001`, for when the portal broker's host overlay moves it onto the host network |
| **Admin API** | off — the routes change by rebuild, never by a live POST |

**The sound site** (PLAN-3315.01) is a second registrable name, `apk-sound.local`, the last block of the Caddyfile.
It serves only `/api/os/*` (reads open, writes guarded) and web-static — no `/api/frames`, `/mqtt` or `/manager` — so
the shell can frame Midi, Mixer, the hidden sound host and the Sampler in **another renderer process** and replace a
frame that stops answering. The shell derives the name (`apk.<rest>` ⇒ `apk-sound.<rest>`,
`PODS/POD.THIN/OS/Apps/Web/sound-site/sound-site.js`), so both must resolve and the local CA must be trusted for both;
an untrusted certificate shows up as a blank Midi window. Each site is assembled from the snippets at the top of the
Caddyfile (`bench_credentials`, `local_site`, `guard_writes`, `os_api`, `web_static`), so the second origin imports the
same guard and upstreams instead of restating them.

## Run

Normally started with the portal broker, whose compose file `include:`s this stack (PLAN-3314.01):

```bash
docker compose -f PODS/POD.databus/DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml up -d
```

On its own: `docker compose -f PODS/POD.THIN/WEB.Traffic-Router/Docker/docker-compose.yml up -d --build`.
The bench launcher (`WEB.Frontend-Assets/SRC/launcher/launch.py`) starts the portal-broker file and, on host
networking, passes this stack's `docker-compose.host.yml` after the broker's own overlay (`HOST_NET_OVERLAYS`). Then open `https://apk.local/` (FrontEnd) or `https://apk.local/APK:OS/` (the OS).
## Test

```bash
PODS/POD.THIN/WEB.Traffic-Router/SRC/tests/run.sh
```

The route contract: [`SRC/tests/routes.tsv`](SRC/tests/routes.tsv) lists (site, method, path, credential) → status,
which upstream answers and the path it receives (or the redirect target). `run.sh` builds the image (so
`caddy validate` runs too), starts it on a throwaway internal network beside one stub that answers as every
upstream (`SRC/tests/stub.py`: HTTP, the relay's unix sockets and a minimal FastCGI responder), sends every row
(`SRC/tests/check.py`) — including the 401 for every unauthenticated write — and checks that the access log holds
the legacy `/api/*` hits and nothing else. It publishes no port and touches nothing of the bench's; all it starts is
named `apk-route-test-<pid>-*` and removed on exit. A route changed in the Caddyfile needs its row here.

## 🏛 Philosophy

- **One origin, routed by prefix.** Two servers once answered `/api/tree` with different shapes; each now owns a
  prefix (`/api/frames`, `/api/os`) and the gateway routes on it — `SRC/Caddyfile`, header comment.
- **Auth at the door, by method.** Nothing behind the gateway authenticates, so every non-reading method on any path
  needs the credential (`guard_writes`). Matching on method, not on a route list, guards a new write route the day it
  lands. The shipped hash is a lock, not a password: refuse until configured (`bench_credentials`).
- **Loopback until widened on purpose.** The port binds `127.0.0.1` unless `APK_GATEWAY_BIND` says otherwise
  (`Docker/docker-compose.yml`), and DockTor, which holds `docker.sock`, is never routed (`handle /manager*`).
- **One door for plugins, too.** A plugin with a page is served under `/plugins/<token>/ui/`, never on a host
  port of its own; a host-loopback service is reached through a relay socket, a bridge service by its compose name
  (`SRC/Caddyfile`, the plugins block).
- **Declared, not inferred.** The shell finds the bus from the `APK-Bus` header rather than guessing a broker port
  from the hostname (`SRC/Caddyfile`, the bus block).
- **Isolation by site.** Sound frames run on a second registrable name so a stuck worklet cannot freeze the desktop
  (`apk-sound.local` block, `Origin-Agent-Cluster` in `local_site`).
- **Baked, not mounted; no duplication.** The Caddyfile is copied into the image and validated at build
  (`Docker/Dockerfile`); shared policy lives once in snippets, so the two sites cannot drift apart.
- **Upstreams are variables.** Every upstream is an `APK_*_UPSTREAM` with the compose name as default, so the host
  overlay re-points one without editing the Caddyfile (`Docker/docker-compose.host.yml`).

## 🛣 Plans

None in this repository. Plans live in `Documentation/🛣Roadmap/roadmap.htm` at the APK.audio root.

---

*© 2026 — Written & Maintained by Anthony P. Kuzub. MIT Licence.*

<!-- wiki:smoke -->
**Smoke test** — ✅ PASS 2/2 since 2026-11-12 00:15 EST — [results](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)
<!-- /wiki:smoke -->
