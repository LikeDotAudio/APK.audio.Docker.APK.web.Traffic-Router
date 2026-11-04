#!/usr/bin/env bash
# WEB.Traffic-Router — the route contract test. ONE local command:
#     PODS/POD.THIN/WEB.Traffic-Router/SRC/tests/run.sh
# Builds the gateway image from Docker/Dockerfile, starts it on a THROWAWAY
# internal network beside stub.py (one container aliased as every upstream:
# os-api, web-static, broker, snmp, scan-api, plus the relay's three sockets),
# sends every row of routes.tsv through it (check.py) and checks that the access
# log holds the legacy /api/* hits and nothing else. Everything it starts is
# named apk-route-test-<pid>-* and removed on exit; it publishes no port and
# touches no running container, network or volume of the bench.
# Needs: docker, and the python image below (APK_ROUTE_TEST_PYTHON overrides).
# Exit 0 = every route as expected.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STACK="$(cd "$HERE/../.." && pwd)"
PYTHON_IMAGE="${APK_ROUTE_TEST_PYTHON:-python:3.12-slim}"
IMAGE=portal-gateway:route-test
ID="apk-route-test-$$"

cleanup() {
    docker rm -f "$ID-gw" "$ID-stub" >/dev/null 2>&1 || true
    docker network rm "$ID" >/dev/null 2>&1 || true
    docker volume rm "$ID-sock" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "== build $IMAGE (Docker/Dockerfile: caddy validate runs here)"
docker build -q -f "$STACK/Docker/Dockerfile" -t "$IMAGE" "$STACK" >/dev/null

# A real credential for the test only: the image's default hash is a lock.
HASH="$(docker run --rm "$IMAGE" caddy hash-password --plaintext route-test)"

docker network create --internal "$ID" >/dev/null
docker volume create "$ID-sock" >/dev/null

docker run -d --name "$ID-stub" --network "$ID" \
    --network-alias os-api --network-alias web-static --network-alias broker \
    --network-alias snmp --network-alias scan-api --network-alias bim \
    -v "$ID-sock:/run/apk-frames" -v "$HERE:/t:ro" \
    "$PYTHON_IMAGE" python -I /t/stub.py >/dev/null

for _ in $(seq 50); do
    docker logs "$ID-stub" 2>&1 | grep -q 'stub: ready' && break
    sleep 0.2
done

docker run -d --name "$ID-gw" --network "$ID" \
    --network-alias apk.local --network-alias apk-sound.local \
    -v "$ID-sock:/run/apk-frames" \
    -e APK_GATEWAY_PASSWORD_HASH="$HASH" \
    -e APK_FILES_UPSTREAM=os-api:8081 \
    "$IMAGE" >/dev/null

echo "== routes ($HERE/routes.tsv)"
status=0
docker run --rm --network "$ID" -v "$HERE:/t:ro" "$PYTHON_IMAGE" \
    python -I /t/check.py /t/routes.tsv || status=1

echo "== access log: legacy /api/* hits only"
# Every access line must be a legacy URI (a refused write to one is a hit too,
# logged before the handler tags it), and both legacy reads must be tagged.
access="$(docker logs "$ID-gw" 2>&1 | grep '"logger":"http.log.access' || true)"
uris="$(echo "$access" | grep -o '"uri":"[^"]*"' | sort -u || true)"
tagged="$(echo "$access" | grep -c '"legacy_api":"true"' || true)"
expected="$(printf '%s\n' '"uri":"/api/netbox/config"' '"uri":"/api/poke"')"
if [ "$uris" = "$expected" ] && [ "$tagged" = 2 ]; then
    echo "ok   only legacy URIs logged ($(echo "$uris" | tr '\n' ' ')), $tagged tagged legacy_api"
else
    echo "FAIL access log: URIs [$uris], $tagged tagged legacy_api"
    status=1
fi

[ "$status" = 0 ] && echo "PASS" || echo "FAIL"
exit "$status"
