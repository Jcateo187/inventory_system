#!/usr/bin/env sh
set -eu

export PORT="${PORT:-10000}"
export GRANIAN_WORKERS="${GRANIAN_WORKERS:-1}"
export REFLEX_ENV="${REFLEX_ENV:-prod}"

# Render Nginx reverse proxy config bound to Render's injected $PORT
envsubst '${PORT}' < /etc/nginx/templates/default.conf.template > /etc/nginx/conf.d/default.conf

# Start Reflex production backend on internal loopback 127.0.0.1:8000
reflex run --env prod --backend-only --backend-host 127.0.0.1 --backend-port 8000 &
BACKEND_PID=$!

# Start Nginx foreground server exposing SPA + WebSocket/API reverse proxy on $PORT
nginx -g 'daemon off;' &
NGINX_PID=$!

cleanup() {
    kill -TERM "$NGINX_PID" "$BACKEND_PID" 2>/dev/null || true
    wait "$NGINX_PID" "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup INT TERM

# Wait until backend is listening, then keep container alive while both processes run
while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$NGINX_PID" 2>/dev/null; do
    sleep 2
done

cleanup
exit 1
