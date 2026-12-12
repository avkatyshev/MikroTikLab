#!/bin/sh
set -eu

cd "$(dirname "$0")"
bind=${LAB_WEB_BIND:-}
if [ -z "$bind" ]; then
    bind=$(ip -4 route get 192.0.2.1 2>/dev/null | awk '{for (i=1; i<NF; i++) if ($i=="src") {print $(i+1); exit}}')
fi
if [ -z "$bind" ]; then
    echo "No IPv4 route. Enable the VMware NAT adapter or set LAB_WEB_BIND to a local IPv4 address." >&2
    exit 1
fi

exec python3 -u lab.py --bind "$bind" "$@"
