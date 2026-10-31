# APK.audio — gateway image: Caddy and this stack's Caddyfile, nothing else.
#   docker compose -f 'PODS/POD.THIN/WEB.Traffic-Router/Docker/docker-compose.yml' build
# ⚠️ The build context is THIS STACK'S ROOT (`context: ..`), not the repo root:
#    the image needs one text file, SRC/Caddyfile, and a repo-root context would
#    ship the whole checkout to the daemon to copy it. The stack root holds
#    Docker/, SRC/ and a README, so nothing here needs a .dockerignore.
#
# Baked in, not bind-mounted: the Caddyfile turns the admin API off, so the
# routes change by rebuild and never by a live POST — and an image that carries
# its own routes is the same gateway wherever it is pulled. PLAN-3314.01.

# PINNED (audit 2026-10-30): the version the bench was last built and route-tested
# on, by tag AND index digest, so a rebuild is the same Caddy. Bump: pull the new
# `caddy:2.x.y-alpine`, copy its RepoDigest here, run SRC/tests/run.sh.
FROM caddy:2.11.4-alpine@sha256:6aeddd44c3078b0f9a35206472a11420648a79c184603ef95957d0a20044cb2b

COPY SRC/Caddyfile /etc/caddy/Caddyfile

# Fail the BUILD on a Caddyfile that does not parse, not the first `up`. The
# placeholders are read at run time, so a missing variable is not an error here.
RUN caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile

EXPOSE 443
