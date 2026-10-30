# Principles — WEB.Traffic-Router

The rules this gateway keeps, each pointed at the line that keeps it. Ecosystem rules are not restated here:
see the root [Dockers doctrine](../../../../../Documentation/🏛Philosophy/Dockers/readme.Dockers.md) and its
[golden rule](../../../../../Documentation/🏛Philosophy/Dockers/goldenrule.md).

| Principle | Kept by |
|---|---|
| **One origin, routed by prefix.** The orchestrator and `server.py` once both answered `/api/tree` with different shapes; each now owns a prefix and the gateway routes on it. | `SRC/Caddyfile:1-26` (header), `handle /api/frames/*` at `:156`, `os_api` snippet at `:105` |
| **Auth at the door, by method, not by route list.** Nothing behind it authenticates, so every method other than `GET`/`HEAD`/`OPTIONS` on any path needs the bench credential. A new write route is guarded the day it lands. | `(guard_writes)` at `SRC/Caddyfile:93-101`, imported by both sites at `:123` and `:317` |
| **The shipped credential is a lock.** The default hash came from random bytes that were thrown away; until `APK_GATEWAY_PASSWORD_HASH` is set every write is 401. | `(bench_credentials)` at `SRC/Caddyfile:64-66` |
| **Loopback until widened on purpose.** | `ports:` in `Docker/docker-compose.yml` — `${APK_GATEWAY_BIND:-127.0.0.1}` |
| **DockTor is never behind it.** It holds `docker.sock`; `/manager*` is a 404 that points to the bench URL. | `handle /manager*` at `SRC/Caddyfile:186` |
| **One door for plugins.** A plugin page lives under `/plugins/<token>/ui/`, never on a host port of its own; host-loopback services through a relay socket, bridge services by compose name. | `SRC/Caddyfile:200-233` |
| **Declared, not inferred.** The shell finds the bus from the `APK-Bus: /mqtt` header, not from a guessed port. | `header >APK-Bus "/mqtt"` at `SRC/Caddyfile:174` |
| **Isolation by site.** Sound frames run on a second registrable name so a stuck worklet runs in another renderer process. | `{$APK_SOUND_SITE_ADDRESS:apk-sound.local}` at `SRC/Caddyfile:315`; `Origin-Agent-Cluster` in `(local_site)` at `:83` |
| **Baked, not mounted; validated at build.** Routes change by rebuild; the admin API is off. | `Docker/Dockerfile` (`COPY` + `caddy validate`), `admin off` at `SRC/Caddyfile:50` |
| **Policy written once.** Both sites are assembled from the same snippets, so they cannot drift. | `import` lines at `SRC/Caddyfile:122-123`, `:316-319` |
| **Upstreams are variables.** Every upstream is an `APK_*_UPSTREAM` with the compose name as default; overlays re-point one without editing the Caddyfile. | every `reverse_proxy {$APK_…}`; `Docker/docker-compose.host.yml` |
| **Compose declares only what the container reads.** No `env_file` (the Caddyfile reads no port from `orchestrator.env`) and no `extra_hosts` in the base file; the host overlay adds `host.docker.internal` because only it leaves the network. | `Docker/docker-compose.yml`, `Docker/docker-compose.host.yml` (LOOSE-web-traffic-router-compose) |

## Where the code bends a rule

- **The host overlay does not choose a broker.** On host networking `/mqtt` goes to `host.docker.internal:9001`,
  which is also where Storage-Broker listens; the overlay says so and does not settle which one answers
  (`Docker/docker-compose.host.yml` header).
- **Reads are open.** Anyone who reaches the port can `GET` everything behind it — accepted because the static site
  publishes the same answers as files, and the port is loopback by default.
