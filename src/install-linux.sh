#!/bin/sh
set -eu

usage() {
    cat <<'EOF'
Usage: sudo sh install-linux.sh [--from-github] [--bind IPv4] [--port PORT] [--preset empty|example]

Use --from-github to install the current main branch of avkatyshev/MikroTikLab.
Defaults for a fresh installation: 127.0.0.1, 8088, empty.
An existing native installation keeps the saved state and any options you omit.
EOF
}

fail() { printf '%s\n' "$*" >&2; exit 1; }

bind=''
port=''
preset=''
from_github=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        -h|--help) usage; exit 0 ;;
        --from-github) from_github=1; shift ;;
        --bind|--port|--preset)
            if [ "$#" -lt 2 ] || [ -z "$2" ]; then fail "An argument is required for $1."; fi
            case "$1" in
                --bind) bind=$2 ;;
                --port) port=$2 ;;
                --preset) preset=$2 ;;
            esac
            shift 2 ;;
        *) fail "Unknown option: $1" ;;
    esac
done

[ "$(id -u)" -eq 0 ] || fail 'Run the installer with sudo.'
[ -r /etc/os-release ] || fail 'The installer requires Debian or Ubuntu.'
# shellcheck source=/etc/os-release
. /etc/os-release
case "$ID" in
    debian|ubuntu) ;;
    *) fail 'The installer requires Debian or Ubuntu.' ;;
esac
major=${VERSION_ID%%.*}
case "$major" in ''|*[!0-9]*) fail 'Cannot determine the distribution version.' ;; esac
if { [ "$ID" = debian ] && [ "$major" -lt 12 ]; } || { [ "$ID" = ubuntu ] && [ "$major" -lt 22 ]; }; then
    fail 'Use Debian 12 or later, or Ubuntu 22.04 or later.'
fi
[ "$(dpkg --print-architecture)" = amd64 ] || fail 'This installation uses x86-64 RouterOS CHR images. Use an amd64 system.'
[ "$(cat /proc/1/comm)" = systemd ] || fail 'The installer requires a Linux system booted with systemd.'
exec 9>/run/lock/mikrotik-lab-web.install
flock -n 9 || fail 'Another MikroTik Lab installation is in progress.'

source_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
app=/opt/mikrotik-lab-web
state=/var/lib/mikrotik-lab-web
service=mikrotik-lab-web.service
unit=/etc/systemd/system/$service
config=/etc/mikrotik-lab-web.conf
profile=/etc/apparmor.d/mikrotik-lab-web
modules=/etc/modules-load.d/mikrotik-lab-web.conf
account=mikrotik-lab-web
marker=.native-install
version=native-v1
existing=0
fragment=$(systemctl show "$service" -p FragmentPath --value)

if [ -e "$app" ] || [ -L "$app" ] || [ -e "$unit" ] || [ -L "$unit" ] || [ -n "$fragment" ]; then
    if [ -L "$app" ] || [ ! -f "$app/$marker" ] || [ "$(cat "$app/$marker")" != "$version" ] \
            || [ "$fragment" != "$unit" ] || [ ! -f "$config" ] || [ -L "$config" ]; then
        fail 'Another MikroTik Lab installation already uses this service or application directory.'
    fi
    existing=1
else
    for path in "$config" "$profile" "$modules"; do
        if [ -e "$path" ] || [ -L "$path" ]; then
            fail "This path already belongs to another installation: $path"
        fi
    done
fi

if entry=$(getent passwd "$account"); then
    if [ "$(printf '%s\n' "$entry" | cut -d: -f6-7)" != "$state:/usr/sbin/nologin" ] \
            || [ "$(id -u "$account")" -eq 0 ] || [ "$(id -gn "$account")" != "$account" ] \
            || [ "$(id -G "$account")" != "$(id -g "$account")" ]; then
        fail "An incompatible service account already exists: $account"
    fi
    if [ -e "$state" ] || [ -L "$state" ]; then
        if [ ! -d "$state" ] || [ -L "$state" ] || [ "$(stat -c %u "$state")" != "$(id -u "$account")" ]; then
            fail "This path already belongs to another installation: $state"
        fi
    fi
else
    if [ "$existing" -ne 0 ] || [ -e "$state" ] || [ -L "$state" ] || getent group "$account" >/dev/null; then
        fail "The account or state directory cannot be reused: $account"
    fi
fi

if [ "$existing" -eq 1 ]; then
    previous_bind=$(sed -n 's/^LAB_WEB_BIND=//p' "$config")
    previous_port=$(sed -n 's/^LAB_WEB_PORT=//p' "$config")
    bind=${bind:-$previous_bind}
    port=${port:-$previous_port}
    [ -n "$preset" ] || preset=$(sed -n 's/^LAB_WEB_PRESET=//p' "$config")
fi
bind=${bind:-127.0.0.1}
port=${port:-8088}
preset=${preset:-empty}
case "$preset" in empty|example) ;; *) fail 'Choose --preset empty or --preset example.' ;; esac
case "$bind" in ''|*[!0-9.]*) fail 'Choose an IPv4 address with --bind.' ;; esac
case "$port" in ''|*[!0-9]*) fail 'Choose a TCP port with --port.' ;; esac

set -- lab.py archive_store.py fabric.py routeros.py serial_console.py physical_monitor.py ui/index.html ui/app.js \
    mikrotik-lab-monitor.service mikrotik-lab-monitor-netns.service \
    ui/style.css ui/favicon.svg ui/vendor/xterm.js ui/vendor/xterm.css ui/vendor/xterm.LICENSE
case "$preset" in
    empty) topology=topology.json ;;
    example) topology=example-topology.json ;;
esac
check_source_files() {
    for asset in "$@"; do
        if [ ! -f "$source_dir/$asset" ] || [ -L "$source_dir/$asset" ]; then
            fail "Installation file is missing: $asset"
        fi
    done
}
if [ "$from_github" -eq 0 ]; then check_source_files "$@" "$topology"; fi

needs_profile=0
if [ -r /proc/sys/kernel/apparmor_restrict_unprivileged_userns ] \
        && [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns)" = 1 ]; then
    needs_profile=1
fi
dependencies='ca-certificates curl gzip iproute2 iputils-ping kmod mount openssh-client passwd passt python3 qemu-system-x86 qemu-utils tar traceroute util-linux'
if [ "$needs_profile" -eq 1 ]; then dependencies="$dependencies apparmor"; fi
apt-get update
# Word splitting is intentional for the fixed package list.
# shellcheck disable=SC2086
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends $dependencies

umask 077
work=$(mktemp -d /opt/.mikrotik-native.XXXXXXXX)
switching=0
committed=0
was_active=0
new_profile=0

wait_for_panel() {
    check_host=$1
    check_port=$2
    if [ "$check_host" = 0.0.0.0 ]; then check_host=127.0.0.1; fi
    attempt=0
    while [ "$attempt" -lt 25 ]; do
        if systemctl is-active --quiet "$service" \
            && { curl --noproxy '*' -fsS --max-time 2 "http://$check_host:$check_port/healthz" > "$work/status.json" 2>/dev/null \
                || curl --noproxy '*' -kfsS --max-time 2 "https://$check_host:$check_port/healthz" > "$work/status.json" 2>/dev/null; } \
            && python3 -I -c 'import json,sys; assert json.load(sys.stdin) == {"status":"ok"}' < "$work/status.json"; then
            return 0
        fi
        attempt=$((attempt + 1))
        sleep 1
    done
    return 1
}

finalize() {
    status=$?
    trap - EXIT INT TERM
    if [ "$status" -ne 0 ] && [ "$switching" -eq 1 ] && [ "$committed" -eq 0 ]; then
        set +e
        systemctl stop "$service"
        if [ "$existing" -eq 0 ]; then systemctl disable "$service" >/dev/null 2>&1; fi
        if [ ! -d "$work/app" ] && [ -d "$app" ]; then mv "$app" "$work/rejected-app"; fi
        if [ -d "$work/previous-app" ]; then mv "$work/previous-app" "$app"; fi
        for path in "$unit" "$config" "$profile" "$modules"; do
            old="$work/previous/$(basename "$path")"
            if [ -f "$old" ]; then
                cp -p "$old" "$path"
                if [ "$path" = "$profile" ] && [ "$new_profile" -eq 1 ]; then apparmor_parser -r "$profile"; fi
            elif [ "$path" != "$profile" ] || [ "$new_profile" -eq 1 ]; then
                if [ "$path" = "$profile" ]; then apparmor_parser -R "$profile" >/dev/null 2>&1; fi
                rm -f "$path"
            fi
        done
        systemctl daemon-reload
        printf '%s\n' 'Installation failed. Previous application files were restored where available.' >&2
        if [ "$was_active" -eq 1 ]; then
            if systemctl start "$service" && wait_for_panel "$previous_bind" "$previous_port"; then
                printf '%s\n' 'The previous panel is responding again.' >&2
            else
                printf '%s\n' 'The previous panel did not answer after rollback. Check the service journal.' >&2
            fi
        fi
    fi
    rm -rf -- "$work"
    exit "$status"
}
trap finalize EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [ "$from_github" -eq 1 ]; then
    printf '%s\n' 'Downloading MikroTik Lab from GitHub (main branch).'
    curl -q -fsSL --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 10 --max-time 120 \
        'https://codeload.github.com/avkatyshev/MikroTikLab/tar.gz/refs/heads/main' -o "$work/source.tar.gz"
    source_dir="$work/source"
    mkdir "$source_dir"
    printf 'MikroTikLab-main/src/%s\n' "$@" "$topology" > "$work/source-files"
    tar -xzf "$work/source.tar.gz" -C "$source_dir" --strip-components=2 \
        --no-same-owner --no-same-permissions --no-recursion -T "$work/source-files"
    check_source_files "$@" "$topology"
fi

cd "$source_dir"
python3 -I - "$bind" "$port" "$topology" "$@" <<'PY'
import ipaddress
import json
import sys
from pathlib import Path

bind, port, seed, *assets = sys.argv[1:]
try:
    ipaddress.IPv4Address(bind)
    number = int(port)
    router_ports = (18000, 18400, 18800, 19000, 19400, 19800, 20000, 20400, 20800, 21000, 21400, 21800)
    if not 1024 <= number <= 65535 or any(start < number <= start + 254 for start in router_ports):
        sys.exit('Choose a panel port between 1024 and 65535 outside the CHR management ports.')
    graph = json.loads(Path(seed).read_bytes())
    if not isinstance(graph, dict) or set(('nodes', 'links', 'next_id')) - graph.keys():
        sys.exit('Invalid seed topology.')
    for filename in assets:
        if filename.endswith('.py'):
            compile(Path(filename).read_bytes(), filename, 'exec')
except (SyntaxError, ValueError) as error:
    sys.exit(str(error))
PY

if [ -z "$entry" ]; then
    useradd --system --user-group --home-dir "$state" --no-create-home --shell /usr/sbin/nologin "$account"
fi

install -d -m 0755 "$work/app" "$work/app/ui" "$work/app/ui/vendor"
for asset in "$@"; do install -m 0644 "$asset" "$work/app/$asset"; done
install -m 0644 "$topology" "$work/app/topology.json"
printf '%s\n' "$version" > "$work/app/$marker"
printf 'LAB_WEB_BIND=%s\nLAB_WEB_PORT=%s\nLAB_WEB_PRESET=%s\n' "$bind" "$port" "$preset" > "$work/config"

after=network.target
wants=''
case "$bind" in
    0.0.0.0|127.*) ;;
    *) after=network-online.target; wants='Wants=network-online.target' ;;
esac
policy=''
if [ "$needs_profile" -eq 1 ]; then
    after="$after apparmor.service"
    policy="AppArmorProfile=$account"
    cat > "$work/profile" <<'EOF'
abi <abi/4.0>,

profile mikrotik-lab-web flags=(unconfined) {
    userns,
}
EOF
fi
groups=''
if getent group kvm >/dev/null; then groups='SupplementaryGroups=kvm'; fi
if [ ! -c /dev/net/tun ]; then
    printf 'tun\n' > "$work/modules"
    modprobe tun || :
fi

cat > "$work/unit" <<EOF
[Unit]
Description=MikroTik Lab Web
After=$after
$wants

[Service]
Type=simple
User=$account
Group=$account
$groups
$policy
WorkingDirectory=$app
Environment=HOME=$state
Environment=PYTHONDONTWRITEBYTECODE=1
EnvironmentFile=$config
ExecStart=/usr/bin/python3 -u $app/lab.py --bind \${LAB_WEB_BIND} --port \${LAB_WEB_PORT} --state $state
StateDirectory=$account
StateDirectoryMode=0700
UMask=0077
NoNewPrivileges=yes
ProtectHome=yes
ProtectSystem=strict
PrivateTmp=yes
Restart=on-failure
RestartSec=2
TimeoutStopSec=150

[Install]
WantedBy=multi-user.target
EOF

mkdir "$work/previous"
for path in "$unit" "$config" "$profile" "$modules"; do
    if [ -f "$path" ]; then cp -p "$path" "$work/previous/$(basename "$path")"; fi
done
if [ "$existing" -eq 1 ] && systemctl is-active --quiet "$service"; then was_active=1; fi
switching=1
if [ "$existing" -eq 1 ]; then
    systemctl stop "$service"
    mv "$app" "$work/previous-app"
fi
mv "$work/app" "$app"
install -m 0600 "$work/config" "$config"
install -m 0644 "$work/unit" "$unit"
if [ "$needs_profile" -eq 1 ]; then
    new_profile=1
    install -m 0644 "$work/profile" "$profile"
    apparmor_parser -r "$profile"
fi
if [ -f "$work/modules" ]; then install -m 0644 "$work/modules" "$modules"; fi
systemctl daemon-reload
systemctl start "$service"

if wait_for_panel "$bind" "$port"; then
    systemctl enable "$service"
    committed=1
    printf '\nMikroTik Lab: http://%s:%s/\nState: %s\n' "$check_host" "$port" "$state"
    if [ "$bind" = 0.0.0.0 ]; then printf '%s\n' 'The panel is listening on all IPv4 interfaces.'; fi
    exit 0
fi
journalctl -u "$service" -n 16 --no-pager >&2 || :
fail 'The panel did not answer after installation.'
