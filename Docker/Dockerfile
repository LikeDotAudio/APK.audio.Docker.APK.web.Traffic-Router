# APK.audio — gateway image: Caddy and this stack's Caddyfile, nothing else.
#   docker compose -f 'APK:PODS/POD:APK_THIN/APK:web:Traffic-Router/Docker/docker-compose.yml' build
# ⚠️ The build context is THIS STACK'S ROOT (`context: ..`), not the repo root:
#    the image needs one text file, SRC/Caddyfile, and a repo-root context would
#    ship the whole checkout to the daemon to copy it. The stack root holds
#    Docker/, SRC/ and a README, so nothing here needs a .dockerignore.
#
# Baked in, not bind-mounted: the Caddyfile turns the admin API off, so the
# routes change by rebuild and never by a live POST — and an image that carries
# its own routes is the same gateway wherever it is pulled. PLAN-3314.01.

FROM caddy:2-alpine

COPY SRC/Caddyfile /etc/caddy/Caddyfile

# Fail the BUILD on a Caddyfile that does not parse, not the first `up`. The
# placeholders are read at run time, so a missing variable is not an error here.
RUN caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile

EXPOSE 443
