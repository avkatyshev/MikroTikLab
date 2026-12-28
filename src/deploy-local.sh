#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo 'Run this script with sudo inside the Debian appliance.' >&2
    exit 1
fi

source_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
app_dir=/opt/mikrotik-lab-web
service=mikrotik-lab-web.service
monitor=mikrotik-lab-monitor.service
monitor_netns=mikrotik-lab-monitor-netns.service
test -f "$app_dir/chr-7.25.2.img"
systemctl cat "$service" >/dev/null

set -- lab.py archive_store.py fabric.py routeros.py serial_console.py physical_monitor.py start-web.sh topology.json \
    mikrotik-lab-monitor.service mikrotik-lab-monitor-netns.service \
    ui/index.html ui/app.js ui/style.css ui/favicon.svg \
    ui/vendor/xterm.js ui/vendor/xterm.css ui/vendor/xterm.LICENSE
for config in "$source_dir"/configs/*.rsc; do
    if [ -f "$config" ]; then
        set -- "$@" "configs/${config##*/}"
    fi
done
for file in "$@"; do
    if [ ! -f "$source_dir/$file" ]; then
        printf 'Missing source file: %s\n' "$file" >&2
        exit 1
    fi
done
python3 - "$source_dir" <<'PY'
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
for path in source.glob("*.py"):
    compile(path.read_bytes(), str(path), "exec")
with (source / "topology.json").open(encoding="utf-8") as file:
    topology = json.load(file)
if not isinstance(topology, dict) or not {"nodes", "links", "next_id"} <= topology.keys():
    sys.exit("Invalid seed topology")
PY
sh -n "$source_dir/start-web.sh"

backup=$(mktemp -d "$app_dir/.local-backup.XXXXXXXX")
for file in "$@"; do
    if [ -f "$app_dir/$file" ]; then
        mkdir -p "$backup/$(dirname -- "$file")"
        cp -p "$app_dir/$file" "$backup/$file"
    fi
done

printf '%s\n' 'Restarting the panel. Running routers will be stopped.'
restart_monitor=no
if ! cmp -s "$source_dir/physical_monitor.py" "$app_dir/physical_monitor.py" && systemctl is-active --quiet "$monitor"; then
    restart_monitor=yes
fi
systemctl stop "$service"

deploy() {
    for file in "$@"; do
        install -D -m 0644 "$source_dir/$file" "$app_dir/$file" || return 1
    done
    if [ "$restart_monitor" = yes ]; then
        systemctl stop "$monitor" "$monitor_netns" || return 1
        systemctl start "$monitor" || return 1
    fi
    systemctl start "$service"
}

if ! deploy "$@"; then
    printf '%s\n' 'The update failed. Restoring the previous application.' >&2
    systemctl stop "$service" || :
    for file in "$@"; do
        if [ -f "$backup/$file" ]; then
            cp -p "$backup/$file" "$app_dir/$file"
        else
            rm -f "$app_dir/$file"
        fi
    done
    if [ "$restart_monitor" = yes ]; then
        systemctl stop "$monitor" "$monitor_netns" || :
        systemctl start "$monitor" || :
    fi
    systemctl start "$service"
    exit 1
fi

printf 'Panel updated. Previous application files: %s\n' "$backup"
