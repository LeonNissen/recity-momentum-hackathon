#!/bin/sh
# Container entry (#i174): the autocity API on 127.0.0.1:5274 inside the container and the twin on 0.0.0.0:5273,
# which proxies /api to it. If either process ends, the container stops and compose restarts it.
set -eu
cd /app
if [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then
  echo "CLAUDE_CODE_OAUTH_TOKEN is not set: agent runs will fail to sign in (docs/deploy.md)" >&2
fi
# The data folders are filled by deploy/ship.sh (or a checkout with the twin built); until then there is nothing to serve.
if [ ! -f twin/public/data/cities.json ] || [ ! -d data/calls ]; then
  echo "The data folders are empty: run deploy/ship.sh from a checkout with the twin built (docs/deploy.md)" >&2
  exit 1
fi
uv run python -m tools.autocity.server &
api=$!
(cd twin && exec npx vite --host 0.0.0.0) &
twin=$!
trap 'kill "$api" "$twin" 2>/dev/null' INT TERM
while kill -0 "$api" 2>/dev/null && kill -0 "$twin" 2>/dev/null; do sleep 5; done
kill "$api" "$twin" 2>/dev/null || true
exit 1
