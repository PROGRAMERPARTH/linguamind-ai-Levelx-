#!/bin/sh
set -eu

if [ -z "${NGINX_RESOLVER:-}" ]; then
    NGINX_RESOLVER="$(awk '$1 == "nameserver" { print $2; exit }' /etc/resolv.conf)"
fi

if [ -z "$NGINX_RESOLVER" ]; then
    echo "No DNS resolver found in /etc/resolv.conf" >&2
    exit 1
fi

if [ -z "${BACKEND_ORIGIN:-}" ]; then
    BACKEND_ORIGIN="http://${BACKEND_HOST:-backend:8000}"
fi
BACKEND_ORIGIN="${BACKEND_ORIGIN%/}"
BACKEND_PROXY_HOST="$(printf '%s' "$BACKEND_ORIGIN" | sed -E 's|^https?://([^/]+).*|\1|')"

export NGINX_RESOLVER BACKEND_ORIGIN BACKEND_PROXY_HOST
exec /docker-entrypoint.sh "$@"
