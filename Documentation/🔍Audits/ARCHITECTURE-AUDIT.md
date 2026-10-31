# 🔍 Architecture audit — WEB.Traffic-Router (2026-10-30)

Audited against the APK.audio multi-repo architecture standard: coupling, boundaries, duplication, contracts.
← [Audits](INDEX.md) · Improvements: [🛣Roadmap/IMPROVEMENTS.md](../%F0%9F%9B%A3Roadmap/IMPROVEMENTS.md)

## Bounded context
The web tier's single published port: a Caddy gateway that routes one origin (`apk.local`) to os-api, web-static, the bus WebSocket, the node's `/plugins` gateway, AES67's page, the SNMP engine API and Scanalyzer's FastCGI, plus a second site (`apk-sound.local`) for sound frames; guards every non-read method with basic auth. Caddyfile + Dockerfile + two compose files (all read).

## Context map
| Talks to | How (topic / endpoint / file / import) | Relationship |
|---|---|---|
| WEB.OsApi (`os-api:8080`) | `/api/os/*`, legacy `/api/*`, GANTT PUT/GET | Customer–Supplier |
| WEB.Frontend-Assets (`web-static:80`) | catch-all, `/api/tree.json`, `/api/grabbag`, GANTT fallback | Customer–Supplier |
| DATABUS.Broker.MQTT (`broker:9001`) | `/mqtt` WebSocket; `APK-Bus: /mqtt` header | Customer–Supplier |
| NODE.BareMetal frames-relay | unix sockets `frames.sock`, `node.sock`, `aes67.sock` in shared volume `apkaudio_frames-socket` | Customer–Supplier via shared volume |
| PLUGIN.AES67 | `/plugins/aes67/ui/*` via `aes67.sock` | Customer–Supplier (deliberate port exception) |
| PLUGIN.SNMP / NETWORK.Switch softapp | `/plugins/snmp/api/*` → `snmp:8140`; `/plugins/snmp/ui` redirect to the softapp path | Customer–Supplier |
| SCANALYZER.Like.audio scan-api | FastCGI `scan-api:9000`, three named PHP scripts | Customer–Supplier |
| DATABUS.Broker.MQTT portal-broker compose | `include:`s this compose; host overlay must come after its host overlay | Upstream owner of startup order |
| OS `sound-site.js` | `apk.<rest>` ⇒ `apk-sound.<rest>` naming rule | Shared Kernel by convention |

## Scorecard
| Category | Score (0–3) | Finding |
|---|---|---|
| Coupling & Cohesion | 2 | Delivered 2026-10-30: the GANTT folder, Scanalyzer's script names and the AES67 token are gone from the routes (writable overlay, prefix routes). Left: the SNMP compatibility redirect names the NETWORK.Switch softapp path until PLUGIN.SNMP advertises it (handoff filed). |
| Boundary Integrity | 2 | It is the HTTP anti-corruption point (one origin, auth at the door, admin API off); it still rewrites two path spellings for backends (`/Softapps/` → `/APK:Softapps/` for os-api, `<name>.php` for FastCGI), which is the door's job but is backend shape. |
| Duplication Control | 3 | Snippets keep the two sites from drifting, and the GANTT path is no longer mirrored from server.py. |
| Testing & Contracts | 3 | `SRC/tests/run.sh`: a 56-row route table (method, path → upstream/status, every unauthenticated write a 401) run against the built image, plus the access-log check. |
| Change management | 2 | Caddy pinned by tag and digest; the legacy `/api/*` has `Deprecation`/`Sunset` (2027-05-01) and a caller log. No repo tags (needs owner). |
Score key: 3 meets the standard · 2 minor gaps · 1 significant gaps · 0 absent / violated.

## Findings
1. GOOD — authentication is enforced by method, not by route list: `guard_writes` ([SRC/Caddyfile:93](../../SRC/Caddyfile)) makes every non-GET/HEAD/OPTIONS a write needing `bench_credentials` ([SRC/Caddyfile:64](../../SRC/Caddyfile)), and the default hash is an unrecoverable lock, so an unconfigured gateway is closed for writes.
2. GOOD — `admin off` and routes baked into the image ([Docker/Dockerfile](../../Docker/Dockerfile)), validated at build; every upstream is an `APK_*_UPSTREAM` variable so the host overlay re-points without editing ([Docker/docker-compose.host.yml](../../Docker/docker-compose.host.yml)).
3. GOOD — DockTor is deliberately not routed and answers an explicit 404 explaining why (`/manager*`), so docker.sock is never reachable through the LAN door.
4. **Needs owner: repo tags and the remote's name.** There are no release tags, and the GitHub remote is still named `APK.audio.Docker.APK.web.Gateway` ([SMOKE.md](../%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)). Publishing tags and renaming a GitHub repository are the owner's to do.

Delivered findings (GANTT special case, enumerated Scanalyzer names and plugin token, legacy `/api/*` without a date, the unsettled host-overlay broker, the floating base image, no route test) are recorded in [🌍Publishing/DELIVERY.md](../%F0%9F%8C%8DPublishing/DELIVERY.md#delivered-from-the-2026-10-30-audit).
