# Delivery — WEB.Traffic-Router

| | |
|---|---|
| **Built by** | `docker compose … build` on the bench, from the stack root (`context: ..`). Nothing else is copied in. |
| **Tested by** | `RUN caddy validate` in `Docker/Dockerfile` — a Caddyfile that does not parse fails the build. No other tests. The monorepo's smoke run records its result in [SMOKE.md](../🧩Manual%20and%20Artifacts/SMOKE.md). |
| **Started by** | `DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml` (`include:`), DockTor, or `WEB.Frontend-Assets/SRC/launcher/launch.py` (adds `docker-compose.host.yml` on host networking). |
| **Lands at** | container `Portal-Gateway`, image `portal-gateway:local`, `127.0.0.1:443` by default; `https://apk.local/` and `https://apk-sound.local/`. Volumes `apkaudio_gateway-data` (local CA) and `apkaudio_frames-socket` (shared with NODE.BareMetal's frames-relay). |
| **Source** | https://github.com/LikeDotAudio/APK.audio.Docker.APK.web.Gateway.git, a submodule of APK.audio under `PODS/POD.THIN/`. Pushed by the root's `.apk.scripts/deploy_all.py`. |

## Not automated

- No CI workflow and no registry: the image is built locally and never pushed anywhere.
- No public URL: `apk.local` is a bench name; resolving it and trusting the local CA are manual steps.
- The password hash is set by hand in the environment; nothing provisions it.
- Changing a route means rebuilding and recreating the container (`admin off`).
