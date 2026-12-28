#!/usr/bin/python3 -I
"""Root-owned entry point for deploying the lab's unprivileged web service."""

import fcntl
import http.client
import json
import os
from pathlib import Path
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
import time


SOURCE = Path('/mnt/mikrotik-src')
APP = Path('/opt/mikrotik-lab-web')
SERVICE = 'mikrotik-lab-web.service'
MONITOR = 'mikrotik-lab-monitor.service'
MONITOR_NETNS = 'mikrotik-lab-monitor-netns.service'
FILES = (
    'lab.py', 'archive_store.py', 'fabric.py', 'routeros.py', 'serial_console.py', 'physical_monitor.py',
    'mikrotik-lab-monitor.service', 'mikrotik-lab-monitor-netns.service',
    'start-web.sh', 'topology.json', 'ui/index.html', 'ui/app.js', 'ui/style.css',
    'ui/favicon.svg', 'ui/vendor/xterm.js', 'ui/vendor/xterm.css', 'ui/vendor/xterm.LICENSE',
)
LOCAL_CONFIGS = (
    'configs/R1.rsc', 'configs/R2.rsc', 'configs/R3.rsc', 'configs/R4.rsc',
    'configs/R5.rsc', 'configs/R6.rsc', 'configs/CE1.rsc', 'configs/CE2.rsc', 'configs/CE3.rsc',
)
MAX_ASSET = 8 * 1024**2


def systemctl(*arguments, **kwargs):
    return subprocess.run(('/usr/bin/systemctl', *arguments), check=True, timeout=165, **kwargs)


def read_asset(name):
    # Resolve each path component under the fixed read-only share, without following links.
    directory = os.open(SOURCE, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        parts = Path(name).parts
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(fd, 'rb') as current:
            if not stat.S_ISREG(os.fstat(current.fileno()).st_mode):
                raise ValueError(f'Source asset is not a regular file: {name}')
            contents = current.read(MAX_ASSET + 1)
            if len(contents) > MAX_ASSET:
                raise ValueError(f'Source asset is too large: {name}')
            return contents
    finally:
        os.close(directory)


def check_destination(path, directory=False):
    info = path.lstat()
    correct_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if not correct_type or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError(f'Destination is not controlled by root: {path}')


def preflight():
    mount = subprocess.check_output(
        ('/usr/bin/findmnt', '-rn', '-o', 'FSTYPE,OPTIONS', '--mountpoint', str(SOURCE)),
        text=True, timeout=5,
    ).strip().split()
    if len(mount) != 2 or mount[0] != 'fuse.vmhgfs-fuse' or 'ro' not in mount[1].split(','):
        raise ValueError('MikroTikSrc must be mounted read-only.')
    identity = systemctl('show', SERVICE, '-p', 'User', '-p', 'Group', capture_output=True, text=True)
    if set(identity.stdout.splitlines()) != {'User=lab', 'Group=lab'}:
        raise ValueError('The deployment service must run as lab:lab.')
    for path in (APP, APP / 'ui', APP / 'ui/vendor'):
        check_destination(path, directory=True)
    check_destination(APP / 'chr-7.25.2.img')
    route = subprocess.check_output(('/usr/sbin/ip', '-j', '-4', 'route', 'get', '192.0.2.1'), timeout=5)
    return json.loads(route)[0]['prefsrc']


def validate_assets(assets):
    for name, contents in assets.items():
        if name.endswith('.py'):
            subprocess.run(
                ('/usr/bin/python3', '-I', '-c', 'import sys; compile(sys.stdin.buffer.read(), sys.argv[1], "exec")', name),
                input=contents, user='lab', group='lab', extra_groups=(), check=True, timeout=10,
            )
    graph = json.loads(assets['topology.json'])
    if not isinstance(graph, dict) or not {'nodes', 'links', 'next_id'} <= graph.keys():
        raise ValueError('Invalid seed topology.')
    subprocess.run(('/usr/bin/sh', '-n'), input=assets['start-web.sh'], user='lab', group='lab',
                   extra_groups=(), check=True, timeout=5)


def wait_for_panel(address):
    deadline = time.monotonic() + 20
    # This readiness request contains no credentials and targets the local service, including self-issued TLS.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    while time.monotonic() < deadline:
        for connection in (http.client.HTTPConnection(address, 8088, timeout=2),
                           http.client.HTTPSConnection(address, 8088, timeout=2, context=context)):
            try:
                connection.request('GET', '/healthz')
                response = connection.getresponse()
                if response.status == 200 and json.loads(response.read(4096)) == {'status': 'ok'}:
                    return
            except (OSError, ValueError, http.client.HTTPException):
                pass
            finally:
                connection.close()
        time.sleep(0.5)
    raise RuntimeError('The panel did not become ready.')


def deploy():
    address = preflight()
    assets = {name: read_asset(name) for name in FILES}
    configs = {}
    for name in LOCAL_CONFIGS:
        try:
            configs[name] = read_asset(name)
        except FileNotFoundError:
            continue
    if configs:
        check_destination(APP / 'configs', directory=True)
        assets.update(configs)
    validate_assets(assets)
    changed = {}
    for name, contents in assets.items():
        destination = APP / name
        if destination.exists() or destination.is_symlink():
            check_destination(destination)
            if destination.read_bytes() == contents:
                continue
        changed[name] = contents
    if not changed:
        wait_for_panel(address)
        print('Panel files already match. No restart needed.')
        return

    restart_monitor = ('physical_monitor.py' in changed and
                       subprocess.run(('/usr/bin/systemctl', 'is-active', '--quiet', MONITOR),
                                      timeout=5).returncode == 0)
    backup = Path(tempfile.mkdtemp(prefix='.local-backup.', dir=APP))
    originals = set()
    with tempfile.TemporaryDirectory(prefix='.deploy-stage.', dir=APP) as directory:
        staged = Path(directory)
        for name, contents in changed.items():
            target = APP / name
            prepared = staged / name
            prepared.parent.mkdir(parents=True, exist_ok=True)
            prepared.write_bytes(contents)
            prepared.chmod(0o644)
            if target.is_file():
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, saved)
                originals.add(name)
        systemctl('stop', SERVICE)
        installed = []
        try:
            for name in changed:
                (staged / name).replace(APP / name)
                installed.append(name)
            if restart_monitor:
                systemctl('stop', MONITOR, MONITOR_NETNS)
                systemctl('start', MONITOR)
            systemctl('start', SERVICE)
            wait_for_panel(address)
        except Exception:
            systemctl('stop', SERVICE)
            for name in installed:
                if name in originals:
                    saved = staged / name
                    shutil.copy2(backup / name, saved)
                    saved.replace(APP / name)
                else:
                    (APP / name).unlink()
            if restart_monitor:
                systemctl('stop', MONITOR, MONITOR_NETNS)
                systemctl('start', MONITOR)
            systemctl('start', SERVICE)
            raise
    print(f'Panel deployed. Backup: {backup}')


if __name__ == '__main__':
    if len(sys.argv) != 1 or os.geteuid() != 0:
        sys.exit('Run the installed command through sudo without arguments.')
    try:
        lock = os.open('/run/mikrotik-lab-deploy.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(lock, 'wb') as guard:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            deploy()
    except (OSError, RuntimeError, ValueError, SyntaxError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f'Deployment failed: {error}')
