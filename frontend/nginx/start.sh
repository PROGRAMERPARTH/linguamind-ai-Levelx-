#!/bin/sh
set -eu

if [ -z "${NGINX_RESOLVER:-}" ]; then
    NGINX_RESOLVER="$(awk '$1 == "nameserver" { print $2; exit }' /etc/resolv.conf)"
fi

if [ -z "$NGINX_RESOLVER" ]; then
    echo "No DNS resolver found in /etc/resolv.conf" >&2
    exit 1
fi

export NGINX_RESOLVER
exec /docker-entrypoint.sh "$@"
