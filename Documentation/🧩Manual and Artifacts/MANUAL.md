# Manual — WEB.Traffic-Router

← [Wiki home](../README.md)

This manual uses ASD-STE100 Simplified Technical English.

## Purpose

WEB.Traffic-Router is the front door of the APK.audio web tier. It is a Caddy server on one published port. It sends each request to the correct service by its path.

It has no screen of its own. The picture shows its route contract file.

![Rows of the route contract: site, method, credential, status, service and path](../%F0%9F%93%B8Shots/route-table.png)

## Before you start

- Install Docker with Compose.
- Make the names `apk.local` and `apk-sound.local` point to the host.
- Make a password hash before you try to write.

## Set the write password

1. Run `docker run --rm portal-gateway:local caddy hash-password`.
2. Type the password at the prompt.
3. Set `APK_GATEWAY_PASSWORD_HASH` to the result.
4. In a Compose `.env` file, write each `$` as `$$`.
5. Set `APK_GATEWAY_USER` if you do not want the user name `apk`.

WARNING: Do not commit a password hash to the repository.

Until you set the hash, the gateway refuses every write with status 401.

## Start

1. Run `docker compose -f PODS/POD.databus/DATABUS.Broker.MQTT/Docker/docker-compose.portal-broker.yml up -d`.
2. Open `https://apk.local/` for the FrontEnd.
3. Open `https://apk.local/APK:OS/` for the OS.
4. Trust the local certificate authority by hand in your browser.

To start the gateway alone, run `docker compose -f PODS/POD.THIN/WEB.Traffic-Router/Docker/docker-compose.yml up -d --build`.

## Open it to other computers

CAUTION: The port listens on `127.0.0.1` only. Set the password before you widen it.

1. Set `APK_GATEWAY_BIND=0.0.0.0`.
2. Start the service again.

## Change a route

1. Edit `SRC/Caddyfile`.
2. Add a row to `SRC/tests/routes.tsv`.
3. Run `SRC/tests/run.sh`. It needs Docker.
4. Build the image again. The image holds the Caddyfile.

## Troubleshooting

| Problem | Cause | Action |
|---|---|---|
| Every write gives 401 | No password hash, or wrong credential | Set the hash and use the user name `apk` |
| The browser warns about the certificate | The local authority is not trusted | Trust the authority in the `apkaudio_gateway-data` volume |
| The Midi window stays blank | `apk-sound.local` does not resolve or is not trusted | Fix the name and the trust |
| `/manager` gives 404 | DockTor is not routed | Open `http://127.0.0.1:8765/` on the host |
| A plugin page gives 502 | No relay socket for that token | Check the NODE.BareMetal relay |
| `/api/frames` gives 502 | The relay or the orchestrator does not run | Start the node services |
| A new route does nothing | The image is old | Build the image again |

## Limits

- All `GET` and `HEAD` requests are open to anyone who can reach the port.
- There is no admin API. You change routes only by a new build.
- The legacy `/api/*` routes end on 2027-05-01.
