# APK:web:Traffic-Router

The web tier's front door: Caddy on one published port (`Portal-Gateway`, image `portal-gateway:local`).
It gives the editor, the OS, the bus and DockTor **one origin**, so no page guesses which server it is talking to.

| Path | Upstream | Auth |
|---|---|---|
| `/api/frames/*` | orchestrator, agent #25 on the BareMetal node, through NODE.BareMetal's `frames-relay` socket (`APK_FRAMES_UPSTREAM`, default `unix//run/apk-frames/frames.sock`; the relay dials `127.0.0.1:$APK_FRAMES_PORT` from `POD.THICK/NODE.BareMetal/Docker/orchestrator.env`) — a socket, because a host firewall drops bridge → host connections | writes |
| `/api/os/*` | `os-api:8080` — [APK:web:OsApi](../APK:web:OsApi/) | writes |
| `/mqtt` | `broker:9001` — the portal broker (`Portal-Broker`, POD.databus) | — |
| `/manager/*` | not routed — a 404 that says to open DockTor at `http://127.0.0.1:8765/` on the bench (PLAN-3361.01) | — |
| `/api/*` (legacy, unprefixed) | `os-api:8080` | writes |
| everything else | `web-static:80` — [APK:web:Frontend-Assets](../APK:web:Frontend-Assets/) | — |

"Writes" means every method except `GET`, `HEAD` and `OPTIONS`, on any path (the GANTT editor's `PUT` under
`/APK:Softapps/TIME/GANTT/` goes to os-api the same way). The default credential is a lock: until
`APK_GATEWAY_PASSWORD_HASH` is set, every write answers **401**.

| | |
|---|---|
| **Recipe** | `Docker/Dockerfile`, `Docker/docker-compose.yml`, `Docker/docker-compose.host.yml` |
| **Source** | `SRC/` (this repository — https://github.com/LikeDotAudio/APK.audio.Docker.APK.web.Gateway.git) — `SRC/Caddyfile`, the routes, baked into the image |
| **Build context** | the stack root (`Docker/` + `SRC/`; no repo-root context, no ignore file needed) |
| **Publishes** | `${APK_GATEWAY_BIND:-127.0.0.1}:${APK_GATEWAY_PORT:-443}` → 443, `tls internal` for `apk.local` and `apk-sound.local` |
| **Volume** | `apkaudio_gateway-data` — the local CA `tls internal` mints |

**The sound site** (PLAN-3315.01) is a second registrable name, `apk-sound.local` (`APK_SOUND_SITE_ADDRESS`), the
last block of the Caddyfile. It serves only `/api/os/*` (reads open, writes guarded) and web-static — no `/api/frames`,
`/mqtt` or `/manager` — so the shell can frame Midi, Mixer, the hidden sound host and the Sampler in **another renderer
process** and replace a frame that stops answering. The shell derives the name (`apk.<rest>` ⇒ `apk-sound.<rest>`,
`APK:web:Frontend-Assets/SRC/APK:OS/Apps/Web/sound-site`), so both must resolve and the local CA must be trusted for both; an untrusted certificate
shows up as a blank Midi window. Every response on both sites carries `Origin-Agent-Cluster: ?1`.
Each site is assembled from the snippets at the top of that file (`local_site`, `guard_writes`, `os_api`,
`web_static`), so the second origin imports the same guard and upstreams instead of restating them.
Started with the portal broker (`POD.databus/DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml`), which `include:`s this stack. PLAN-3314.01.

---

*© 2026 — Written & Maintained by Anthony P. Kuzub. MIT Licence.*
