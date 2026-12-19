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

if [ "${LAB_WEB_AUTO_TLS:-0}" = 1 ] && [ -z "${LAB_WEB_TLS_CERT:-}${LAB_WEB_TLS_KEY:-}" ]; then
    umask 077
    tls="$HOME/.local/share/mikrotik-lab-web/panel-tls"
    mkdir -p "$tls"
    pem="$tls/panel.pem"
    if [ ! -s "$pem" ] || ! openssl x509 -in "$pem" -noout -checkip "$bind" >/dev/null 2>&1 || \
        ! openssl x509 -in "$pem" -noout -checkend 604800 >/dev/null 2>&1; then
        work=$(mktemp -d "$tls/.build.XXXXXXXX")
        trap 'rm -f -- "$work/key" "$work/cert" "$work/pem"; rmdir -- "$work"' EXIT
        openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=MikroTik Lab' \
            -addext "subjectAltName=IP:$bind" -keyout "$work/key" -out "$work/cert" >/dev/null 2>&1
        cat "$work/cert" "$work/key" > "$work/pem"
        mv -f -- "$work/pem" "$pem"
        rm -f -- "$work/key" "$work/cert"
        rmdir -- "$work"
        trap - EXIT
    fi
    export LAB_WEB_TLS_CERT="$pem" LAB_WEB_TLS_KEY="$pem"
fi

exec python3 -u lab.py --bind "$bind" "$@"
