#!/bin/sh
# Fix ownership of the /data volume when started as root, then drop privileges.
set -e

if [ "$(id -u)" = "0" ]; then
    mkdir -p /data
    chown -R myddns:myddns /data || true
    exec setpriv --reuid=myddns --regid=myddns --init-groups "$@"
fi

exec "$@"
