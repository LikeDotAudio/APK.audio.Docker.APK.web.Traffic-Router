# WEB.Traffic-Router

The web tier's front door: Caddy on one published port (`Portal-Gateway`, image `portal-gateway:local`).
It gives the editor, the OS and the bus **one origin**, so no page guesses which server it is talking to.
DockTor is deliberately *not* behind it.
The wiki — principles, architecture, delivery — is in [Documentation/](Documentation/README.md).

| Path | Upstream | Auth |
|---|---|---|
| `/api/frames/*` | the orchestrator, agent #25 on the BareMetal node, through NODE.BareMetal's `frames-relay` socket (`APK_FRAMES_UPSTREAM`, default `unix//run/apk-frames/frames.sock`; the relay dials `127.0.0.1:$APK_FRAMES_PORT` from `POD.THICK/NODE.BareMetal/Docker/orchestrator.env`, 8090 today) — a socket, because a host firewall drops bridge → host connections | writes |
| `/api/os/*` | `os-api:8080` (`APK_OS_UPSTREAM`) — [WEB.OsApi](../WEB.OsApi/), whose `server.py` folds `/api/os/x` back to `/api/x` | writes |
| `PUT /APK:Softapps/TIME/TIME.gantt/*`, `PUT /Softapps/TIME/TIME.gantt/*` | `os-api:8080` — the GANTT editor's save, server.py's `do_PUT` | writes |
| `GET`/`HEAD` `/APK:Softapps/TIME/TIME.gantt/<name>.json` (either spelling) | `os-api:8080` first — the saved project in its `os-gantt` volume; a 404 there (never saved on this node) falls back to `web-static:80`'s baked file | — |
| `/mqtt` | `broker:9001` (`APK_MQTT_UPSTREAM`) — the portal broker (`Portal-Broker`, POD.databus) | — |
| `/manager*` | not routed — a 404 that says to open DockTor at `http://127.0.0.1:8765/` on the bench (PLAN-3361.01) | — |
| `/plugins*` | the node's plugin gateway on `:8100` (NODE.BareMetal's supervisor), through the relay's `node.sock` (`APK_NODE_UPSTREAM`, default `unix//run/apk-frames/node.sock`). Only `/plugins` is routed there; the rest of `:8100` can restart agents and stays off the web (PLAN-3404.01) | writes |
| `/plugins/aes67/ui/*` | PLUGIN.AES67's pages, prefix stripped, through the relay's `aes67.sock` (`APK_AES67_UPSTREAM`); AES67 binds the host's loopback (PLAN-3403.01) | writes |
| `/plugins/snmp/api/*` (prefix kept) | PLUGIN.SNMP's switch engine by service name, `snmp:8140` (`APK_SNMP_UPSTREAM`); SNMP publishes no port (PLAN-3403.01) | writes |
| `/plugins/snmp/ui`, `/plugins/snmp/ui/*` | a 302 to the NETWORK.Switch softapp (`/APK:Softapps/HARDWARE_AND_NETWORK/NETWORK.Switch/SWITCH/index.html`): the engine has no page since PLAN-3416.01 | — |
| `/scan-api/(db_status\|get_peaks\|upload_peak).php`, and any `…/api/<same name>.php` | Scanalyzer's own php-fpm stack by FastCGI, `scan-api:9000` (`APK_SCAN_API_UPSTREAM`), root `/srv/scan-api`. The second spelling is the one the built app fetches beside its page; any other `.php` is web-static's 404 (PLAN-3424.01) | writes |
| `/api/tree.json`, `/api/grabbag` | `web-static:80` — the editor's snapshot files, not routes | — |
| `/api/*` (legacy, unprefixed) | `os-api:8080` | writes |
| everything else | `web-static:80` (`APK_STATIC_UPSTREAM`) — [WEB.Frontend-Assets](../WEB.Frontend-Assets/) | — |

"Writes" means every method except `GET`, `HEAD` and `OPTIONS`, on any path. The default credential is a lock: until
`APK_GATEWAY_PASSWORD_HASH` is set (user `APK_GATEWAY_USER`, default `apk`), every write answers **401**. Mint a hash
with `docker run --rm caddy:2-alpine caddy hash-password`; in a compose `.env` write each `$` as `$$`.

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
There are no tests; `caddy validate` in the Dockerfile is the check.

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
**Smoke test** — ✅ PASS 2/2 since 2026-10-30 12:51 EDT — [results](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)
<!-- /wiki:smoke -->
