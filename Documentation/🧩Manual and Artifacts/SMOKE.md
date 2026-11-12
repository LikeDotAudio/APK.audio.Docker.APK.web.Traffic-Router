# Smoke test — WEB.Traffic-Router

Is `WEB.Traffic-Router` deployed? Written by `.apk.scripts/smoke.py` from the module's own shape; what each check means is in that script's header.

← [Wiki home](../README.md)

**✅ PASS** — 2/2 checks, since 2026-11-12 00:15 EST

| Check | Target | Result | Detail |
|---|---|---|---|
| pushed | [APK.audio.Docker.APK.web.Traffic-Router](https://github.com/LikeDotAudio/APK.audio.Docker.APK.web.Traffic-Router.git) | ✅ | HEAD is on origin |
| container | `Portal-Gateway` | ✅ | running |

Re-run: `python3 .apk.scripts/smoke.py PODS/POD.THIN/WEB.Traffic-Router`

<!-- smoke:sig 0d42e9892836 since 2026-11-12 00:15 EST -->
