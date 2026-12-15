#!/usr/bin/env python3
"""Local web editor and QEMU runner for the MikroTik CHR lab."""

import argparse
import errno
import base64
import binascii
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import hmac
from http.client import HTTPConnection, HTTPException
import ipaddress
import json
import mimetypes
import os
from pathlib import Path
from queue import Empty, Full, Queue
import re
import secrets
import shutil
import signal
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from archive_store import (LINUX_DISK_CAPACITY, MAX_ARCHIVE, MAX_GRAPH, RESTORE, ArchiveError, configuration_name, create_archive, describe,
                           read_json as archive_json, recover_restore, stage_archive, sync_directory)
from fabric import PC_NETWORK, Fabric, TestPc
from serial_console import SerialSession
from routeros import (DEFAULT_VERSION, DIAGNOSTIC_COMMANDS, IMAGE_FILE, IMAGE_RAW_HASH, MAX_CHR_PORTS, MAX_IMAGE, MAX_RSC, MAX_ZIP, CatalogError,
                      ChrCatalog, RouterConsole, RscError, adapt_rsc, ensure_image, normalize_rsc, qmp, script_parts, sha256,
                      MANAGEMENT_SUBNET, ROUTER_CONFIG_VIEWS, ROUTER_RECORDS, ROUTER_RECREATE_FIELDS,
                      ROUTER_UPDATE_RECORDS, ROUTER_VIEWS, RouterRest,
                      ssh_diagnostic, valid_version)


ASSET = Path(__file__).resolve().parent
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,20}')
MAX_DEVICES = 64
MAX_SLOTS = 254
MAX_COORD = 16384
MAX_PORTS = MAX_CHR_PORTS
IMAGE_CHANGE = '.chr-image-change'
IMAGE_RUNTIME_FILES = ('qcow2', 'ready', 'ready.tmp', 'hardware.json', 'pending.qcow2', 'ssh-known-hosts')
CHR_ROOT_PORTS = 8
CHR_PORTS_PER_BRIDGE = 23
MAX_COMMENT = 500
CHR_MEMORY_MIB = (256, 512, 1024, 2048, 4096)
CHR_VCPUS = (1, 2, 4)
DEFAULT_TOPOLOGY_TITLE = 'Лабораторный стенд RouterOS'
MAX_TOPOLOGY_TITLE = 80
MAX_ROLE_NAME = 48
ROLE_ID = re.compile(r'[a-z][a-z0-9-]{0,31}')
ROLE_COLOR = re.compile(r'#[0-9a-fA-F]{6}')
DEFAULT_ROLES = (
    {'id': 'pe', 'name': 'PE · граница сети', 'color': '#087b6d'},
    {'id': 'core', 'name': 'Ядро', 'color': '#345d9b'},
    {'id': 'ce', 'name': 'CE · клиент', 'color': '#6b4795'},
)
PORT_LIMITS = {'router': MAX_PORTS, 'switch': 8, 'nat': 1, 'pc': 1, 'linux': 1}
KINDS = tuple(PORT_LIMITS)
SINGLE_PORT = tuple(kind for kind, limit in PORT_LIMITS.items() if limit == 1)
QEMU_CONSOLE = ('router', 'linux')
STARTABLE = (*QEMU_CONSOLE, 'pc')
LINUX_IMAGE = 'debian-13-genericcloud-amd64.qcow2'
LINUX_IMAGE_SOURCE = 'https://cloud.debian.org/images/cloud/trixie/latest'
MAX_LINUX_IMAGE = 768 * 1024**2
FOLDER_NAME = re.compile(r'[\w][\w .-]{0,59}')
WEB_PORTS = {'http': (18000, 19000, 80), 'https': (18400, 19400, 443), 'winbox': (18800, 19800, 8291)}
REMOTE_PORTS = {'ssh': (20000, 21000, 22), 'api': (20400, 21400, 8728), 'apiSsl': (20800, 21800, 8729)}
MAX_FOLDER_DEPTH = 8
RUNTIME_ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError)


class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@dataclass
class RouterRun:
    kind: str = 'router'
    status: str = 'queued'
    phase: str = ''
    process: subprocess.Popen | None = None
    cancelled: threading.Event = field(default_factory=threading.Event)
    error: str = ''
    management_error: str = ''
    script_error: str = ''
    ports_ready: set = field(default_factory=set)
    webfig_disabled: bool = False
    remote_management: bool = False
    remote_error: str = ''
    diagnostic_lock: threading.Lock = field(default_factory=threading.Lock)
    instance_id: str = field(default_factory=lambda: secrets.token_hex(16))
    configuration_busy: bool = False
    acceleration: str = ''
    console: SerialSession | None = None
    pc: TestPc | None = None
    last_probe: float = 0.0


def write_json(path, data):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
        try:
            json.dump(data, out, ensure_ascii=False, indent=2)
            out.write('\n')
            out.flush()
            os.fsync(out.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def normalize_ports(node):
    if type(node.get('ports')) is int:
        count = node['ports']
        node['ports'] = list(range(1, count + 1))
        node['management'] = count + 1


def valid_ports(ports, limit):
    return (isinstance(ports, list) and 1 <= len(ports) <= limit
            and all(type(port) is int and 1 <= port <= limit for port in ports)
            and len(set(ports)) == len(ports))


def validate_script(script):
    try:
        script = normalize_rsc(script)
        if script.strip():
            script_parts(script)
    except RscError as exc:
        raise RequestError(str(exc)) from exc
    return script


def validate_comment(comment):
    if not isinstance(comment, str):
        raise RequestError('Комментарий должен быть текстом')
    comment = comment.replace('\r\n', '\n').replace('\r', '\n').strip()
    if len(comment) > MAX_COMMENT or any(
        char not in '\n\t' and unicodedata.category(char) in ('Cc', 'Cs') for char in comment
    ):
        raise RequestError(f'Введите комментарий длиной до {MAX_COMMENT} символов')
    return comment


def topology_title(value):
    title = value.strip() if isinstance(value, str) else ''
    if not title or len(title) > MAX_TOPOLOGY_TITLE or not title.isprintable():
        raise ValueError(f'Введите название топологии длиной от 1 до {MAX_TOPOLOGY_TITLE} символов в одну строку')
    return title


def validate_topology_roles(values):
    if not isinstance(values, list):
        raise RequestError('Некорректная роль топологии')
    roles, ids, names = [], set(), set()
    for value in values:
        if not isinstance(value, dict):
            raise RequestError('Некорректная роль топологии')
        identifier, name, color = (value.get(key) for key in ('id', 'name', 'color'))
        if not isinstance(identifier, str) or not ROLE_ID.fullmatch(identifier) or identifier in ids:
            raise RequestError('Некорректная роль топологии')
        name = name.strip() if isinstance(name, str) else ''
        if not name or len(name) > MAX_ROLE_NAME or not name.isprintable():
            raise RequestError('Введите название роли длиной от 1 до 48 символов в одну строку')
        if name.casefold() in names:
            raise RequestError('Роль с таким названием уже есть', 409)
        if not isinstance(color, str) or not ROLE_COLOR.fullmatch(color):
            raise RequestError('Введите цвет роли в формате #RRGGBB')
        roles.append({'id': identifier, 'name': name, 'color': color.lower()})
        ids.add(identifier)
        names.add(name.casefold())
    return roles


def chr_resources(source):
    resources = {}
    for key, choices, error in (
        ('memory_mib', CHR_MEMORY_MIB, 'Выберите 256, 512, 1024, 2048 или 4096 МиБ RAM'),
        ('vcpus', CHR_VCPUS, 'Выберите 1, 2 или 4 vCPU'),
    ):
        if key in source:
            value = source[key]
            if type(value) is not int or value not in choices:
                raise RequestError(error)
            resources[key] = value
    return resources


def pc_network(data):
    if not isinstance(data, dict) or data.get('mode') not in ('dhcp', 'static'):
        raise RequestError('Выберите DHCP или статический IPv4.')
    if data['mode'] == 'dhcp':
        return PC_NETWORK.copy()
    try:
        address = data.get('address')
        if not isinstance(address, str) or not re.fullmatch(r'[0-9.]+/[0-9]{1,2}', address):
            raise ValueError()
        interface = ipaddress.IPv4Interface(address)
        settings = {'mode': 'static', 'address': str(interface)}
        if interface.ip.is_unspecified or interface.ip.is_multicast or interface.ip.is_loopback:
            raise ValueError()
        for key in ('gateway', 'dns'):
            value = data.get(key, '')
            if not isinstance(value, str):
                raise ValueError()
            if value:
                ip = ipaddress.IPv4Address(value)
                if (ip.is_unspecified or ip.is_multicast or ip.is_loopback or
                        key == 'gateway' and (ip not in interface.network or ip == interface.ip)):
                    raise ValueError()
                settings[key] = str(ip)
    except ValueError as exc:
        raise RequestError('Укажите IPv4 в формате адрес/префикс, шлюз из этой подсети и IPv4 DNS.') from exc
    return settings


def archive_graph(data):
    if not isinstance(data, dict):
        raise ArchiveError('В архиве отсутствует схема')
    source_nodes, source_links, next_id = (data.get(key) for key in ('nodes', 'links', 'next_id'))
    if (not isinstance(source_nodes, list) or len(source_nodes) > MAX_DEVICES
            or not isinstance(source_links, list) or len(source_links) > MAX_DEVICES * MAX_PORTS // 2
            or type(next_id) is not int or not 1 <= next_id <= MAX_SLOTS + 1):
        raise ArchiveError('Некорректная схема стенда')
    nodes, names = {}, set()
    for source in source_nodes:
        if not isinstance(source, dict):
            raise ArchiveError('Некорректное устройство в архиве')
        slot, name, kind = source.get('id'), source.get('name'), source.get('kind', 'router')
        if (type(slot) is not int or not 1 <= slot < next_id or slot in nodes or kind not in KINDS
                or not isinstance(name, str) or not NAME.fullmatch(name) or name.lower() in names):
            raise ArchiveError('Некорректный тип, имя или номер устройства в архиве')
        raw_ports = source.get('ports')
        if type(raw_ports) is int and (kind != 'router' or not 1 <= raw_ports <= MAX_PORTS):
            raise ArchiveError('Некорректные порты в архиве')
        normalize_ports(source)
        ports, x, y = source.get('ports'), source.get('x'), source.get('y')
        if (not valid_ports(ports, PORT_LIMITS[kind])
                or any(type(value) is not int or not 0 <= value <= MAX_COORD for value in (x, y))):
            raise ArchiveError('Некорректные порты или координаты устройства в архиве')
        node = {'id': slot, 'name': name, 'kind': kind, 'ports': sorted(ports), 'x': x, 'y': y}
        if 'comment' in source:
            node['comment'] = validate_comment(source['comment'])
        if kind == 'router':
            management = source.get('management')
            if type(management) is not int or not 2 <= management <= MAX_PORTS + 1:
                raise ArchiveError('В архиве отсутствует порт управления CHR')
            node['management'] = management
            try:
                node.update(chr_resources(source))
            except RequestError as exc:
                raise ArchiveError(str(exc)) from exc
            if 'routeros_version' in source:
                version = source['routeros_version']
                if not valid_version(version):
                    raise ArchiveError('В архиве указана некорректная версия RouterOS CHR')
                node['routeros_version'] = version
            if 'script' in source:
                node['script'] = validate_script(source['script'])
            if 'config' in source:
                config = source['config']
                if (not isinstance(config, str) or not re.fullmatch(r'[A-Za-z0-9_-]+\.rsc', config)
                        or not (ASSET / 'configs' / config).is_file()):
                    raise ArchiveError('Архив ссылается на отсутствующий шаблон RouterOS')
                node['config'] = config
            if 'role' in source:
                role = source['role']
                if not isinstance(role, str) or not re.fullmatch(r'[\w .-]{0,40}', role):
                    raise ArchiveError('Некорректная роль CHR в архиве')
                node['role'] = role
        if kind == 'pc':
            node['network'] = pc_network(source.get('network', PC_NETWORK))
        nodes[slot] = node
        names.add(name.lower())
    links, identifiers, occupied = [], set(), set()
    for link in source_links:
        if not isinstance(link, dict):
            raise ArchiveError('Некорректный кабель в архиве')
        identifier, first, second = (link.get(key) for key in ('id', 'a', 'b'))
        if (not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9-]{1,48}', identifier)
                or identifier in identifiers):
            raise ArchiveError('Некорректный номер кабеля в архиве')
        for endpoint in (first, second):
            if not isinstance(endpoint, list) or len(endpoint) != 2 or any(type(item) is not int for item in endpoint):
                raise ArchiveError('В архиве указан некорректный конец кабеля')
            slot, port = endpoint
            if slot not in nodes or port not in nodes[slot]['ports'] or tuple(endpoint) in occupied:
                raise ArchiveError('В архиве кабель занимает несуществующий или занятый порт')
            occupied.add(tuple(endpoint))
        if first[0] == second[0]:
            raise ArchiveError('В архиве кабель соединяет порты одного устройства')
        enabled = link.get('enabled', True)
        if type(enabled) is not bool:
            raise ArchiveError('Некорректное состояние кабеля в архиве')
        identifiers.add(identifier)
        cable = {'id': identifier, 'a': first, 'b': second}
        if not enabled:
            cable['enabled'] = False
        links.append(cable)
    graph = {'nodes': list(nodes.values()), 'links': links, 'next_id': next_id}
    if 'title' in data:
        try:
            graph['title'] = topology_title(data['title'])
        except ValueError as exc:
            raise ArchiveError(str(exc)) from exc
    if 'roles' in data:
        try:
            graph['roles'] = validate_topology_roles(data['roles'])
        except RequestError as exc:
            raise ArchiveError(str(exc)) from exc
    return graph


class Lab:
    def __init__(self, state, bind, image):
        self.state = state
        self.bind = bind
        self.requested_image = image
        self.image = None
        self.legacy_image = Path.home() / '.local/share/mikrotik-lab' / IMAGE_FILE
        self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.graph_path = state / 'topology.json'
        self.runtime = state / 'run'
        if len(os.fsencode(self.runtime / '254.serial')) > 107 or ',' in str(state):
            raise RuntimeError('Choose a shorter --state path without commas')
        self.instance = (state / 'lock').open('w')
        try:
            fcntl.flock(self.instance, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('This lab state is already open by another server') from exc

        recover_restore(state)
        self.runtime.mkdir(mode=0o700, exist_ok=True)
        self.catalog = state / 'configurations'
        self.catalog.mkdir(mode=0o700, exist_ok=True)
        self.catalog_names = self.catalog / '.names.json'
        self.catalog_lock = threading.Lock()
        self.lock = threading.RLock()
        self.image_lock = threading.Lock()
        self.linux_image_lock = threading.Lock()
        self.diagnostic_key_lock = threading.Lock()
        self.diagnostic_key = state / 'diagnostic-ssh'
        self.diagnostic_slots = threading.BoundedSemaphore(4)
        self.chr = ChrCatalog(self.state, (self.legacy_image, self.state / IMAGE_FILE, *([image] if image else [])))
        self.package_installs = {}
        self.package_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='chr-install')
        self.runs = {}
        self.children = set()
        self.carriers = {}
        if self.graph_path.exists():
            self.graph = json.loads(self.graph_path.read_text())
        else:
            self.graph = json.loads((ASSET / 'topology.json').read_text())
            write_json(self.graph_path, self.graph)
        for node in self.graph['nodes']:
            normalize_ports(node)
        self.stop_orphans()
        self.recover_image_change()
        self.fabric = Fabric()
        self.patch_fabric()
        self.work = ThreadPoolExecutor(max_workers=4)
        self.wake_carrier = threading.Event()
        self.closing = threading.Event()
        self.mcp = McpService(self)
        self.carrier = threading.Thread(target=self.refresh_carriers, daemon=True)
        self.carrier.start()
        self.probes = ThreadPoolExecutor(max_workers=8)
        self.monitor = threading.Thread(target=self.monitor_management, daemon=True)
        self.monitor.start()

    def stop_orphans(self):
        for path in self.runtime.glob('*.qmp'):
            try:
                # A surviving emulator can reconnect to neither the new fabric nor its old listeners.
                qmp(path, 'quit')
            except RUNTIME_ERRORS:
                pass

    def patch_fabric(self, retain_captures=False):
        switches = {node['id'] for node in self.graph['nodes'] if node.get('kind') == 'switch'}
        clouds = {node['id']: self.path(node['id'], 'qmp') for node in self.graph['nodes'] if node.get('kind') == 'nat'}
        self.fabric.call(self.fabric.patch(self.graph['links'], switches, clouds, retain_captures))

    def refresh_carriers(self):
        while not self.closing.is_set():
            self.wake_carrier.wait(timeout=1)
            self.wake_carrier.clear()
            with self.lock:
                for slot, run in self.runs.items():
                    if run.status == 'running' and run.process.poll() is not None:
                        run.status = 'stopping'
                        if run.kind == 'linux' and run.process.returncode == 0:
                            run.cancelled.set()
                        else:
                            run.error = 'Процесс устройства завершился. Проверьте журнал в run/.'
                        threading.Thread(target=self.finish, args=(slot, run), daemon=True).start()
                slots = {
                    slot for slot, run in self.runs.items()
                    if run.process and run.process.poll() is None and not run.cancelled.is_set()
                }
                nat = self.fabric.call(self.fabric.nat_status())
                attached = slots | {node['id'] for node in self.graph['nodes'] if node.get('kind') == 'switch'}
                attached.update(slot for slot, status in nat.items() if status == 'running')
                wired = {
                    tuple(endpoint) for link in self.graph['links']
                    if link.get('enabled', True) and link['a'][0] in attached and link['b'][0] in attached
                    for endpoint in (link['a'], link['b'])
                }
                desired = {
                    (node['id'], port): (node['id'], port) in wired
                    for node in self.graph['nodes'] if node['id'] in slots and node.get('kind', 'router') in QEMU_CONSOLE
                    for port in node['ports']
                }
                for endpoint in self.carriers.keys() - desired.keys():
                    del self.carriers[endpoint]
                changes = [(endpoint, up, self.runs[endpoint[0]]) for endpoint, up in desired.items()
                           if self.carriers.get(endpoint) != up]

            for (slot, port), up, run in changes:
                if self.closing.is_set():
                    return
                try:
                    qmp(self.path(slot, 'qmp'), 'set_link', {'name': f'nic{port}', 'up': up})
                except RUNTIME_ERRORS:
                    continue
                with self.lock:
                    if self.runs.get(slot) is run and not run.cancelled.is_set():
                        self.carriers[(slot, port)] = up

    def path(self, slot, kind):
        return self.runtime / f'{slot}.{kind}'

    def commit(self, graph):
        if len(json.dumps(graph, ensure_ascii=False).encode('utf-8')) > MAX_GRAPH:
            raise RequestError('Скрипты и топология вместе превышают лимит архива стенда', 413)
        write_json(self.graph_path, graph)
        self.graph = graph

    def rename_topology(self, value):
        try:
            title = topology_title(value)
        except ValueError as exc:
            raise RequestError(str(exc)) from exc
        with self.lock:
            if title != self.graph.get('title', DEFAULT_TOPOLOGY_TITLE):
                self.commit({**self.graph, 'title': title})

    def save_role(self, identifier, data):
        with self.lock:
            roles = list(self.graph.get('roles', DEFAULT_ROLES))
            if identifier is None:
                roles.append({'id': 'role-' + secrets.token_hex(6), 'name': data.get('name'), 'color': data.get('color')})
            else:
                for index, role in enumerate(roles):
                    if role['id'] == identifier:
                        roles[index] = {'id': identifier, 'name': data.get('name'), 'color': data.get('color')}
                        break
                else:
                    raise RequestError('Роль не найдена', 404)
            self.commit({**self.graph, 'roles': validate_topology_roles(roles)})

    def role_assignment(self, value):
        if value == '' or any(role['id'] == value for role in self.graph.get('roles', DEFAULT_ROLES)):
            return value
        raise RequestError('Роль не найдена', 404)

    def assign_role(self, slots, value):
        with self.lock:
            selected = self.lookup_selection(slots)
            if any(node.get('kind', 'router') != 'router' for node in selected):
                raise RequestError('Назначение роли доступно только для CHR')
            role = self.role_assignment(value)
            targets = {node['id'] for node in selected}
            nodes = [{**node, 'role': role} if node['id'] in targets else node for node in self.graph['nodes']]
            self.commit({**self.graph, 'nodes': nodes})

    def lookup(self, slot):
        if type(slot) is int:
            for node in self.graph['nodes']:
                if node['id'] == slot:
                    return node
        raise RequestError('Устройство не найдено', 404)

    def lookup_selection(self, slots):
        if (not isinstance(slots, list) or not 1 <= len(slots) <= MAX_DEVICES
                or any(type(slot) is not int for slot in slots)):
            raise RequestError('Укажите выделенные устройства')
        return [self.lookup(slot) for slot in dict.fromkeys(slots)]

    def require_stopped(self):
        if (self.children or any(run.status not in ('stopped', 'error') for run in self.runs.values())
                or any(self.package_busy(slot) for slot in self.package_installs)):
            raise RequestError('Остановите все CHR и ПК перед сохранением или загрузкой стенда', 409)

    def archive(self, destination, name):
        with self.lock:
            self.require_stopped()
            return create_archive(destination, self.graph, self.runtime, name)

    def chr_backup_root(self, slot):
        node = self.lookup(slot)
        if node.get('kind', 'router') != 'router':
            raise RequestError('Операция доступна только для CHR', 404)
        return node, self.state / 'chr-backups' / str(slot)

    def list_chr_backups(self, slot):
        with self.lock:
            _, root = self.chr_backup_root(slot)
            items = []
            for path in root.glob('*.zip'):
                if not re.fullmatch(r'[0-9a-f]{24}', path.stem) or path.is_symlink():
                    continue
                try:
                    with ZipFile(path) as archive:
                        info = describe(archive)
                    items.append({'backup': path.stem, 'name': info['name'], 'created': info['created'],
                                  'bytes': path.stat().st_size})
                except (OSError, BadZipFile, KeyError, ValueError):
                    items.append({'backup': path.stem, 'damaged': True})
            return {'id': slot, 'backups': sorted(items, key=lambda item: item.get('created', ''), reverse=True)}

    def chr_backup(self, slot, action, *, name=None, backup=None, confirmed=False):
        with self.lock:
            node, root = self.chr_backup_root(slot)
            run = self.runs.get(slot)
            if (self.status(slot) not in ('stopped', 'error') or self.package_busy(slot)
                    or run and run.process and run.process.poll() is None):
                raise RequestError('Остановите CHR перед сохранением или восстановлением диска', 409)
            disk, ready, hardware = (self.path(slot, kind) for kind in ('qcow2', 'ready', 'hardware.json'))
            if not disk.is_file() or not ready.is_file():
                raise RequestError('Сначала подготовьте диск CHR', 409)
            if action == 'save':
                root.mkdir(parents=True, mode=0o700, exist_ok=True)
                root.parent.chmod(0o700)
                identifier = secrets.token_hex(12)
                graph = {'title': self.graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'next_id': slot + 1, 'nodes': [node], 'links': [],
                         'roles': self.graph.get('roles', [])}
                with tempfile.TemporaryDirectory(dir=root, prefix='.staged-') as scratch:
                    staged = Path(scratch) / 'disk.zip'
                    details = create_archive(staged, graph, self.runtime, name)
                    with staged.open('rb') as current:
                        os.fsync(current.fileno())
                    staged.replace(root / f'{identifier}.zip')
                    sync_directory(root)
                return {'id': slot, 'backup': identifier, **details}
            if confirmed is not True or not isinstance(backup, str) or not re.fullmatch(r'[0-9a-f]{24}', backup):
                raise RequestError('Подтвердите восстановление выбранной копии CHR')
            path = root / f'{backup}.zip'
            if path.is_symlink() or not path.is_file():
                raise RequestError('Резервная копия CHR не найдена', 404)
            with tempfile.TemporaryDirectory(dir=self.state, prefix='.chr-restore-') as scratch:
                with path.open('rb') as archive:
                    saved = stage_archive(archive, Path(scratch), archive_graph)
                staged = Path(scratch) / 'run'
                saved_disk = staged / disk.name
                saved_ready = staged / ready.name
                saved_hw = staged / hardware.name
                identity = lambda value: (value['id'], value['ports'], value['management'],
                                          value.get('routeros_version', DEFAULT_VERSION))
                if (len(saved['nodes']) != 1 or identity(saved['nodes'][0]) != identity(node)
                        or not saved_disk.is_file() or not saved_ready.is_file()
                        or saved_ready.read_bytes().strip() != ready.read_bytes().strip()
                        or saved_hw.is_file() != hardware.is_file()
                        or saved_hw.is_file() and json.loads(saved_hw.read_text()) != json.loads(hardware.read_text())):
                    raise RequestError('Копия создана для другой конфигурации диска или портов CHR', 409)
                recovery = self.chr_backup(slot, 'save', name=f'Перед восстановлением CHR {slot}')['backup']
                with saved_disk.open('rb') as current:
                    os.fsync(current.fileno())
                saved_disk.replace(disk)
                sync_directory(self.runtime)
                return {'id': slot, 'restored': backup, 'recovery': recovery}

    def configuration_folder(self, folder):
        if not isinstance(folder, str):
            raise RequestError('Выберите папку каталога')
        directory = self.catalog
        parts = folder.split('/') if folder else []
        if len(parts) > MAX_FOLDER_DEPTH:
            raise RequestError('Допустимо не более восьми уровней папок')
        for name in parts:
            if not FOLDER_NAME.fullmatch(name) or name != name.strip():
                raise RequestError('Некорректное имя папки')
            directory = directory / name
            if directory.is_symlink() or not directory.is_dir():
                raise RequestError('Папка не найдена', 404)
        return directory

    @staticmethod
    def folder_name(name):
        if not isinstance(name, str) or not FOLDER_NAME.fullmatch(name.strip()):
            raise RequestError('Имя папки должно содержать до 60 букв, цифр, пробелов, точек или дефисов')
        return name.strip()

    def create_configuration_folder(self, parent, name):
        name = self.folder_name(name)
        with self.catalog_lock:
            directory = self.configuration_folder(parent)
            if len(directory.relative_to(self.catalog).parts) >= MAX_FOLDER_DEPTH:
                raise RequestError('Допустимо не более восьми уровней папок')
            try:
                (directory / name).mkdir(mode=0o700)
            except FileExistsError as exc:
                raise RequestError('Папка с таким именем уже есть', 409) from exc
            sync_directory(directory)
        return {'folder': '/'.join(filter(None, (parent, name)))}

    def rename_configuration_folder(self, folder, name):
        if folder == '':
            raise RequestError('Корень каталога переименовать нельзя')
        name = self.folder_name(name)
        with self.catalog_lock:
            current = self.configuration_folder(folder)
            target = current.with_name(name)
            if target != current:
                if target.exists() or target.is_symlink():
                    raise RequestError('Папка с таким именем уже есть', 409)
                current.rename(target)
                sync_directory(target.parent)
        return {'folder': target.relative_to(self.catalog).as_posix()}

    def delete_configuration_folder(self, folder):
        if folder == '':
            raise RequestError('Корень каталога удалить нельзя')
        with self.catalog_lock:
            directory = self.configuration_folder(folder)
            try:
                directory.rmdir()
            except OSError as exc:
                if exc.errno in (errno.ENOTEMPTY, errno.EEXIST):
                    raise RequestError('Можно удалить только пустую папку', 409) from exc
                if exc.errno == errno.ENOENT:
                    raise RequestError('Папка не найдена', 404) from exc
                raise
            sync_directory(directory.parent)

    def configuration_path(self, identifier, folder=''):
        if not re.fullmatch(r'[0-9a-f]{24}', identifier):
            raise RequestError('Конфигурация не найдена', 404)
        path = self.configuration_folder(folder) / f'{identifier}.zip'
        if path.is_symlink():
            raise RequestError('Конфигурация не найдена', 404)
        return path

    def read_catalog_names(self):
        try:
            names = json.loads(self.catalog_names.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {}
        except ValueError as exc:
            raise ArchiveError('Не удалось прочитать названия конфигураций') from exc
        if not isinstance(names, dict):
            raise ArchiveError('Не удалось прочитать названия конфигураций')
        return names

    def list_configurations(self):
        configurations, folders, empty_folders = [], [], []
        with self.catalog_lock:
            names = self.read_catalog_names()
            pending = [self.catalog]
            while pending:
                directory = pending.pop()
                relative = directory.relative_to(self.catalog)
                folder = relative.as_posix() if relative.parts else ''
                entries = list(directory.iterdir())
                if folder and not entries:
                    empty_folders.append(folder)
                for path in entries:
                    if path.is_symlink():
                        continue
                    if path.is_dir() and len(relative.parts) < MAX_FOLDER_DEPTH:
                        if FOLDER_NAME.fullmatch(path.name) and path.name == path.name.strip():
                            pending.append(path)
                            folders.append(path.relative_to(self.catalog).as_posix())
                    elif path.is_file() and re.fullmatch(r'[0-9a-f]{24}\.zip', path.name):
                        try:
                            with ZipFile(path) as archive:
                                entry = describe(archive)
                                entry['name'] = names.get(path.stem, entry['name'])
                                configurations.append({'id': path.stem, 'folder': folder, **entry})
                        except (BadZipFile, ValueError, KeyError, OSError):
                            continue
        configurations.sort(key=lambda entry: (entry['created'], entry['id']), reverse=True)
        return {'configurations': configurations, 'folders': sorted(folders, key=str.casefold),
                'emptyFolders': sorted(empty_folders, key=str.casefold)}

    def preview_configuration(self, identifier, folder):
        try:
            with self.catalog_lock:
                with ZipFile(self.configuration_path(identifier, folder)) as archive:
                    details = describe(archive)
                    details['name'] = self.read_catalog_names().get(identifier, details['name'])
                    graph = archive_graph(archive_json(archive, 'topology.json', MAX_GRAPH))
        except FileNotFoundError as exc:
            raise RequestError('Конфигурация не найдена', 404) from exc
        except (BadZipFile, ValueError, KeyError) as exc:
            raise ArchiveError('Не удалось прочитать схему сохранённой конфигурации') from exc
        nodes = [{key: value for key, value in node.items()
                  if key in ('id', 'name', 'kind', 'x', 'y', 'ports', 'role', 'comment')} for node in graph['nodes']]
        return {**details, 'title': graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'nodes': nodes,
                'links': graph['links'], 'roles': graph.get('roles', DEFAULT_ROLES)}

    def rename_configuration(self, identifier, folder, name):
        name = configuration_name(name)
        with self.catalog_lock:
            if not self.configuration_path(identifier, folder).is_file():
                raise RequestError('Конфигурация не найдена', 404)
            names = self.read_catalog_names()
            names[identifier] = name
            write_json(self.catalog_names, names)
            sync_directory(self.catalog)
        return {'id': identifier, 'folder': folder, 'name': name}

    def save_configuration(self, name, folder=''):
        identifier = secrets.token_hex(12)
        with self.catalog_lock:
            destination = self.configuration_path(identifier, folder)
            temporary = tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.saving-', delete=False)
        with temporary as file:
            path = Path(file.name)
            try:
                info = self.archive(file, name)
                file.flush()
                os.fsync(file.fileno())
                with self.catalog_lock:
                    path.replace(destination)
                    sync_directory(destination.parent)
            finally:
                path.unlink(missing_ok=True)
        return {'id': identifier, 'folder': folder, **info}

    def load_configuration(self, identifier, folder=''):
        try:
            file = self.configuration_path(identifier, folder).open('rb')
        except FileNotFoundError as exc:
            raise RequestError('Конфигурация не найдена', 404) from exc
        with file:
            self.restore(file)

    def delete_configuration(self, identifier, folder=''):
        with self.catalog_lock:
            path = self.configuration_path(identifier, folder)
            try:
                names = self.read_catalog_names()
                path.unlink()
                sync_directory(path.parent)
                if identifier in names:
                    del names[identifier]
                    write_json(self.catalog_names, names)
                    sync_directory(self.catalog)
            except FileNotFoundError as exc:
                raise RequestError('Конфигурация не найдена', 404) from exc

    def move_configuration(self, identifier, folder, destination):
        with self.catalog_lock:
            current = self.configuration_path(identifier, folder)
            target = self.configuration_path(identifier, destination)
            if not current.is_file():
                raise RequestError('Конфигурация не найдена', 404)
            if current != target:
                if target.exists():
                    raise RequestError('В выбранной папке уже есть этот архив', 409)
                current.rename(target)
                sync_directory(target.parent)
                sync_directory(current.parent)
        return {'id': identifier, 'folder': destination}

    def restore(self, file):
        with self.lock:
            self.require_stopped()
        with tempfile.TemporaryDirectory(dir=self.state, prefix='.import-') as scratch:
            workspace = Path(scratch)
            graph = stage_archive(file, workspace, archive_graph)
            write_json(workspace / 'topology.json', graph)
            for path in (workspace / 'run').iterdir():
                with path.open('rb') as current:
                    os.fsync(current.fileno())
            sync_directory(workspace / 'run')
            sync_directory(workspace)
            with self.lock:
                self.require_stopped()
                transaction = self.state / RESTORE
                if transaction.exists():
                    raise RequestError('Предыдущая загрузка ещё не завершена', 409)
                previous = self.graph
                workspace.rename(transaction)
                sync_directory(self.state)
                try:
                    self.fabric.call(self.fabric.patch([], set(), {}, retain_captures=True))
                    for current in (self.graph_path, self.runtime):
                        current.rename(transaction / ('previous-' + current.name))
                    sync_directory(transaction)
                    sync_directory(self.state)
                    for current in (self.graph_path, self.runtime):
                        (transaction / current.name).rename(current)
                    sync_directory(self.state)
                    self.graph = graph
                    self.patch_fabric(retain_captures=True)
                    write_json(transaction / 'complete', True)
                    sync_directory(transaction)
                except Exception:
                    self.fabric.call(self.fabric.patch([], set(), {}, retain_captures=True))
                    recover_restore(self.state)
                    self.graph = previous
                    self.patch_fabric()
                    raise
                self.runs.clear()
                self.package_installs.clear()
                self.carriers.clear()
                self.fabric.call(self.fabric.clear_captures())
                self.wake_carrier.set()
                recover_restore(self.state)

    def coordinates(self, data):
        x, y = data.get('x'), data.get('y')
        if any(type(value) is not int or not 0 <= value <= MAX_COORD for value in (x, y)):
            raise RequestError('Координаты вне рабочей области')
        return x, y

    def device_name(self, name, slot=None):
        if not isinstance(name, str) or not NAME.fullmatch(name):
            raise RequestError('Имя должно содержать от 1 до 21 латинского символа, цифры, дефис или подчёркивание')
        if any(node['id'] != slot and node['name'].lower() == name.lower() for node in self.graph['nodes']):
            raise RequestError('Устройство с таким именем уже есть', 409)
        return name

    def add_node(self, data):
        with self.lock:
            x, y = self.coordinates(data)
            name, ports = self.device_name(data.get('name')), data.get('ports')
            kind = data.get('kind', 'router')
            if kind not in KINDS:
                raise RequestError('Выберите тип устройства')
            if kind in SINGLE_PORT and ports != 1:
                raise RequestError('У этого устройства один Ethernet-порт')
            limit = PORT_LIMITS[kind]
            if type(ports) is not int or not 1 <= ports <= limit:
                raise RequestError(f'Выберите от 1 до {limit} портов')
            nodes = self.graph['nodes']
            slot = self.graph['next_id']
            if len(nodes) >= MAX_DEVICES or slot > MAX_SLOTS:
                raise RequestError('Достигнут предел размера этого стенда')
            node = {'id': slot, 'name': name, 'kind': kind, 'ports': list(range(1, ports + 1)), 'x': x, 'y': y}
            if 'comment' in data:
                node['comment'] = validate_comment(data['comment'])
            if kind == 'router':
                node['management'] = MAX_PORTS + 1
                node.update(chr_resources(data))
                if 'role' in data:
                    node['role'] = self.role_assignment(data['role'])
                release = data.get('routeros_version', self.chr.default_version)
                if not valid_version(release):
                    raise RequestError('Выберите версию RouterOS CHR')
                if release != DEFAULT_VERSION and not self.chr.local(release):
                    raise RequestError(f'Сначала скачайте образ RouterOS {release} в каталоге', 409)
                node['routeros_version'] = release
            if kind == 'pc':
                node['network'] = PC_NETWORK.copy()
            self.commit({**self.graph, 'nodes': [*nodes, node], 'next_id': slot + 1})
            if kind in ('switch', 'nat'):
                self.patch_fabric()
                self.wake_carrier.set()

    def move_node(self, slot, data):
        self.move_nodes([{**data, 'id': slot}])

    def move_nodes(self, positions):
        if not isinstance(positions, list) or not 1 <= len(positions) <= MAX_DEVICES:
            raise RequestError('Выберите устройства для перемещения')
        with self.lock:
            updated = {}
            for position in positions:
                if not isinstance(position, dict) or type(position.get('id')) is not int:
                    raise RequestError('Некорректный номер устройства')
                slot = position['id']
                node = self.lookup(slot)
                if slot in updated:
                    raise RequestError('Устройство указано несколько раз')
                if 'from' in position and (not isinstance(position['from'], dict)
                        or self.coordinates(position['from']) != (node['x'], node['y'])):
                    raise RequestError('Схема изменилась. Откройте предпросмотр заново.', 409)
                x, y = self.coordinates(position)
                updated[slot] = {'x': x, 'y': y}
            nodes = [{**node, **updated[node['id']]} if node['id'] in updated else node
                     for node in self.graph['nodes']]
            self.commit({**self.graph, 'nodes': nodes})

    def edit_node(self, slot, data):
        with self.lock:
            node = self.lookup(slot)
            if self.package_busy(slot):
                raise RequestError('Дождитесь окончания установки пакетов', 409)
            updated = node.copy()
            if 'name' in data:
                updated['name'] = self.device_name(data['name'], slot)
            if 'comment' in data:
                updated['comment'] = validate_comment(data['comment'])
            if 'role' in data:
                if node.get('kind', 'router') != 'router':
                    raise RequestError('Назначение роли доступно только для CHR')
                updated['role'] = self.role_assignment(data['role'])
            if 'memory_mib' in data or 'vcpus' in data:
                if node.get('kind', 'router') != 'router':
                    raise RequestError('Настройка RAM и vCPU доступна только для CHR')
                if self.status(slot) not in ('stopped', 'error'):
                    raise RequestError('Остановите CHR перед изменением RAM и vCPU', 409)
                updated.update(chr_resources(data))
            if 'ports' in data:
                if node.get('kind') in SINGLE_PORT:
                    raise RequestError('У этого устройства один Ethernet-порт')
                if self.status(slot) not in ('stopped', 'error'):
                    raise RequestError('Остановите роутер перед изменением портов', 409)
                ports = data['ports']
                limit = PORT_LIMITS[node.get('kind', 'router')]
                if not valid_ports(ports, limit):
                    raise RequestError(f'Выберите от 1 до {limit} разных портов ether1–ether{limit}')
                for link in self.graph['links']:
                    if any(end[0] == slot and end[1] not in ports for end in (link['a'], link['b'])):
                        raise RequestError('Сначала отключите кабель от удаляемого порта', 409)
                updated['ports'] = sorted(ports)
            if 'script' in data:
                if node.get('kind', 'router') != 'router':
                    raise RequestError('Скрипт запуска доступен только для CHR')
                updated['script'] = validate_script(data['script'])
            if 'network' in data:
                if node.get('kind') != 'pc':
                    raise RequestError('Настройки IPv4 доступны только для тестового ПК')
                if self.status(slot) not in ('stopped', 'error'):
                    raise RequestError('Остановите ПК перед изменением настроек IPv4', 409)
                updated['network'] = pc_network(data['network'])
            nodes = [updated if item['id'] == slot else item for item in self.graph['nodes']]
            self.commit({**self.graph, 'nodes': nodes})
            if node.get('kind') == 'switch' and 'ports' in data:
                self.patch_fabric()

    def preview_rsc(self, slot, data):
        with self.lock:
            node = self.lookup(slot)
            if node.get('kind', 'router') != 'router':
                raise RequestError('Адаптация экспорта доступна только для CHR', 404)
            ports = tuple(node['ports'])
        return adapt_rsc(data.get('source'), ports, data.get('mapping', {}),
                         data.get('template', 'empty'), data.get('excludeHardware', True),
                         edited=data.get('edited'), diff=data.get('diff') is True)

    def delete_nodes(self, slots):
        with self.lock:
            selected = {node['id'] for node in self.lookup_selection(slots)}
            if any(self.status(slot) not in ('stopped', 'error') or self.package_busy(slot) for slot in selected):
                raise RequestError('Сначала остановите устройства перед удалением', 409)
            nodes = [node for node in self.graph['nodes'] if node['id'] not in selected]
            links = [link for link in self.graph['links']
                     if link['a'][0] not in selected and link['b'][0] not in selected]
            self.commit({**self.graph, 'nodes': nodes, 'links': links})
            for slot in selected:
                self.runs.pop(slot, None)
                self.package_installs.pop(slot, None)
            self.patch_fabric()
            self.wake_carrier.set()

    def endpoint(self, data):
        if not isinstance(data, list) or len(data) != 2:
            raise RequestError('Выберите порт устройства')
        node = self.lookup(data[0])
        if type(data[1]) is not int or data[1] not in node['ports']:
            raise RequestError('У этого устройства нет такого порта')
        return data

    def update_link(self, data, delete=False):
        with self.lock:
            links = self.graph['links']
            if delete:
                keep = [link for link in links if link['id'] != data]
                if len(keep) == len(links):
                    raise RequestError('Соединение уже удалено', 404)
                links = keep
            else:
                first, second = self.endpoint(data.get('a')), self.endpoint(data.get('b'))
                if first[0] == second[0]:
                    raise RequestError('Выберите порты на двух разных устройствах')
                if any(first in (link['a'], link['b']) or second in (link['a'], link['b']) for link in links):
                    raise RequestError('Порт уже подключён. Сначала удалите существующий кабель.', 409)
                link = {'id': secrets.token_hex(6), 'a': first, 'b': second}
                links = [*links, link]
            self.commit({**self.graph, 'links': links})
            self.patch_fabric()
            self.wake_carrier.set()

    def find_link(self, identifier):
        for link in self.graph['links']:
            if link['id'] == identifier:
                return link
        raise RequestError('Соединение уже удалено', 404)

    def set_link_state(self, identifier, enabled):
        if type(enabled) is not bool:
            raise RequestError('Укажите состояние кабеля')
        with self.lock:
            link = self.find_link(identifier)
            if enabled == link.get('enabled', True):
                return
            updated = link.copy()
            if enabled:
                updated.pop('enabled', None)
            else:
                updated['enabled'] = False
            self.commit({**self.graph, 'links': [updated if item is link else item for item in self.graph['links']]})
            self.patch_fabric()
            self.wake_carrier.set()

    def control_capture(self, identifier, action):
        if action not in ('start', 'stop', 'clear'):
            raise RequestError('Некорректное действие захвата')
        with self.lock:
            self.find_link(identifier)
            if not self.fabric.call(self.fabric.capture_control(identifier, action)):
                message = ('Сначала остановите захват' if action == 'clear'
                           else 'Лимит хранения PCAP исчерпан. Очистите записанный захват.')
                raise RequestError(message, 409)

    def download_capture(self, identifier):
        with self.lock:
            self.find_link(identifier)
            data = self.fabric.call(self.fabric.capture_download(identifier))
            if data is None:
                raise RequestError('На кабеле нет захвата PCAP', 404)
            return data

    def status(self, slot):
        run = self.runs.get(slot)
        if not run:
            return 'stopped'
        return run.status

    def snapshot(self):
        with self.lock:
            nodes = []
            nat = self.fabric.call(self.fabric.nat_status())
            for node in self.graph['nodes']:
                slot = node['id']
                kind = node.get('kind', 'router')
                if kind not in STARTABLE:
                    status = nat.get(slot, 'error') if kind == 'nat' else 'running'
                    result = {**node, 'status': status}
                    if kind == 'nat':
                        result.update(subnet=f'10.78.{slot}.0/24', gateway=f'10.78.{slot}.2')
                        if status == 'error':
                            result['error'] = 'Не удалось запустить выход через NAT'
                    nodes.append(result)
                    continue
                run = self.runs.get(slot)
                status = self.status(slot)
                result = {**node, 'status': status}
                if kind == 'router':
                    result.setdefault('routeros_version', DEFAULT_VERSION)
                    result.setdefault('memory_mib', CHR_MEMORY_MIB[0])
                    result.setdefault('vcpus', CHR_VCPUS[0])
                if status == 'starting':
                    result['phase'] = run.phase
                if status == 'error':
                    result['error'] = run.error or 'Процесс QEMU завершился. Проверьте журнал в run/.'
                if status == 'running' and kind in ('pc', 'linux'):
                    result['console'] = True
                if status == 'running' and kind == 'router':
                    result.update(console=True, ready=sorted(run.ports_ready), **self.public_ports(slot))
                    if run.remote_management:
                        result['remoteManagement'] = self.public_ports(slot, REMOTE_PORTS)
                    if run.remote_error:
                        result['remoteManagementError'] = run.remote_error
                    if run.acceleration:
                        result['acceleration'] = run.acceleration
                    if run.management_error:
                        result['managementError'] = run.management_error
                    if run.script_error:
                        result['scriptError'] = run.script_error
                nodes.append(result)
            return {'title': self.graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'nodes': nodes,
                    'links': self.graph['links'], 'roles': self.graph.get('roles', DEFAULT_ROLES),
                    'captures': self.fabric.call(self.fabric.capture_status())}

    def credentials(self, slot):
        with self.lock:
            self.lookup(slot)
            if self.status(slot) != 'running':
                raise RequestError('Запустите устройство', 409)
            ready = self.path(slot, 'ready')
            if not ready.is_file():
                raise RequestError('Начальная настройка RouterOS не завершена', 409)
            return {'username': 'admin', 'password': ready.read_text().strip()}

    def console_session(self, slot, data, method):
        with self.lock:
            if self.lookup(slot).get('kind', 'router') not in QEMU_CONSOLE:
                raise RequestError('У этого устройства нет последовательной консоли QEMU', 404)
            run = self.runs.get(slot)
            if run is None or run.status != 'running':
                raise RequestError('Консоль доступна после запуска устройства', 409)
            session = run.console
            if method == 'POST' and 'token' not in data:
                if self.package_busy(slot):
                    raise RequestError('Дождитесь окончания установки пакетов', 409)
                if session and not session.closed and time.monotonic() - session.used < 15:
                    raise RequestError('Консоль уже открыта. Закройте её в другой вкладке.', 409)
                if session:
                    session.close()
                try:
                    run.console = SerialSession(self.path(slot, 'serial'))
                except OSError as exc:
                    raise RequestError('Последовательный порт QEMU пока недоступен', 409) from exc
                return {'token': run.console.token}
            if session is None or session.token != data.get('token'):
                raise RequestError('Сеанс консоли завершён', 409)
            if method == 'DELETE':
                session.close()
                run.console = None
                return {}
        try:
            incoming = data.get('input', '')
            if not isinstance(incoming, str) or len(incoming) > 5500:
                raise ValueError()
            incoming = base64.b64decode(incoming, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise RequestError('Некорректный ввод консоли') from exc
        return session.exchange(incoming)

    def pc_command(self, slot, command):
        if not isinstance(command, str) or not command or len(command) > 1024 or not command.isprintable():
            raise RequestError('Введите одну команду длиной до 1024 символов')
        with self.lock:
            if self.lookup(slot).get('kind') != 'pc':
                raise RequestError('Терминал сетевой диагностики доступен только на ПК', 404)
            run = self.runs.get(slot)
            if not run or run.status != 'running':
                raise RequestError('Сначала запустите ПК', 409)
            pc = run.pc
        try:
            return pc.execute(command)
        except (ValueError, RuntimeError, OSError) as exc:
            raise RequestError(str(exc), 409) from exc

    def diagnostic_public_key(self):
        with self.diagnostic_key_lock:
            if not self.diagnostic_key.is_file():
                with tempfile.TemporaryDirectory(dir=self.state) as directory:
                    key = Path(directory) / 'diagnostics'
                    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'mikrotik-lab',
                                    '-f', str(key)], check=True, timeout=10)
                    key.replace(self.diagnostic_key)
            result = subprocess.run(['ssh-keygen', '-y', '-f', str(self.diagnostic_key)],
                                    check=True, capture_output=True, text=True, timeout=5)
        parts = result.stdout.split()
        if len(parts) < 2 or parts[0] != 'ssh-ed25519' or not re.fullmatch(r'[A-Za-z0-9+/=]+', parts[1]):
            raise RuntimeError('Invalid diagnostics key')
        return f'{parts[0]} {parts[1]} mikrotik-lab'

    def delete_chr_image(self, version):
        if not valid_version(version):
            raise CatalogError('Некорректная версия RouterOS', 400)
        with self.lock, self.image_lock, self.chr.lock:
            path = self.chr.image(version)
            if path is None:
                raise CatalogError('Удалить можно только скачанный образ CHR', 404)
            if any(node.get('kind', 'router') == 'router' and node.get('routeros_version', DEFAULT_VERSION) == version
                   for node in self.graph['nodes']):
                raise CatalogError('Этот образ используется CHR в текущей топологии', 409)
            for disk in self.runtime.glob('*.qcow2'):
                if disk.name.endswith('.linux.qcow2'):
                    continue
                try:
                    info = json.loads(subprocess.run(
                        ['qemu-img', 'info', '-U', '-f', 'qcow2', '--output=json', str(disk)],
                        capture_output=True, check=True, timeout=10).stdout)
                except RUNTIME_ERRORS as exc:
                    raise CatalogError('Не удалось проверить зависимости дисков CHR', 409) from exc
                backing = info.get('full-backing-filename')
                if backing and Path(backing).resolve() == path.resolve():
                    raise CatalogError('Этот образ используется сохранённым диском CHR', 409)
            snapshot = self.chr.delete_image(version)
            if self.image == path:
                self.image = None
            return snapshot

    def recover_image_change(self):
        transaction = self.state / IMAGE_CHANGE
        if not transaction.exists():
            return
        record = transaction / 'change.json'
        if record.is_file():
            change = json.loads(record.read_text(encoding='utf-8'))
            node = self.lookup(change['slot'])
            if node.get('routeros_version', DEFAULT_VERSION) == change['previous']:
                for kind in IMAGE_RUNTIME_FILES:
                    old = transaction / kind
                    if old.is_file():
                        old.replace(self.path(change['slot'], kind))
                sync_directory(self.runtime)
        shutil.rmtree(transaction)
        sync_directory(self.state)

    def change_chr_image(self, slot, version, confirmed):
        if confirmed is not True:
            raise RequestError('Подтвердите замену образа CHR')
        if not valid_version(version):
            raise RequestError('Выберите версию RouterOS CHR')
        with self.lock:
            node = self.lookup(slot)
            if node.get('kind', 'router') != 'router':
                raise RequestError('Заменить образ можно только у CHR', 404)
            if self.status(slot) not in ('stopped', 'error') or self.package_busy(slot):
                raise RequestError('Остановите CHR перед заменой образа', 409)
            previous = node.get('routeros_version', DEFAULT_VERSION)
            if version == previous or not self.chr.local(version):
                raise RequestError('Выберите другой скачанный образ RouterOS', 409)
            self.select_image(version)
            disk = self.path(slot, 'qcow2')
            backup = None
            if disk.is_file():
                backups = self.state / 'chr-image-backups'
                backups.mkdir(mode=0o700, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=backups, prefix='.staged-') as scratch:
                    staged = Path(scratch) / 'backup'
                    staged.mkdir(mode=0o700)
                    output = staged / 'disk.qcow2'
                    subprocess.run(['qemu-img', 'convert', '-f', 'qcow2', '-O', 'qcow2', str(disk), str(output)],
                                   check=True, capture_output=True, timeout=90)
                    for kind in ('ready', 'hardware.json'):
                        path = self.path(slot, kind)
                        if path.is_file():
                            shutil.copy2(path, staged / kind)
                    write_json(staged / 'device.json', node)
                    for file in staged.iterdir():
                        with file.open('rb') as current:
                            os.fsync(current.fileno())
                    sync_directory(staged)
                    backup = backups / f'{slot}-{previous}-{secrets.token_hex(6)}'
                    staged.rename(backup)
                    sync_directory(backups)
            transaction = self.state / IMAGE_CHANGE
            transaction.mkdir(mode=0o700)
            try:
                write_json(transaction / 'change.json', {'slot': slot, 'previous': previous})
                sync_directory(transaction)
                sync_directory(self.state)
                for kind in IMAGE_RUNTIME_FILES:
                    path = self.path(slot, kind)
                    if path.is_file():
                        path.rename(transaction / kind)
                sync_directory(transaction)
                sync_directory(self.runtime)
                updated = {**node, 'routeros_version': version}
                updated.pop('config', None)
                self.commit({**self.graph, 'nodes': [updated if item['id'] == slot else item
                                                    for item in self.graph['nodes']]})
                sync_directory(self.state)
            finally:
                self.recover_image_change()
            self.runs.pop(slot, None)
            self.package_installs.pop(slot, None)
            return {'snapshot': self.snapshot(), 'backup': backup.relative_to(self.state).as_posix() if backup else None}

    def package_busy(self, slot):
        return self.package_installs.get(slot, {}).get('status') in ('queued', 'uploading', 'restarting')

    def delete_chr_package(self, version, name):
        with self.lock:
            if any(self.package_busy(slot) and job['version'] == version and name in job['names']
                   for slot, job in self.package_installs.items()):
                raise CatalogError('Дождитесь окончания установки пакетов', 409)
            return self.chr.delete_package(version, name)

    def router_package_version(self, slot):
        node = self.lookup(slot)
        if node.get('kind', 'router') != 'router':
            raise RequestError('Пакеты RouterOS доступны только для CHR', 404)
        return node.get('routeros_version', DEFAULT_VERSION)

    def router_package_inventory(self, slot):
        result = ssh_diagnostic(REMOTE_PORTS['ssh'][1] + slot, self.diagnostic_key,
                                self.path(slot, 'ssh-known-hosts'), 'packages')
        if result['exitCode']:
            raise RuntimeError('Не удалось прочитать список установленных пакетов CHR')
        inventory = {}
        for line in result['output'].splitlines():
            fields = re.search(r'\bname=([a-z0-9-]+)\s+version=([a-z0-9.]+)\b', line)
            if fields and not re.match(r'^\s*\d+\s+[A-Z]*A[A-Z]*\s', line):
                inventory[fields[1]] = fields[2]
        if 'routeros' not in inventory:
            raise RuntimeError('Не удалось определить фактическую версию RouterOS')
        return inventory

    def router_packages(self, slot, inventory=False):
        with self.lock:
            version = self.router_package_version(slot)
            run = self.runs.get(slot)
            can_install = bool(run and run.status == 'running' and 'ssh' in run.ports_ready
                               and not self.package_busy(slot))
            operation = dict(self.package_installs.get(slot, {}))
        listing = self.chr.packages(version, local_only=True)
        installed = operation.get('installed')
        if inventory and can_install:
            try:
                installed = sorted(self.router_package_inventory(slot))
            except RUNTIME_ERRORS as exc:
                raise RequestError('Не удалось прочитать список установленных пакетов CHR', 409) from exc
        return {**listing, 'canInstall': can_install, 'operation': operation, 'installed': installed}

    def install_packages(self, slot, names, reboot):
        if reboot is not True:
            raise RequestError('Подтвердите перезагрузку CHR')
        names = self.chr.validate_package_names(names)
        with self.lock, self.chr.lock:
            version = self.router_package_version(slot)
            run = self.runs.get(slot)
            if not run or run.status != 'running' or 'ssh' not in run.ports_ready:
                raise RequestError('Запустите CHR и дождитесь доступности SSH', 409)
            if run.configuration_busy:
                raise RequestError('Дождитесь завершения транзакции RouterOS', 409)
            if self.package_busy(slot):
                raise RequestError('На CHR уже выполняется установка пакетов', 409)
            if run.console and not run.console.closed:
                raise RequestError('Закройте консоль QEMU перед установкой пакетов', 409)
            if any(not self.chr.package_path(version, name).is_file() for name in names):
                raise RequestError('Сначала скачайте выбранные пакеты этой версии', 409)
            job = {'status': 'queued', 'version': version, 'names': names}
            self.package_installs[slot] = job
            self.package_worker.submit(self.install_packages_job, slot, version, job)
        return self.router_packages(slot)

    def install_packages_job(self, slot, version, job):
        password = ''
        try:
            with self.lock:
                job['status'] = 'uploading'
                node = self.lookup(slot)
                run = self.runs[slot]
            installed = self.router_package_inventory(slot)
            if installed['routeros'] != version:
                raise RuntimeError('Версия запущенного CHR отличается от версии выбранных пакетов')
            names = [name for name in job['names'] if name not in installed]
            if names:
                with tempfile.TemporaryDirectory(dir=self.state, prefix='.npk-upload-') as scratch:
                    directory = Path(scratch)
                    with self.chr.lock:
                        files = [self.chr.package_path(version, name) for name in names]
                        for file in files:
                            os.link(file, directory / file.name)
                    password = self.path(slot, 'ready').read_text().strip()
                    with RouterConsole(self.path(slot, 'serial'), password, login_timeout=25) as console:
                        console.stage_packages(directory, [file.name for file in files], REMOTE_PORTS['ssh'][1] + slot,
                                               self.diagnostic_key, self.path(slot, 'ssh-known-hosts'),
                                               self.diagnostic_public_key())
                        with self.lock:
                            job['status'] = 'restarting'
                        console.reboot(self.closing)
                        if any(port > CHR_ROOT_PORTS for port in node['ports']):
                            console.synchronize()
                            nics = {f'ether{port}': self.chr_data_nic(node, port) for port in node['ports']}
                            nics['lab-mgmt'] = self.nic('nicmgmt', 'netmgmt', self.mac(slot, node['management']), 20)
                            self.detect_chr_interfaces(slot, run, console, nics, extended=True)
                deadline = time.monotonic() + 40
                while True:
                    try:
                        installed = self.router_package_inventory(slot)
                        break
                    except RUNTIME_ERRORS:
                        if time.monotonic() >= deadline or self.closing.wait(1):
                            raise
                if any(installed.get(name) != version for name in names):
                    raise RuntimeError('RouterOS не подтвердил установку всех выбранных пакетов')
            with self.lock:
                job.update(status='ready', installed=sorted(installed))
        except RUNTIME_ERRORS as exc:
            message = str(exc) if isinstance(exc, RuntimeError) else 'Не удалось установить пакеты на CHR'
            if password:
                message = message.replace(password, '***')
            with self.lock:
                job.update(status='failed', error=message)

    def router_diagnostics(self, slot, command):
        if not isinstance(command, str) or command not in DIAGNOSTIC_COMMANDS:
            raise RequestError('Выберите команду диагностики из списка')
        with self.lock:
            if self.lookup(slot).get('kind', 'router') != 'router':
                raise RequestError('SSH-диагностика доступна только для CHR', 404)
            run = self.runs.get(slot)
            if not run or run.status != 'running' or 'ssh' not in run.ports_ready:
                raise RequestError('SSH-диагностика доступна после запуска CHR и подготовки SSH', 409)
            if not run.diagnostic_lock.acquire(blocking=False):
                raise RequestError('На этом CHR уже выполняется диагностика', 409)
        try:
            if not self.diagnostic_slots.acquire(blocking=False):
                raise RequestError('Слишком много запросов диагностики. Повторите попытку.', 429)
            try:
                result = ssh_diagnostic(REMOTE_PORTS['ssh'][1] + slot, self.diagnostic_key,
                                        self.path(slot, 'ssh-known-hosts'), command)
            except subprocess.TimeoutExpired as exc:
                raise RequestError('Превышено время ожидания ответа SSH', 504) from exc
            finally:
                self.diagnostic_slots.release()
            with self.lock:
                if run.status != 'running' or self.runs.get(slot) is not run:
                    raise RequestError('Сеанс SSH прерван при остановке CHR', 409)
            return result
        finally:
            run.diagnostic_lock.release()

    def router_port_operation(self, slot, port, operation):
        if type(port) is not int:
            raise RequestError('Выберите порт данных CHR', 404)
        return self.router_rest_operation(slot, operation, port)

    def router_rest_operation(self, slot, operation, port=None, instance_id=None, exclusive=False):
        with self.lock:
            node = self.lookup(slot)
            if node.get('kind', 'router') != 'router':
                raise RequestError('Операция доступна только для CHR', 404)
            if port is not None and (type(port) is not int or port not in node['ports']):
                raise RequestError('Выберите порт данных CHR', 404)
            run = self.runs.get(slot)
            if (not run or run.status != 'running' or node.get('routeros_version', DEFAULT_VERSION).startswith('6.')
                    or 'http' not in run.ports_ready or self.package_busy(slot)):
                raise RequestError('Запустите CHR с RouterOS 7 и дождитесь доступности HTTP', 409)
            if instance_id is not None and run.instance_id != instance_id:
                raise RequestError('CHR был перезапущен после подготовки транзакции', 409)
            mac = self.data_mac(node, port) if port is not None else None
            password = self.path(slot, 'ready').read_text(encoding='utf-8').strip()
            if not run.diagnostic_lock.acquire(blocking=False):
                raise RequestError('На этом CHR уже выполняется диагностика', 409)
            run.configuration_busy = exclusive
        try:
            if not self.diagnostic_slots.acquire(blocking=False):
                raise RequestError('Слишком много запросов диагностики. Повторите попытку.', 429)
            try:
                router = RouterRest(WEB_PORTS['http'][1] + slot, password)
                result = operation(router, mac)
            finally:
                self.diagnostic_slots.release()
        except (*RUNTIME_ERRORS, HTTPException) as exc:
            raise RequestError('Не удалось получить подтверждение от RouterOS REST API', 502) from exc
        finally:
            with self.lock:
                run.configuration_busy = False
            run.diagnostic_lock.release()
        if result.get('changed'):
            target = f'data port {port}' if port is not None else result['resource']
            print(f'MCP: RouterOS {target} changed on CHR {slot}', flush=True)
        if port is not None:
            result.update(port=port, mac=mac)
        return {'id': slot, **result}

    @staticmethod
    def public_ports(slot, ports=WEB_PORTS):
        return {name: public + slot for name, (public, _, _) in ports.items()}

    def monitor_management(self):
        while not self.closing.wait(1):
            with self.lock:
                for slot, run in self.runs.items():
                    if run.console and time.monotonic() - run.console.used > 15:
                        run.console.close()
                        run.console = None
                    if (run.kind != 'router' or run.status != 'running' or (run.webfig_disabled and not run.remote_management)
                            or run.last_probe > time.monotonic() - 6):
                        continue
                    run.last_probe = time.monotonic()
                    self.probes.submit(self.check_management, slot, run)

    def check_management(self, slot, run):
        web_ready = set()
        if not run.webfig_disabled:
            web_ready = {protocol for protocol in ('http', 'https')
                         if self.probe(WEB_PORTS[protocol][0] + slot, protocol)}
        ssh_ready = False
        if run.remote_management:
            try:
                with socket.create_connection(('127.0.0.1', REMOTE_PORTS['ssh'][1] + slot), timeout=2) as conn:
                    ssh_ready = conn.recv(32).startswith(b'SSH-')
            except OSError:
                pass
        with self.lock:
            if self.runs.get(slot) is run and run.status == 'running':
                run.ports_ready = web_ready | ({'ssh'} if ssh_ready else set())
                if run.webfig_disabled:
                    return
                if len(web_ready) == 2:
                    run.management_error = ''
                else:
                    missing = '/'.join(protocol.upper() for protocol in ('http', 'https') if protocol not in web_ready)
                    run.management_error = f'WebFig не отвечает по {missing}. Консоль доступна.'

    def forward_options(self, slot):
        rules = [f'hostfwd=tcp:127.0.0.1:{local + slot}-10.77.0.15:{destination}'
                 for _, local, destination in (*WEB_PORTS.values(), *REMOTE_PORTS.values())]
        web = [(public + slot, local + slot) for public, local, _ in WEB_PORTS.values()]
        remote = [(public + slot, local + slot) for public, local, _ in REMOTE_PORTS.values()]
        return ','.join(rules), web, remote

    def select_image(self, release=DEFAULT_VERSION):
        if release != DEFAULT_VERSION:
            path = self.chr.image(release)
            if path is None:
                raise RuntimeError(f'Сначала скачайте образ RouterOS {release} в каталоге')
            return path
        with self.image_lock:
            if self.image is not None:
                return self.image
            if self.requested_image and self.requested_image.suffix != '.zip':
                if sha256(self.requested_image) != IMAGE_RAW_HASH:
                    raise RuntimeError('Указанный образ отличается от официального CHR 7.25.2')
                image = self.requested_image
            elif not self.requested_image and self.legacy_image.is_file() and sha256(self.legacy_image) == IMAGE_RAW_HASH:
                image = self.legacy_image
            elif not self.requested_image and (cached := self.chr.image(DEFAULT_VERSION)):
                image = cached
            else:
                image = ensure_image(self.state, self.requested_image)
            if ',' in str(image):
                raise RuntimeError('Путь к образу CHR не должен содержать запятую')
            self.image = image
            return image

    def power_selected(self, slots, action):
        if action not in ('start', 'stop'):
            raise RequestError('Выберите запуск или остановку выделенных устройств')
        status, operation = ('stopped', self.start) if action == 'start' else ('running', self.stop)
        with self.lock:
            for node in self.lookup_selection(slots):
                slot = node['id']
                run = self.runs.get(slot)
                if run and run.configuration_busy:
                    continue
                if node.get('kind', 'router') in STARTABLE and self.status(slot) == status and not self.package_busy(slot):
                    operation(slot)

    def start(self, slot=None):
        with self.lock:
            nodes = self.graph['nodes'] if slot is None else [self.lookup(slot)]
            for node in nodes:
                kind = node.get('kind', 'router')
                if kind not in STARTABLE:
                    continue
                key = node['id']
                if self.package_busy(key):
                    if slot is not None:
                        raise RequestError('Дождитесь окончания установки пакетов', 409)
                    continue
                if self.status(key) not in ('stopped', 'error'):
                    continue
                run = self.runs[key] = RouterRun(kind=kind)
                for endpoint in list(self.carriers):
                    if endpoint[0] == key:
                        del self.carriers[endpoint]
                boot = {'router': self.boot, 'pc': self.boot_pc, 'linux': self.boot_linux}[kind]
                self.work.submit(boot, node, run)

    def boot_pc(self, node, run):
        slot = node['id']
        with self.lock:
            if run.cancelled.is_set():
                run.status = 'stopped'
                return
            run.status = 'starting'
            run.phase = 'Настройка сетевого интерфейса ПК'
        pc = None
        try:
            (port,) = self.fabric.call(self.fabric.listen(slot, [1]))
            with self.path(slot, 'log').open('wb') as log:
                pc = TestPc(port, self.mac(slot, 1), node.get('network', PC_NETWORK), log)
            with self.lock:
                run.pc = pc
                run.process = pc.process
                self.children.add(pc.process)
                self.wake_carrier.set()
                if run.cancelled.is_set():
                    pc.process.terminate()
            pc.wait_ready()
            with self.lock:
                if not run.cancelled.is_set():
                    run.status = 'running'
                    return
        except RUNTIME_ERRORS as exc:
            run.error = f'{run.phase}: {exc}'
        self.finish(slot, run)

    def linux_image(self, run):
        image = self.state / LINUX_IMAGE
        with self.linux_image_lock:
            if run.cancelled.is_set():
                raise RuntimeError('Подготовка Linux-ПК отменена')
            if image.is_file():
                return image
            run.phase = 'Скачивание образа Debian 13'
            with urlopen(f'{LINUX_IMAGE_SOURCE}/SHA512SUMS', timeout=15) as response:
                sums = response.read(64 * 1024)
            checksum = re.search(rb'^([0-9a-f]{128})[ \t]+\*?' + re.escape(LINUX_IMAGE.encode()) + rb'\r?$',
                                 sums, re.MULTILINE)
            if checksum is None:
                raise RuntimeError('На сайте Debian отсутствует контрольная сумма образа')
            with tempfile.TemporaryDirectory(dir=self.state, prefix='.debian-download-') as scratch:
                candidate = Path(scratch) / LINUX_IMAGE
                sha = hashlib.sha512()
                downloaded = 0
                deadline = time.monotonic() + 720
                with urlopen(f'{LINUX_IMAGE_SOURCE}/{LINUX_IMAGE}', timeout=15) as source, candidate.open('wb') as target:
                    total = int(source.headers.get('Content-Length', '0'))
                    if not 0 <= total <= MAX_LINUX_IMAGE:
                        raise RuntimeError('Объём образа Debian превышает допустимый')
                    while not run.cancelled.is_set() and time.monotonic() < deadline:
                        block = source.read(1024 * 1024)
                        if not block:
                            break
                        downloaded += len(block)
                        if downloaded > MAX_LINUX_IMAGE:
                            raise RuntimeError('Объём образа Debian превышает допустимый')
                        sha.update(block)
                        target.write(block)
                        progress = f'{downloaded // 1024**2} МиБ'
                        if total:
                            progress += f' из {total // 1024**2} МиБ'
                        run.phase = f'Скачивание образа Debian 13 · {progress}'
                    else:
                        raise RuntimeError('Скачивание образа Debian прервано')
                if sha.hexdigest() != checksum[1].decode():
                    raise RuntimeError('SHA-512 образа не совпадает с опубликованной Debian')
                candidate.chmod(0o444)
                candidate.replace(image)
            return image

    def boot_linux(self, node, run):
        slot = node['id']
        with self.lock:
            if run.cancelled.is_set():
                run.status = 'stopped'
                return
            run.status = 'starting'
            run.phase = 'Подготовка диска Linux-ПК'
        disk = self.path(slot, 'linux.qcow2')
        handed_off = False
        try:
            if not disk.is_file():
                image = self.linux_image(run)
                if run.cancelled.is_set():
                    return
                run.phase = 'Создание диска Linux-ПК'
                with tempfile.TemporaryDirectory(dir=self.runtime, prefix='.linux-disk-') as scratch:
                    prepared = Path(scratch) / 'disk.qcow2'
                    subprocess.run(['qemu-img', 'convert', '-q', '-f', 'qcow2', '-O', 'qcow2', str(image), str(prepared)],
                                   check=True, timeout=120)
                    subprocess.run(['qemu-img', 'resize', '-q', '-f', 'qcow2', str(prepared), str(LINUX_DISK_CAPACITY)],
                                   check=True, timeout=30)
                    with prepared.open('rb') as current:
                        os.fsync(current.fileno())
                    prepared.replace(disk)
                    sync_directory(self.runtime)
            if run.cancelled.is_set():
                return
            for kind in ('serial', 'qmp'):
                self.path(slot, kind).unlink(missing_ok=True)
            (port,) = self.fabric.call(self.fabric.listen(slot, [1]))
            command = self.qemu_command(node, disk, memory=768, disk_bus='virtio')
            command.extend([
                '-netdev', f'socket,id=net1,connect=127.0.0.1:{port}',
                '-device', self.device_arg(self.nic('nic1', 'net1', self.mac(slot, 1), 9)),
            ])
            command.extend(self.linux_boot_data(node))
            if not self.launch_qemu(slot, run, command, 'Загрузка Debian'):
                return
            self.wait_for(run, lambda: self.path(slot, 'serial').exists(), 30, 'последовательного порта QEMU')
            self.wake_carrier.set()
            with self.lock:
                if not run.cancelled.is_set():
                    run.status = 'running'
                    handed_off = True
        except (*RUNTIME_ERRORS, HTTPException) as exc:
            run.error = f'{run.phase}: {exc}'
            print(f'{node["name"]}: {run.error}', flush=True)
        finally:
            if not handed_off:
                self.finish(slot, run)

    def linux_boot_data(self, node):
        slot = node['id']
        seed = self.path(slot, 'linux-seed')
        seed.mkdir(mode=0o700, exist_ok=True)
        write_json(seed / 'meta-data', {
            'instance-id': f'mikrotik-lab-{slot}',
            'local-hostname': node['name'].lower().replace('_', '-').rstrip('-'),
        })
        write_json(seed / 'network-config', {
            'version': 2,
            'ethernets': {'ether1': {
                'match': {'macaddress': self.mac(slot, 1)},
                'set-name': 'ether1', 'dhcp4': True, 'optional': True,
            }},
        })
        # The guest's local serial console is the only preconfigured login path.
        cloud_config = {
            'users': [], 'disable_root': True, 'ssh_pwauth': False,
            'write_files': [{
                'path': '/etc/systemd/system/serial-getty@ttyS0.service.d/lab.conf',
                'permissions': '0644',
                'content': '[Service]\nExecStart=\n'
                           'ExecStart=-/sbin/agetty --autologin root --keep-baud 115200,57600,38400,9600 %I $TERM\n',
            }],
            'runcmd': [
                ['systemctl', 'daemon-reload'],
                ['systemctl', '--no-block', 'restart', 'serial-getty@ttyS0.service'],
            ],
        }
        (seed / 'user-data').write_text('#cloud-config\n' + json.dumps(cloud_config) + '\n', encoding='utf-8')
        volume = {'driver': 'vvfat', 'dir': str(seed), 'label': 'CIDATA', 'node-name': 'seed', 'read-only': True}
        return ['-blockdev', json.dumps(volume), '-device', 'virtio-blk-pci,drive=seed,addr=0xa']

    def qemu_command(self, node, disk, *, memory, vcpus=1, disk_bus='ide', accel='tcg'):
        slot = node['id']
        return [
            'qemu-system-x86_64', '-name', node['name'], '-machine', f'pc,accel={accel}', '-cpu', 'max',
            '-smp', str(vcpus), '-m', str(memory), '-display', 'none', '-monitor', 'none',
            '-qmp', f'unix:{self.path(slot, "qmp")},server=on,wait=off',
            '-serial', f'unix:{self.path(slot, "serial")},server=on,wait=off',
            '-drive', f'file={disk},format=qcow2,if={disk_bus}', '-boot', 'order=c',
            '-object', 'rng-random,id=lab-rng,filename=/dev/urandom',
            '-device', 'virtio-rng-pci,rng=lab-rng',
        ]

    def launch_qemu(self, slot, run, command, phase):
        with self.lock:
            if run.cancelled.is_set():
                return None
            with self.path(slot, 'log').open('wb') as log:
                process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            run.process = process
            self.children.add(process)
            run.phase = phase
            return process

    def boot(self, node, run):
        slot = node['id']
        with self.lock:
            if run.cancelled.is_set():
                run.status = 'stopped'
                return
            run.status = 'starting'
            run.phase = 'Подготовка диска CHR'
        process = None
        handed_off = False
        provisional = self.path(slot, 'pending.qcow2')
        overlay = self.path(slot, 'qcow2')
        ready = self.path(slot, 'ready')
        temporary = self.path(slot, 'ready.tmp')
        try:
            if run.cancelled.is_set():
                return
            release = node.get('routeros_version', DEFAULT_VERSION)
            legacy = release.startswith('6.')
            if not ready.exists() and temporary.is_file() and overlay.is_file():
                temporary.replace(ready)
            if ready.exists():
                if not overlay.is_file():
                    raise RuntimeError('Файл диска уже настроенного CHR отсутствует')
                self.check_backing(overlay, release)
                disk = overlay
            else:
                # The provisional disk has never been exposed through the UI.
                provisional.unlink(missing_ok=True)
                if overlay.exists():
                    raise RuntimeError(f'В run/ найден диск {overlay.name} без маркера готовности')
                image = self.select_image(release)
                if run.cancelled.is_set():
                    return
                disk = provisional
                subprocess.run(['qemu-img', 'create', '-q', '-f', 'qcow2', '-F', 'raw',
                                '-b', str(image), str(disk)], check=True, timeout=30)

            for kind in ('serial', 'qmp', 'ssh-known-hosts'):
                self.path(slot, kind).unlink(missing_ok=True)
            listeners = self.fabric.call(self.fabric.listen(slot, node['ports']))
            nics = {f'ether{port}': self.chr_data_nic(node, port) for port in node['ports']}
            nics['lab-mgmt'] = self.nic('nicmgmt', 'netmgmt', self.mac(slot, node['management']), 20)
            extended = any(port > CHR_ROOT_PORTS for port in node['ports'])
            command = self.qemu_command(node, disk, memory=node.get('memory_mib', CHR_MEMORY_MIB[0]),
                                        vcpus=node.get('vcpus', CHR_VCPUS[0]), accel='kvm:tcg')
            if extended:
                # Both bridges stay at fixed locations, including with a sparse list of ports.
                for index in range(2):
                    command.extend(['-device', f'pci-bridge,id=data-pci{index + 1},bus=pci.0,addr=0x{26 + index:x},'
                                               f'chassis_nr={index + 1},shpc=off'])
            for port, listener in zip(node['ports'], listeners):
                command.extend(['-netdev', f'socket,id=net{port},connect=127.0.0.1:{listener}',
                                '-device', self.device_arg(nics[f'ether{port}'])])
            rules, forwards, remote_forwards = self.forward_options(slot)
            command.extend([
                '-netdev', f'user,id=netmgmt,restrict=on,net=10.77.0.0/24,{rules}',
                '-device', self.device_arg(nics['lab-mgmt']),
            ])
            process = self.launch_qemu(slot, run, command, 'Загрузка RouterOS')
            if process is None:
                return
            self.wait_for(run, lambda: self.path(slot, 'serial').exists(), 30, 'QEMU serial')
            self.wake_carrier.set()

            hardware = self.path(slot, 'hardware.json')
            configured = json.loads(hardware.read_text()) if hardware.is_file() else {}
            if not isinstance(configured, dict):
                configured = {}
            wanted = {'ports': node['ports'], 'management': node['management']}
            ports_changed = any(configured.get(key) != value for key, value in wanted.items())
            fresh = not ready.exists()
            script = node.get('script', '')
            fingerprint = None
            try:
                if legacy:
                    run.remote_error = 'SSH-диагностика и API панели доступны для RouterOS 7.'
                elif not shutil.which('ssh'):
                    raise OSError('ssh unavailable')
                else:
                    public_key = self.diagnostic_public_key()
                    fingerprint = hashlib.sha256(public_key.encode()).hexdigest()
            except RUNTIME_ERRORS:
                run.remote_error = 'Для SSH-диагностики нужен клиент OpenSSH и ключ панели.'
            remote_configured = fingerprint is not None and not fresh and configured.get('remote_key') == fingerprint
            needs_console = fresh or ports_changed or extended or bool(script.strip())
            remote_pending = fingerprint is not None and not remote_configured
            if needs_console or remote_pending:
                password = secrets.token_hex(12) if fresh else ready.read_text().strip()
                current_password = '' if fresh else password
                with self.lock:
                    run.phase = 'Настройка портов и служб RouterOS' if needs_console else 'Настройка SSH и RouterOS API на CHR'
                try:
                    with RouterConsole(self.path(slot, 'serial'), current_password,
                                       login_timeout=480 if needs_console else 60, legacy=legacy) as console:
                        if run.cancelled.is_set():
                            return
                        if fresh or ports_changed or extended:
                            interfaces = self.detect_chr_interfaces(slot, run, console, nics, extended)
                        if fresh or ports_changed:
                            console.configure_ports(interfaces)
                            if fresh:
                                config = ASSET / 'configs' / node['config'] if node.get('config') else None
                                console.provision(node['name'], config, password)
                                with self.lock:
                                    if run.cancelled.is_set():
                                        return
                                    temporary.write_text(password + '\n')
                                    provisional.replace(overlay)
                                    temporary.replace(ready)
                            else:
                                console.enable_management()
                            if remote_configured:
                                wanted['remote_key'] = fingerprint
                            write_json(hardware, wanted)
                        if remote_pending:
                            diagnostic_password = secrets.token_hex(24)
                            with self.lock:
                                run.phase = 'Настройка SSH и RouterOS API на CHR'
                            try:
                                console.enable_remote_management(public_key, diagnostic_password)
                                wanted['remote_key'] = fingerprint
                                write_json(hardware, wanted)
                                remote_configured = True
                            except (OSError, RuntimeError) as exc:
                                sanitized = str(exc).replace(diagnostic_password, '***').replace(password, '***')
                                print(f'{node["name"]}: SSH/API: {sanitized}', flush=True)
                                run.remote_error = 'Не удалось настроить SSH и RouterOS API. Проверьте консоль CHR.'
                        if script.strip():
                            try:
                                parts = script_parts(script)
                                for index, (line, part) in enumerate(parts, 1):
                                    if run.cancelled.is_set():
                                        return
                                    with self.lock:
                                        run.phase = (f'Выполнение скрипта запуска ({index}/{len(parts)})'
                                                     if len(parts) > 1 else 'Выполнение скрипта запуска')
                                    try:
                                        console.import_script(part, 'lab-start.rsc')
                                    except (OSError, RuntimeError) as exc:
                                        if len(parts) > 1:
                                            raise RuntimeError(f'Часть {index} из {len(parts)}, строка {line}: {exc}') from exc
                                        raise
                            except (OSError, RuntimeError, RscError) as exc:
                                run.script_error = f'Скрипт запуска не выполнен: {exc}'
                except (OSError, RuntimeError) as exc:
                    sanitized = str(exc).replace(password, '***')
                    print(f'{node["name"]}: {run.phase}: {sanitized}', flush=True)
                    if needs_console:
                        run.management_error = f'{run.phase}: {sanitized}'
                        run.webfig_disabled = True
                    if remote_pending and not remote_configured:
                        run.remote_error = 'Не удалось настроить SSH и RouterOS API. Проверьте консоль CHR.'

            if process.poll() is not None:
                raise RuntimeError(f'Процесс QEMU завершился с кодом {process.returncode}')
            try:
                run.acceleration = 'KVM' if qmp(self.path(slot, 'qmp'), 'query-kvm')['enabled'] else 'TCG'
            except RUNTIME_ERRORS:
                pass
            try:
                self.fabric.call(self.fabric.open_web_ports(slot, self.bind or '0.0.0.0', forwards))
            except OSError as exc:
                run.management_error = f'Не удалось открыть TCP-порты управления: {exc}'
                run.webfig_disabled = True
            if remote_configured:
                try:
                    self.fabric.call(self.fabric.open_web_ports(slot, self.bind or '0.0.0.0', remote_forwards))
                    run.remote_management = True
                except OSError as exc:
                    print(f'{node["name"]}: SSH/API: {exc}', flush=True)
                    run.remote_error = 'Не удалось открыть TCP-порты SSH и RouterOS API.'
            with self.lock:
                if not run.cancelled.is_set():
                    # CHR remains usable through its serial console if a web service is unavailable.
                    run.status = 'running'
                    handed_off = True
                    return
        except RUNTIME_ERRORS as exc:
            if not run.cancelled.is_set():
                detail = f'{run.phase}: {exc}'
                if process and process.poll() is not None:
                    detail += '\n' + self.path(slot, 'log').read_text(errors='replace')[-1000:]
                run.error = detail
                print(f'{node["name"]}: {detail}', flush=True)
        finally:
            if not handed_off:
                self.finish(slot, run)

    def check_backing(self, overlay, release):
        result = subprocess.run(['qemu-img', 'info', '-f', 'qcow2', '--output=json', str(overlay)],
                                capture_output=True, check=True, timeout=15)
        info = json.loads(result.stdout)
        if 'backing-filename' not in info:
            # A restored archive contains a self-contained QCOW2 disk.
            return
        image = self.select_image(release)
        backing = Path(info.get('full-backing-filename', '/')).resolve()
        if backing != image.resolve():
            # Only legacy 7.25.2 disks can have moved between the old seed and state folders.
            same_legacy_image = release == DEFAULT_VERSION and (
                sha256(backing) == IMAGE_RAW_HASH if backing.is_file() else backing.name == IMAGE_FILE)
            if not same_legacy_image:
                raise RuntimeError(f'Базовый диск CHR не соответствует версии RouterOS {release}')
            subprocess.run(['qemu-img', 'rebase', '-u', '-F', 'raw', '-b', str(image), str(overlay)],
                           check=True, timeout=15)

    @staticmethod
    def mac(slot, port):
        return f'52:54:00:00:{slot:02x}:{port:02x}'

    def data_mac(self, node, port):
        index = 128 + port if port == node['management'] else port
        return self.mac(node['id'], index)

    def chr_data_nic(self, node, port):
        bus, address = 'pci.0', 8 + port
        if port > CHR_ROOT_PORTS:
            bridge, offset = divmod(port - CHR_ROOT_PORTS - 1, CHR_PORTS_PER_BRIDGE)
            bus, address = f'data-pci{bridge + 1}', offset + 1
        return self.nic(f'nic{port}', f'net{port}', self.data_mac(node, port), address, bus=bus)

    def detect_chr_interfaces(self, slot, run, console, nics, extended):
        interfaces = {name: nic['mac'] for name, nic in nics.items()}
        missing = console.wait_for_ports(interfaces, 6 if extended else 100)
        if extended:
            for _ in range(3):
                if not missing:
                    break
                self.reconnect_chr_nics(slot, run, nics, missing)
                missing = console.wait_for_ports(interfaces, 10)
        if missing:
            raise RuntimeError(f'{slot}: CHR не обнаружил порты: {", ".join(missing)}')
        return interfaces

    def reconnect_chr_nics(self, slot, run, nics, missing):
        path = self.path(slot, 'qmp')
        devices = [nics[name] for name in missing]
        identifiers = {nic['id'] for nic in devices}
        print(f'{slot}: Повторное подключение адаптеров CHR: {", ".join(missing)}', flush=True)
        if run.cancelled.is_set():
            raise RuntimeError('Подготовка CHR отменена')
        for nic in devices:
            qmp(path, 'device_del', {'id': nic['id']})
        self.wait_for(run, lambda: not identifiers.intersection(
            item['name'] for item in qmp(path, 'qom-list', {'path': '/machine/peripheral'})),
            12, 'отключения адаптеров CHR')
        for nic in devices:
            qmp(path, 'device_add', nic)
        with self.lock:
            for name in missing:
                if name.startswith('ether'):
                    self.carriers.pop((slot, int(name.removeprefix('ether'))), None)
            self.wake_carrier.set()

    @staticmethod
    def nic(name, network, mac, address, *, bus='pci.0'):
        nic = {'driver': 'virtio-net-pci', 'id': name, 'netdev': network, 'mac': mac,
               'bus': bus, 'addr': f'0x{address:x}', 'romfile': ''}
        # A single-vCPU CHR can run out of MSI-X vectors with many virtio NICs on the PCI bridges.
        if bus != 'pci.0':
            nic['vectors'] = 0
        return nic

    @staticmethod
    def device_arg(device):
        return ','.join([device['driver'], *(f'{name}={value}' for name, value in device.items() if name != 'driver')])

    def wait_for(self, run, predicate, timeout, description):
        deadline = time.monotonic() + timeout
        while not run.cancelled.is_set() and time.monotonic() < deadline:
            if run.process.poll() is not None:
                raise RuntimeError(f'QEMU завершился с кодом {run.process.returncode}')
            if predicate():
                return
            run.cancelled.wait(0.5)
        raise RuntimeError(f'Не удалось дождаться {description}')

    def probe(self, port, protocol):
        bind = self.bind if self.bind and self.bind != '0.0.0.0' else '127.0.0.1'
        try:
            with socket.create_connection((bind, port), timeout=2) as conn:
                # A forwarding listener accepts TCP even before RouterOS is ready.
                if protocol == 'http':
                    conn.sendall(b'GET / HTTP/1.0\r\n\r\n')
                    return conn.recv(32).startswith(b'HTTP/')
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                with context.wrap_socket(conn, server_hostname='router') as tls:
                    tls.sendall(b'GET / HTTP/1.0\r\n\r\n')
                    return tls.recv(32).startswith(b'HTTP/')
        except OSError:
            return False

    def stop(self, slot=None):
        with self.lock:
            if slot is not None:
                self.lookup(slot)
            targets = self.runs.items() if slot is None else [(slot, self.runs.get(slot))]
            for key, run in targets:
                if run and run.configuration_busy and not self.closing.is_set():
                    if slot is not None:
                        raise RequestError('Дождитесь завершения транзакции RouterOS', 409)
                    continue
                if self.package_busy(key) and not self.closing.is_set():
                    if slot is not None:
                        raise RequestError('Дождитесь окончания установки пакетов', 409)
                    continue
                if run is None or self.status(key) in ('stopped', 'error', 'stopping'):
                    continue
                status = run.status
                run.status = 'stopping'
                run.cancelled.set()
                if status == 'running':
                    thread = threading.Thread(target=self.finish, args=(key, run, True), daemon=True)
                    thread.start()
                elif run.process and run.process.poll() is None:
                    run.process.terminate()
            self.wake_carrier.set()

    def finish(self, slot, run, powerdown=False):
        if run.console:
            run.console.close()
        process = run.process
        try:
            if run.pc:
                run.pc.close()
            if process and process.poll() is None and powerdown and run.kind in QEMU_CONSOLE:
                try:
                    qmp(self.path(slot, 'qmp'), 'system_powerdown')
                    process.wait(timeout=30 if run.kind == 'linux' else 4)
                except RUNTIME_ERRORS:
                    pass
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        finally:
            self.fabric.call(self.fabric.close_ports(slot))
            with self.lock:
                self.children.discard(process)
                run.process = None
                run.status = 'stopped' if run.cancelled.is_set() else 'error'
            self.wake_carrier.set()

    def close(self):
        self.closing.set()
        self.wake_carrier.set()
        self.stop()
        self.package_worker.shutdown(wait=True, cancel_futures=True)
        self.work.shutdown(wait=True)
        for process in list(self.children):
            try:
                process.wait(timeout=40)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for _ in range(100):
            with self.lock:
                if not self.children:
                    break
            time.sleep(0.05)
        self.carrier.join(timeout=5)
        self.monitor.join(timeout=5)
        self.probes.shutdown(wait=True, cancel_futures=True)
        self.fabric.close()
        self.chr.close()
        self.instance.close()


MCP_VERSIONS = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')
MCP_PATHS = ('/mcp', '/mcp/sse', '/mcp/messages')
MCP_ROUTER_VIEW = {'enum': list(ROUTER_VIEWS)}
MCP_ROUTER_PAGE = {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50},
                   'offset': {'type': 'integer', 'minimum': 0, 'maximum': 100000}}
MCP_CHR_PORT = {'id': {'type': 'integer'}, 'port': {'type': 'integer', 'minimum': 1, 'maximum': MAX_CHR_PORTS}}
MCP_LOG_TOPICS = ('interface', 'bridge', 'route', 'bgp', 'ospf', 'ldp', 'vpls', 'wireguard', 'dhcp', 'info', 'warning', 'error')
MCP_RADIUS_SCOPES = ('login', 'ppp')
MCP_FLEET_COMMAND = {'transactions': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'uniqueItems': True,
                   'items': {'type': 'string'}}, 'confirmed': {'type': 'boolean'}}
MCP_READ_TOOLS = {
    'lab_topology': ('Read the lab topology and current device and cable states.', {}),
    'lab_interfaces': ('Read the configured Ethernet ports and their lab connections.', {'id': {'type': 'integer'}}),
    'lab_routes': ('Read IPv4 interface addresses or routes on a running CHR using SSH diagnostics.',
                   {'id': {'type': 'integer'}, 'view': {'enum': ['addresses', 'routes']}}),
    'lab_log': ('Read the tail of the device process log and its current status.', {'id': {'type': 'integer'}}),
    'chr_inventory': ('List CHRs in the lab with their current state, selected image version and management readiness.',
                      {}),
    'chr_inspect': ('Read live data from a running RouterOS 7 CHR. Choose a view for system, interfaces, addressing, '
                    'bridging, routing protocols, MPLS and VPNs, DHCP or firewall counters.',
                    {'id': {'type': 'integer'}, 'view': {'enum': list(DIAGNOSTIC_COMMANDS)}}),
    'chr_catalog': ('List structured RouterOS views, comparison sections and supported configuration records.', {}),
    'chr_read': ('Read structured RouterOS data from a running lab CHR. Use limit and offset for paging.',
                 {'id': {'type': 'integer'}, 'view': MCP_ROUTER_VIEW, **MCP_ROUTER_PAGE}),
    'chr_read_fleet': ('Read the same structured RouterOS view from up to four lab CHRs. Errors are per CHR.',
                       {'ids': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'uniqueItems': True,
                                'items': {'type': 'integer'}},
                        'view': MCP_ROUTER_VIEW, **MCP_ROUTER_PAGE}),
    'chr_ping': ('Send three ICMP echo requests from a lab CHR to one literal IP address.',
                 {'id': {'type': 'integer'}, 'address': {'type': 'string'}}),
    'chr_traceroute': ('Trace the path from a lab CHR to one literal IP address, up to 12 hops.',
                       {'id': {'type': 'integer'}, 'address': {'type': 'string'}}),
    'chr_route_lookup': ('Find the most specific active IPv4 or IPv6 routes for an address in the selected routing table.',
                         {'id': {'type': 'integer'}, 'address': {'type': 'string'}, 'table': {'type': 'string'}}),
    'chr_port_traffic': ('Sample the live transmit and receive rates of one lab data port.', MCP_CHR_PORT),
    'chr_log_summary': ('Count recent RouterOS log entries by topics without returning free-form log messages.',
                        {'id': {'type': 'integer'}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50}}),
    'chr_log_entries': ('Read a page of recent RouterOS log events by topic. Messages are limited to network events.',
                        {'id': {'type': 'integer'}, 'topic': {'enum': ['', *MCP_LOG_TOPICS]}, **MCP_ROUTER_PAGE}),
    'chr_flow_summary': ('Summarize IPv4 connection tracking entries by protocol and TCP state without addresses.',
                         {'id': {'type': 'integer'}}),
    'chr_list_backups': ('List local disk backups for one CHR.', {'id': {'type': 'integer'}}),
    'chr_check_connection': ('Check SSH and REST on the management interfaces of a running lab CHR.',
                             {'id': {'type': 'integer'}}),
    'chr_fleet_versions': ('Compare lab CHR image versions with the latest stable versions in the cached catalog.', {}),
    'chr_version_changelog': ('Read the official MikroTik changelog for one RouterOS version in the catalog.',
                              {'version': {'type': 'string'}}),
    'chr_capture_settings': ('Save selected RouterOS configuration sections as a local comparison snapshot.',
                             {'id': {'type': 'integer'}, 'sections': {'type': 'array', 'minItems': 1, 'maxItems': 8,
                              'uniqueItems': True, 'items': {'enum': list(ROUTER_CONFIG_VIEWS)}}}),
    'chr_list_settings': ('List saved RouterOS comparison snapshots and their sections.', {}),
    'chr_compare_settings': ('Compare two saved RouterOS snapshots by configuration section and record order.',
                             {'before': {'type': 'string'}, 'after': {'type': 'string'}}),
    'chr_fleet_diff': ('Compare up to four saved CHR settings snapshots against one saved reference.',
                       {'reference': {'type': 'string'}, 'snapshots': {'type': 'array', 'minItems': 1, 'maxItems': 4,
                        'uniqueItems': True, 'items': {'type': 'string'}}}),
    'lab_capture_status': ('Read capture state and packet counts for a lab cable.', {'id': {'type': 'string'}}),
    'chr_transaction_status': ('Read the state of a RouterOS configuration transaction, including any rollback.',
                               {'transaction': {'type': 'string'}}),
    'lab_security_events': ('Read recent normalized CrowdSec notifications and Suricata alert metadata.',
                            {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50}}),
    'lab_security_summary': ('Group recent CrowdSec scenarios and Suricata signatures by event count.', {}),
    'lab_audit_log': ('Read recent MCP configuration operations and their results.', {}),
    'lab_list_archives': ('List saved lab archives and their folder names.', {}),
    'lab_preview_archive': ('Read an archive preview from the local catalog without restoring it.',
                            {'id': {'type': 'string'}, 'folder': {'type': 'string'}}),
    'lab_compare_archive': ('Compare saved and current topology metadata. Lists added, removed and changed devices '
                            'and cables without restoring the archive.',
                            {'id': {'type': 'string'}, 'folder': {'type': 'string'}}),
}
MCP_POWER_TOOLS = {
    'lab_power': ('Start stopped devices or stop running devices in this lab.',
                  {'ids': {'type': 'array', 'minItems': 1, 'maxItems': 64, 'items': {'type': 'integer'}},
                   'action': {'enum': ['start', 'stop']}}),
    'lab_link_state': ('Enable or disable an existing cable in this lab.',
                       {'id': {'type': 'string'}, 'enabled': {'type': 'boolean'}}),
    'lab_capture_control': ('Start or stop a packet capture on one lab cable. Returns metadata only.',
                            {'id': {'type': 'string'}, 'action': {'enum': ['start', 'stop']}}),
}
MCP_PORT_COMMENT = {'type': 'string', 'maxLength': 200}
MCP_CHR_WRITE_TOOLS = {
    'chr_read_port_comment': ('Read the current comment on a lab data port before preparing a change.', MCP_CHR_PORT),
    'chr_set_port_comment': ('Set a comment on a lab data port. Read the port comment first and pass its current value '
                             'as expected. If it changed meanwhile, read it again before retrying.',
                             {**MCP_CHR_PORT, 'expected': MCP_PORT_COMMENT, 'comment': MCP_PORT_COMMENT}),
    'chr_static_ipv4': ('Preview, add or remove a static IPv4 address on a lab data port. Pass dryRun=true to preview.',
                        {**MCP_CHR_PORT, 'address': {'type': 'string', 'description': 'IPv4 address with prefix length'},
                         'action': {'enum': ['add', 'remove']}, 'dryRun': {'type': 'boolean'}}),
    'chr_change_record': ('Preview, add or remove one typed RouterOS record. Get required fields from chr_catalog. '
                          'For remove, provide the current values to avoid deleting a changed record.',
                          {'id': {'type': 'integer'}, 'resource': {'enum': list(ROUTER_RECORDS)},
                           'values': {'type': 'object'}, 'action': {'enum': ['add', 'remove']},
                           'dryRun': {'type': 'boolean'}}),
    'chr_plan_changes': ('Preview up to eight additions, updates or removals on one CHR. '
                         'Get reversible record types from chr_catalog. For update supply expected and desired values.',
                         {'id': {'type': 'integer'}, 'steps': {'type': 'array', 'minItems': 1, 'maxItems': 8,
                          'items': {'type': 'object', 'properties': {'resource': {'enum': [*ROUTER_RECORDS, 'port-comment']},
                                    'action': {'enum': ['add', 'update', 'remove']}, 'values': {'type': 'object'},
                                    'expected': {'type': 'object'}}, 'required': ['resource', 'values'],
                                    'additionalProperties': False}}}),
    'chr_apply_changes': ('Apply a previously previewed transaction after the user confirms. '
                          'Completed changes are reversed on error where confirmed by RouterOS.',
                          {'transaction': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_rollback_changes': ('Undo confirmed additions, updates and removals from an applied transaction.',
                             {'transaction': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_apply_fleet': ('Apply up to four approved plans on distinct lab CHRs. Compensate earlier changes if a plan fails.',
                       MCP_FLEET_COMMAND),
    'chr_rollback_fleet': ('Roll back up to four applied plans on distinct lab CHRs in reverse order.', MCP_FLEET_COMMAND),
    'chr_certificate': ('Issue a local self-signed CA or change its trust for RADIUS and IPsec. Managed names start with mcp-.',
                        {'id': {'type': 'integer'}, 'name': {'type': 'string'},
                         'action': {'enum': ['issue', 'trust', 'untrust']}, 'confirmed': {'type': 'boolean'}}),
    'chr_radius_client': ('Add a disabled RADIUS client, enable it, disable it or remove a disabled client. The shared secret is used only for add.',
                          {'id': {'type': 'integer'}, 'address': {'type': 'string'}, 'service': {'enum': list(MCP_RADIUS_SCOPES)},
                           'action': {'enum': ['add', 'enable', 'disable', 'remove']}, 'secret': {'type': 'string', 'writeOnly': True},
                           'confirmed': {'type': 'boolean'}}),
    'chr_aaa_radius': ('Set RADIUS authentication for RouterOS login or PPP after checking the expected current state.',
                       {'id': {'type': 'integer'}, 'scope': {'enum': list(MCP_RADIUS_SCOPES)}, 'expected': {'type': 'boolean'},
                        'enabled': {'type': 'boolean'}, 'confirmed': {'type': 'boolean'}}),
    'chr_finalize_changes': ('Close an applied transaction and keep the configuration as it stands.',
                             {'transaction': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_wireguard_state': ('Preview or set the operational enable/disable flag of a WireGuard interface or peer. '
                            'Pass an empty publicKey to select the interface and the public key to select a peer.',
                            {'id': {'type': 'integer'}, 'interface': {'type': 'string'}, 'publicKey': {'type': 'string'},
                             'expectedDisabled': {'type': 'boolean'}, 'disabled': {'type': 'boolean'},
                             'dryRun': {'type': 'boolean'}}),
    'chr_ppp_account_state': ('Preview or set the enabled state of an existing PPP account. No credentials are returned.',
                              {'id': {'type': 'integer'}, 'name': {'type': 'string'},
                               'expectedDisabled': {'type': 'boolean'}, 'disabled': {'type': 'boolean'},
                               'dryRun': {'type': 'boolean'}}),
}
MCP_ARCHIVE_TOOLS = {
    'lab_save_archive': ('Save a complete local archive while the lab devices are stopped.',
                         {'name': {'type': 'string'}, 'folder': {'type': 'string'}}),
    'lab_restore_archive': ('Restore a selected local archive while the lab devices are stopped. '
                            'Preview first. This operation replaces the topology and device disks. '
                            'Require user confirmation before passing confirmed=true. It saves the previous state.',
                            {'id': {'type': 'string'}, 'folder': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_save_backup': ('Save a local backup of the disk of one stopped, initialized CHR.',
                        {'id': {'type': 'integer'}, 'name': {'type': 'string'}}),
    'chr_restore_backup': ('Restore a confirmed disk backup of the same stopped CHR. Saves the previous disk first.',
                           {'id': {'type': 'integer'}, 'backup': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
}
MCP_FLAGS = ('enabled', 'legacy', 'power', 'links', 'chrWrite', 'archives')
MCP_BEARER = re.compile(r'[A-Za-z0-9._~+/=-]{1,2048}')
MCP_MAX_PROBE_RESPONSE = 256 * 1024
MCP_ALERT_LIMIT = 500
MCP_AUDIT_LIMIT = 200
MCP_SETTINGS_LIMIT = 16
MCP_TRANSACTION_LIMIT = 24
MCP_PLAN_TTL = 900
MCP_TRANSACTION_ERRORS = (*RUNTIME_ERRORS, HTTPException)


class McpError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def router_record_values(resource, values):
    if not isinstance(resource, str) or resource not in ROUTER_RECORDS:
        raise RequestError('Выберите известный тип записи RouterOS')
    _, keys, fields = ROUTER_RECORDS[resource]
    if not isinstance(values, dict) or set(values) != set(keys + fields):
        raise RequestError('Поля записи должны совпадать с описанием chr_catalog')
    numeric = {'port': (1, MAX_CHR_PORTS), 'vlan-id': (1, 4094), 'pvid': (1, 4094),
               'distance': (1, 255), 'vrid': (1, 255), 'priority': (1, 254),
               'listen-port': (1, 65535), 'endpoint-port': (0, 65535), 'mtu': (576, 65535)}
    for key, value in values.items():
        if key in numeric:
            low, high = numeric[key]
            if type(value) is not int or not low <= value <= high:
                raise RequestError(f'Некорректное значение поля {key}')
        elif key in ('fib', 'advertise', 'nat-traversal', 'passive', 'disabled', 'tunnel'):
            if type(value) is not bool:
                raise RequestError(f'Некорректное значение поля {key}')
        elif key == 'endpoint-address' and value == '':
            continue
        elif not isinstance(value, str) or not 1 <= len(value) <= 253 or not value.isprintable():
            raise RequestError(f'Некорректное значение поля {key}')
    values = values.copy()
    names = ('bridge', 'name', 'routing-table', 'address-pool', 'interface', 'peer', 'profile', 'list',
             'proposal', 'certificate', 'remote-certificate', 'default-profile', 'service-name')
    if resource not in ('dns-a', 'dns-aaaa', 'dns-cname'):
        for field in values.keys() & set(names):
            if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', values[field])
                    or values[field].casefold() == 'lab-mgmt'
                    or resource == 'routing-table' and values[field].casefold() == 'main'
                    or field == 'name' and resource in ('ipsec-profile', 'ipsec-proposal', 'ppp-profile')
                    and values[field].casefold() in ('default', 'default-encryption')):
                raise RequestError('Некорректное имя объекта RouterOS')
    try:
        if resource == 'bridge' and values['protocol-mode'] not in ('rstp', 'stp', 'mstp', 'none'):
            raise ValueError()
        if resource == 'static-route':
            prefix = ipaddress.IPv4Network(values['dst-address'])
            if prefix.overlaps(MANAGEMENT_SUBNET) and prefix.prefixlen >= MANAGEMENT_SUBNET.prefixlen:
                raise ValueError()
            values.update({'dst-address': str(prefix), 'gateway': router_data_address(values['gateway'])})
        if resource == 'ipv6-address':
            address = ipaddress.IPv6Interface(values['address'])
            if '/' not in values['address']:
                raise ValueError()
            router_ipv6_address(address.ip)
            values['address'] = str(address)
        if resource == 'ipv6-static-route':
            values.update({'dst-address': str(ipaddress.IPv6Network(values['dst-address'])),
                           'gateway': router_ipv6_address(values['gateway'])})
        if resource in ('dns-a', 'dns-aaaa', 'dns-cname'):
            if values['type'] != resource[4:].upper():
                raise ValueError()
            values['name'] = router_dns_name(values['name'])
            if resource == 'dns-a':
                values['address'] = router_data_address(values['address'])
            elif resource == 'dns-aaaa':
                values['address'] = router_ipv6_address(values['address'])
            else:
                values['cname'] = router_dns_name(values['cname'])
        if resource == 'dhcp-pool':
            first, _, last = values['ranges'].partition('-')
            start, end = map(ipaddress.IPv4Address, (first, last))
            if start > end or start <= MANAGEMENT_SUBNET.broadcast_address and end >= MANAGEMENT_SUBNET.network_address:
                raise ValueError()
            values['ranges'] = f'{router_data_address(start)}-{router_data_address(end)}'
        if resource == 'dhcp-network':
            prefix = ipaddress.IPv4Network(values['address'])
            gateway = router_data_address(values['gateway'])
            if prefix.overlaps(MANAGEMENT_SUBNET) or ipaddress.IPv4Address(gateway) not in prefix:
                raise ValueError()
            values.update(address=str(prefix), gateway=gateway, **{'dns-server': router_data_address(values['dns-server'])})
        if resource == 'ntp-server':
            values['address'] = router_data_address(values['address'])
        if resource == 'simple-queue':
            target = ipaddress.IPv4Network(values['target'])
            rates = values['max-limit'].split('/')
            if (target.overlaps(MANAGEMENT_SUBNET) or not target.prefixlen or target.network_address.is_multicast
                    or len(rates) != 2 or any(not re.fullmatch(r'[1-9][0-9]{0,9}', rate) for rate in rates)):
                raise ValueError()
            values['target'] = str(target)
        if resource == 'firewall-address':
            values['address'] = router_data_address(values['address'])
        if resource == 'logging-memory-rule':
            topics = values['topics'].split(',')
            if (not 1 <= len(topics) <= 2 or len(set(topics)) != len(topics) or any(t not in MCP_LOG_TOPICS for t in topics)
                    or values['action'] != 'memory' or not re.fullmatch(r'mcp-[A-Za-z0-9-]{1,30}', values['prefix'])):
                raise ValueError()
        if resource == 'wireguard-address':
            address = ipaddress.IPv4Interface(values['address'])
            if '/' not in values['address'] or address.network.overlaps(MANAGEMENT_SUBNET):
                raise ValueError()
            router_data_address(address.ip)
            values['address'] = str(address)
        if resource == 'wireguard-peer':
            check_wireguard_public_key(values['public-key'])
            if bool(values['endpoint-address']) != bool(values['endpoint-port']):
                raise ValueError()
            if values['endpoint-address']:
                try:
                    endpoint = ipaddress.ip_address(values['endpoint-address'])
                except ValueError:
                    values['endpoint-address'] = router_dns_name(values['endpoint-address'])
                else:
                    values['endpoint-address'] = (router_data_address(endpoint) if endpoint.version == 4
                                                  else router_ipv6_address(endpoint))
            prefixes = values['allowed-address'].split(',')
            if not 1 <= len(prefixes) <= 16:
                raise ValueError()
            networks = [ipaddress.ip_network(prefix.strip()) for prefix in prefixes]
            if len(set(networks)) != len(networks):
                raise ValueError()
            values['allowed-address'] = ','.join(map(str, networks))
            keepalive = values['persistent-keepalive']
            if not re.fullmatch(r'[0-9]{1,5}s', keepalive) or int(keepalive[:-1]) > 65535:
                raise ValueError()
            values['persistent-keepalive'] = f'{int(keepalive[:-1])}s'
        if resource.startswith(('ipsec-', 'ppp')):
            vpn_record_values(resource, values)
    except ValueError as exc:
        raise RequestError('Проверьте параметры записи и подсеть управления CHR') from exc
    return values


def vpn_record_values(resource, values):
    choices = {
        'ipsec-profile': {'enc-algorithm': ('aes-128', 'aes-256'), 'hash-algorithm': ('sha256', 'sha384', 'sha512'),
                          'dh-group': ('modp2048', 'modp3072', 'ecp256', 'ecp384')},
        'ipsec-proposal': {'auth-algorithms': ('sha256', 'sha512', 'null'),
                           'enc-algorithms': ('aes-128-cbc', 'aes-256-cbc', 'aes-128-gcm', 'aes-256-gcm'),
                           'pfs-group': ('none', 'modp2048', 'modp3072', 'ecp256', 'ecp384')},
        'ipsec-peer': {'exchange-mode': ('ike2',)},
        'ipsec-identity': {'auth-method': ('digital-signature',), 'match-by': ('certificate',),
                           'generate-policy': ('no',)},
        'ipsec-policy': {'action': ('encrypt',), 'tunnel': (True,)},
        'ppp-profile': {'use-encryption': ('default', 'yes', 'required'), 'only-one': ('default', 'yes', 'no')},
        'pppoe-server': {'authentication': ('chap', 'mschap2', 'chap,mschap2')},
    }
    if any(values[field] not in allowed for field, allowed in choices[resource].items()):
        raise ValueError()
    if resource == 'ipsec-proposal':
        if not re.fullmatch(r'[1-9][0-9]{0,2}[mh]', values['lifetime']):
            raise ValueError()
        if values['enc-algorithms'].endswith('-gcm') != (values['auth-algorithms'] == 'null'):
            raise ValueError()
    if resource == 'ipsec-identity' and 'none' in (values['certificate'], values['remote-certificate']):
        raise ValueError()
    if resource in ('ipsec-peer', 'ppp-profile'):
        values['local-address'] = router_data_address(values['local-address'])
    if resource in ('ipsec-peer', 'ipsec-policy'):
        fields = ('address',) if resource == 'ipsec-peer' else ('src-address', 'dst-address')
        for field in fields:
            network = ipaddress.IPv4Network(values[field])
            if network.overlaps(MANAGEMENT_SUBNET) or network.network_address.is_multicast or not network.prefixlen:
                raise ValueError()
            values[field] = str(network)
    if resource == 'ppp-profile':
        remote = values['remote-address']
        try:
            addr = ipaddress.IPv4Address(remote)
        except ValueError:
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', remote) or re.fullmatch(r'[0-9.]+', remote):
                raise ValueError() from None
        else:
            values['remote-address'] = router_data_address(addr)


def check_wireguard_public_key(value):
    if not isinstance(value, str) or len(value) != 44:
        raise ValueError()
    public = base64.b64decode(value, validate=True)
    if len(public) != 32 or base64.b64encode(public).decode('ascii') != value:
        raise ValueError()


def port_comment_change(expected, desired):
    if not all(isinstance(text, str) and len(text) <= 200 and (not text or text.isprintable())
               for text in (expected, desired)):
        raise RequestError('Комментарий должен содержать до 200 печатных символов')
    return expected, desired


def router_data_address(value):
    address = ipaddress.IPv4Address(value)
    if address in MANAGEMENT_SUBNET or address.is_loopback or address.is_multicast or address.is_unspecified:
        raise ValueError()
    return str(address)


def router_ipv6_address(value):
    address = ipaddress.IPv6Address(value)
    if address.is_loopback or address.is_multicast or address.is_unspecified or address.scope_id is not None:
        raise ValueError()
    return str(address)


def router_dns_name(value):
    if any(not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label)
           for label in value.split('.')):
        raise ValueError()
    return value.lower()


def normalized_security_event(event):
    if not isinstance(event, dict):
        raise RequestError('Ожидается объект события')
    if event.get('event_type') == 'alert':
        data = event.get('alert')
        signature = data.get('signature_id') if isinstance(data, dict) else None
        if type(signature) is not int or not 0 < signature < 2**32:
            raise RequestError('Некорректный ID сигнатуры Suricata')
        result = {'source': 'suricata', 'signatureId': signature}
        severity = data.get('severity')
        if type(severity) is int and 0 <= severity <= 255:
            result['severity'] = severity
        addresses = (('sourceIp', event.get('src_ip')), ('destinationIp', event.get('dest_ip')))
        stamp = event.get('timestamp')
    else:
        scenario = event.get('scenario')
        if not isinstance(scenario, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:@-]{0,127}', scenario):
            raise RequestError('Ожидается событие Suricata EVE или CrowdSec')
        result = {'source': 'crowdsec', 'scenario': scenario}
        if type(event.get('id')) is int and 0 <= event['id'] < 2**63:
            result['alertId'] = event['id']
        source = event.get('source')
        addresses = (('sourceIp', source.get('ip') or source.get('value') if isinstance(source, dict) else None),)
        stamp = event.get('start_at') or event.get('created_at')
    for key, raw in addresses:
        if isinstance(raw, str):
            try:
                result[key] = str(ipaddress.ip_address(raw))
            except ValueError:
                pass
    if isinstance(stamp, str) and len(stamp) <= 48:
        try:
            timestamp = datetime.fromisoformat(stamp)
            if timestamp.tzinfo is not None:
                result['timestamp'] = timestamp.astimezone(timezone.utc).isoformat()
        except ValueError:
            pass
    return result


def read_mcp_history(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return []
    if not isinstance(data, list) or any(not isinstance(item, dict) for item in data):
        raise ValueError('Некорректный формат журнала MCP')
    return data


class RouterTransactions:
    def __init__(self, lab):
        self.lab = lab
        self.path = lab.state / 'mcp-transactions.json'
        self.lock = threading.RLock()
        self.active = set()

    def save(self, plan):
        with self.lock:
            history = [item for item in read_mcp_history(self.path) if item['transaction'] != plan['transaction']]
            if len(history) >= MCP_TRANSACTION_LIMIT:
                # Keep the operational record of any unverified or interrupted change.
                for index in reversed(range(len(history))):
                    if history[index]['state'] not in ('applying', 'rolling_back', 'needs_review', 'applied'):
                        del history[index]
                        break
                else:
                    raise RequestError('Журнал транзакций заполнен активными записями', 409)
            write_json(self.path, [plan, *history])

    def get(self, identifier):
        with self.lock:
            for item in read_mcp_history(self.path):
                if item['transaction'] == identifier:
                    return item
        raise RequestError('Транзакция не найдена', 404)

    def status(self, identifier):
        with self.lock:
            plan = self.get(identifier)
            result = {key: value for key, value in plan.items() if key != 'instance'}
            if plan['state'] in ('applying', 'rolling_back') and identifier not in self.active:
                result.update(state='needs_review', detail='Работа с транзакцией была прервана')
            elif plan['state'] == 'planned' and plan['expires'] <= time.time():
                result['state'] = 'expired'
            return result

    def prepare(self, slot, submitted):
        if not isinstance(submitted, list) or not 1 <= len(submitted) <= 8:
            raise RequestError('Укажите от одного до восьми изменений')
        steps, seen = [], set()
        for item in submitted:
            if not isinstance(item, dict) or not {'resource', 'values'} <= item.keys():
                raise RequestError('Каждый шаг должен содержать resource и values')
            resource = item['resource']
            action = item.get('action', 'add')
            if (action not in ('add', 'update', 'remove') or set(item) - {'resource', 'values', 'expected', 'action'}
                    or ('expected' in item) != (action == 'update')):
                raise RequestError('Укажите действие и исходные значения для update')
            step = {'resource': resource, 'action': action}
            if resource == 'port-comment':
                values = item['values']
                if (action != 'add' or not isinstance(values, dict) or set(values) != {'port', 'expected', 'comment'}
                        or type(values['port']) is not int):
                    raise RequestError('Укажите порт, прежний и новый комментарии')
                port_comment_change(values['expected'], values['comment'])
                identity = ('port-comment', values['port'])
            else:
                values = router_record_values(resource, item['values'])
                path, keys, _ = ROUTER_RECORDS[resource]
                identity = (path, tuple(values[key] for key in keys))
                if action == 'update':
                    if resource not in ROUTER_UPDATE_RECORDS:
                        raise RequestError('Обратимое изменение этой записи недоступно')
                    original = router_record_values(resource, item['expected'])
                    if any(original[key] != values[key] for key in keys):
                        raise RequestError('Ключ записи при изменении должен совпадать')
                    step['expected'] = original
                if action == 'remove' and resource not in ROUTER_RECREATE_FIELDS:
                    raise RequestError('Восстановление этого типа записи после удаления недоступно')
            if identity in seen:
                raise RequestError('В плане повторяется одна запись RouterOS')
            seen.add(identity)
            steps.append({**step, 'values': values})
        with self.lab.lock:
            self.lab.lookup(slot)
            run = self.lab.runs.get(slot)
            if not run:
                raise RequestError('Сначала запустите CHR', 409)
        plan = {'transaction': secrets.token_hex(12), 'id': slot, 'instance': run.instance_id,
                'state': 'planned', 'expires': int(time.time()) + MCP_PLAN_TTL,
                'steps': steps, 'receipts': []}

        def preview(router, macs):
            for step in steps:
                data = self.preview_step(router, macs, step)
                if data.get('conflict'):
                    raise RequestError('Одна из записей не совпадает с планом или её нельзя восстановить', 409)
                step['preview'] = data
            return {}

        self.with_router(plan, preview)
        self.save(plan)
        return self.status(plan['transaction'])

    def with_router(self, plan, callback, *, exclusive=False):
        slot = plan['id']
        with self.lab.lock:
            node = self.lab.lookup(slot)
            if node.get('kind', 'router') != 'router':
                raise RequestError('Операция доступна только для CHR', 404)
            ports = {values['port'] for step in plan['steps']
                     for values in (step['values'], step.get('expected', {})) if 'port' in values}
            if not ports <= set(node['ports']):
                raise RequestError('Выберите порт данных CHR', 404)
            macs = {port: self.lab.data_mac(node, port) for port in ports}
        return self.lab.router_rest_operation(slot, lambda router, _: callback(router, macs),
                                              instance_id=plan['instance'], exclusive=exclusive)

    @staticmethod
    def change(router, macs, step, action, dry_run, **checks):
        resource, values = step['resource'], step['values']
        mac = macs.get(values.get('port'))
        if resource != 'port-comment':
            return router.change_record(resource, action, values, dry_run, mac, **checks)
        expected, desired = values['expected'], values['comment']
        if action == 'remove':
            expected, desired = desired, expected
        if dry_run:
            data = router.port_comment(mac, expected_id=checks.get('expected_id'))
            if data.get('conflict') or data['comment'] not in (expected, desired):
                return {**data, 'conflict': True}
            return {**data, 'wouldChange': data['comment'] != desired}
        return router.port_comment(mac, (expected, desired), checks.get('expected_id'))

    def preview_step(self, router, macs, step):
        action = step.get('action', 'add')
        if action == 'add':
            return self.change(router, macs, step, 'add', True)
        resource, values = step['resource'], step['values']
        recreate = action == 'remove'
        original = values if recreate else step['expected']
        mac = macs.get(original.get('port'))
        current = router.transaction_record(resource, original, mac, recreate=recreate)
        _, _, _, expected = router.resource_target(resource, original, mac)
        if (not current or current.get('conflict') or not router.record_matches(resource, current['values'], expected)
                or recreate and router.record_referenced(resource, expected)):
            return {'conflict': True}
        return {'before': current, 'wouldChange': recreate or values != original}

    def apply_step(self, router, macs, step):
        action = step.get('action', 'add')
        if action == 'add':
            return self.change(router, macs, step, 'add', False, expect_absent=True)
        values = step['values']
        result = router.apply_existing_record(step['resource'], action, step['preview']['before'],
                                              values, macs.get(values.get('port')))
        return {**result, 'changed': not result.get('conflict')}

    def undo_step(self, router, macs, step, receipt, dry_run):
        action = step.get('action', 'add')
        if action == 'add':
            return not self.change(router, macs, step, 'remove', dry_run,
                                   expected_id=receipt['recordId']).get('conflict')
        values = step['values']
        return router.undo_existing_record(step['resource'], action, values, receipt,
                                           macs.get(values.get('port')), dry_run)

    def apply_plan(self, plan, router, macs):
        for step in plan['steps']:
            if self.preview_step(router, macs, step) != step['preview']:
                plan.update(state='stale', detail='Настройки изменились после предпросмотра')
                self.save(plan)
                return {}
        plan['state'] = 'applying'
        self.save(plan)
        for index, step in enumerate(plan['steps']):
            if not step['preview']['wouldChange']:
                continue
            plan['pendingStep'] = index
            self.save(plan)
            try:
                data = self.apply_step(router, macs, step)
                if data.get('conflict'):
                    plan.pop('pendingStep')
                    break
            except MCP_TRANSACTION_ERRORS:
                # If the network lost the acknowledgement, only a confirmed absence is safe to assume.
                try:
                    if self.preview_step(router, macs, step) == step['preview']:
                        plan.pop('pendingStep')
                except MCP_TRANSACTION_ERRORS:
                    pass
                break
            if data['changed']:
                record = ({'recordId': data['recordId']} if step.get('action', 'add') == 'add'
                          else {'before': data['before'], 'after': data['after']})
                plan['receipts'].append({'step': index, **record, 'undone': False})
            plan.pop('pendingStep')
            self.save(plan)
        else:
            plan['state'] = 'applied'
            self.save(plan)
            return {}
        plan['detail'] = 'Применить все шаги не удалось'
        self.undo(plan, router, macs)
        return {}

    def rollback_plan(self, plan, router, macs):
        for receipt in reversed(plan['receipts']):
            if not receipt['undone']:
                step = plan['steps'][receipt['step']]
                if not self.undo_step(router, macs, step, receipt, True):
                    raise RequestError('Одна из записей изменилась после применения', 409)
        self.undo(plan, router, macs)
        return {}

    def undo(self, plan, router, macs):
        plan['state'] = 'rolling_back'
        self.save(plan)
        for receipt in reversed(plan['receipts']):
            if receipt['undone']:
                continue
            step = plan['steps'][receipt['step']]
            try:
                receipt['undone'] = self.undo_step(router, macs, step, receipt, False)
            except MCP_TRANSACTION_ERRORS:
                receipt['undone'] = False
            self.save(plan)
        complete = 'pendingStep' not in plan and all(receipt['undone'] for receipt in plan['receipts'])
        plan['state'] = 'rolled_back' if complete else 'needs_review'
        self.save(plan)

    def execute(self, identifier, confirmed, *, rollback):
        if not isinstance(identifier, str) or confirmed is not True:
            raise RequestError('Подтвердите выполнение выбранной транзакции')
        with self.lock:
            if identifier in self.active:
                raise RequestError('Транзакция уже выполняется', 409)
            plan = self.get(identifier)
            state = self.status(identifier)['state']
            expected, finished = ('applied', 'rolled_back') if rollback else ('planned', 'applied')
            if state == finished:
                return self.status(identifier)
            if state != expected:
                raise RequestError('Операция недоступна на текущем этапе транзакции', 409)
            self.active.add(identifier)
        try:
            operation = self.rollback_plan if rollback else self.apply_plan
            self.with_router(plan, lambda router, macs: operation(plan, router, macs), exclusive=True)
        finally:
            with self.lock:
                self.active.discard(identifier)
        return self.status(identifier)

    def execute_fleet(self, identifiers, confirmed, *, rollback):
        if (confirmed is not True or not isinstance(identifiers, list) or not 1 <= len(identifiers) <= 4
                or any(not isinstance(key, str) for key in identifiers) or len(set(identifiers)) != len(identifiers)):
            raise RequestError('Подтвердите пакет из одной–четырёх разных транзакций')
        with self.lock:
            plans = [self.status(key) for key in identifiers]
            if len({plan['id'] for plan in plans}) != len(plans) or self.active.intersection(identifiers):
                raise RequestError('Нужны разные CHR без выполняющихся транзакций', 409)
            expected, finished = ('applied', 'rolled_back') if rollback else ('planned', 'applied')
            states = {plan['state'] for plan in plans}
            if states == {finished}:
                return {'state': finished, 'transactions': plans}
            if states != {expected} and not (rollback and states <= {expected, finished}):
                raise RequestError('Транзакции пакета находятся в несовместимых состояниях', 409)

            def execute_one(key, undo):
                try:
                    return self.execute(key, True, rollback=undo)['state']
                except RequestError as error:
                    return {'error': str(error), 'state': self.status(key)['state']}

            results, completed = [], []
            ordered = list(reversed(identifiers)) if rollback else identifiers
            for key in ordered:
                outcome = execute_one(key, rollback)
                if outcome == finished:
                    completed.append(key)
                    continue
                results.append({'transaction': key, 'outcome': outcome})
                if not rollback:
                    for applied in reversed(completed):
                        compensation = execute_one(applied, True)
                        if compensation != 'rolled_back':
                            results.append({'transaction': applied, 'outcome': compensation})
                    break
            plans = [self.status(key) for key in identifiers]
            states = {plan['state'] for plan in plans}
            if states == {finished}:
                state = finished
            elif not rollback and states <= {'planned', 'stale', 'rolled_back'}:
                state = 'rolled_back'
            else:
                state = 'needs_review'
            return {'state': state, 'transactions': plans, 'failures': results}

    def finalize(self, identifier, confirmed):
        if not isinstance(identifier, str) or confirmed is not True:
            raise RequestError('Подтвердите завершение выбранной транзакции')
        with self.lock:
            if identifier in self.active:
                raise RequestError('Транзакция уже выполняется', 409)
            plan = self.get(identifier)
            if plan['state'] == 'applied':
                plan['state'] = 'finalized'
                self.save(plan)
            elif plan['state'] != 'finalized':
                raise RequestError('Эту транзакцию нельзя завершить', 409)
            return self.status(identifier)


def rpc_reply(identifier, **response):
    return {'jsonrpc': '2.0', 'id': identifier, **response}


def rpc_error(identifier, code, message):
    return rpc_reply(identifier, error={'code': code, 'message': message})


def event_bytes(name, data):
    return f'event: {name}\ndata: {data}\n\n'.encode()


def same_origin(handler):
    if handler.headers.get('Sec-Fetch-Site') == 'cross-site':
        return False
    origin = handler.headers.get('Origin')
    if origin is None:
        return True
    try:
        url = urlsplit(origin)
        host = urlsplit('//' + handler.headers.get('Host', ''))
        default = 443 if url.scheme == 'https' else 80
        return (url.scheme in ('http', 'https') and url.hostname and url.username is None
                and not (url.path or url.query or url.fragment) and host.username is None
                and url.hostname == host.hostname and (url.port or default) == (host.port or default))
    except ValueError:
        return False


def read_rpc_response(response):
    media_type = response.headers.get_content_type()
    if media_type == 'application/json':
        body = response.read(MCP_MAX_PROBE_RESPONSE + 1)
        if len(body) <= MCP_MAX_PROBE_RESPONSE:
            return json.loads(body)
    if media_type == 'text/event-stream':
        left = MCP_MAX_PROBE_RESPONSE
        data = []
        while left > 0:
            line = response.readline(left + 1)
            left -= len(line)
            if not line or left < 0:
                break
            if line.startswith(b'data:'):
                data.append(line[5:].strip())
            if data and not line.strip():
                message = json.loads(b'\n'.join(data))
                if isinstance(message, dict) and 'id' in message:
                    return message
                data.clear()
    raise McpError('Сервер не вернул ответ MCP в формате JSON или SSE.', 502)


def probe_connection(host, port, token):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
               'Authorization': f'Bearer {token}'}

    def request(method, params=None, identifier=None):
        message = {'jsonrpc': '2.0', 'method': method}
        if identifier is not None:
            message['id'] = identifier
        if params is not None:
            message['params'] = params
        conn = HTTPConnection(host, port, timeout=4)
        try:
            conn.request('POST', '/mcp', json.dumps(message), headers)
            with conn.getresponse() as response:
                if not 200 <= response.status < 300:
                    raise McpError(f'Ответ MCP: HTTP {response.status}', 502)
                if identifier is None:
                    return None
                session = response.getheader('Mcp-Session-Id')
                if session and session.isascii() and len(session) <= 256:
                    headers['Mcp-Session-Id'] = session
                payload = read_rpc_response(response)
                if (not isinstance(payload, dict) or payload.get('jsonrpc') != '2.0'
                        or payload.get('id') != identifier or not isinstance(payload.get('result'), dict)):
                    raise McpError('Сервер отклонил запрос MCP или вернул неверный ответ.', 502)
                return payload['result']
        finally:
            conn.close()

    try:
        ready = request('initialize', {'protocolVersion': MCP_VERSIONS[0], 'capabilities': {},
                                       'clientInfo': {'name': 'MikroTik Lab connection check', 'version': '1'}}, 1)
        version = ready.get('protocolVersion')
        if version not in MCP_VERSIONS:
            raise McpError('Сервер использует неподдерживаемую версию протокола MCP.', 502)
        headers['MCP-Protocol-Version'] = version
        request('notifications/initialized')
        tools = request('tools/list', identifier=2).get('tools')
        if not isinstance(tools, list) or not all(isinstance(item, dict) and isinstance(item.get('name'), str) for item in tools):
            raise McpError('Сервер не вернул список инструментов MCP.', 502)
        info = ready.get('serverInfo')
        name = info.get('name') if isinstance(info, dict) else None
        return {'protocol': version, 'server': name[:100] if isinstance(name, str) else '',
                'count': len(tools), 'labTools': 'lab_topology' in {item['name'] for item in tools}}
    except (OSError, HTTPException, ValueError) as exc:
        raise McpError('Ошибка соединения с MCP. Проверьте адрес и состояние сервера.', 502) from exc


class McpService:
    def __init__(self, lab):
        self.lab = lab
        self.path = lab.state / 'mcp.json'
        self.settings = {key: False for key in MCP_FLAGS}
        self.settings['token_hash'] = ''
        if self.path.is_file():
            saved = json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(saved, dict):
                for key, default in self.settings.items():
                    if type(saved.get(key)) is type(default):
                        self.settings[key] = saved[key]
        self.lock = threading.RLock()
        self.sessions = {}
        self.probe_tokens = set()
        self.recent = deque(maxlen=20)
        self.alert_path = lab.state / 'security-events.json'
        self.audit_path = lab.state / 'mcp-audit.json'
        self.settings_path = lab.state / 'mcp-settings-snapshots.json'
        self.transactions = RouterTransactions(lab)

    def authorize_alert_ingest(self, handler):
        configured = os.environ.get('LAB_ALERTS_TOKEN', '')
        if len(configured) < 32 or not MCP_BEARER.fullmatch(configured):
            raise RequestError('Приём внешних событий выключен', 404)
        if not same_origin(handler):
            raise RequestError('Запрос с другого сайта отклонён', 403)
        scheme, _, token = handler.headers.get('Authorization', '').partition(' ')
        if scheme.casefold() != 'bearer' or not MCP_BEARER.fullmatch(token) or not hmac.compare_digest(token, configured):
            raise RequestError('Требуется токен приёма событий', 401)

    def audit_change(self, name, args, data=None):
        if (name not in MCP_POWER_TOOLS and name not in MCP_ARCHIVE_TOOLS and name not in MCP_CHR_WRITE_TOOLS
                or name == 'chr_read_port_comment' or args.get('dryRun') is True):
            return
        failed = (data is None or data.get('state') in ('stale', 'needs_review')
                  or name in ('chr_apply_changes', 'chr_apply_fleet') and data.get('state') == 'rolled_back')
        outcome = 'failed' if failed else 'unchanged' if data.get('changed') is False else 'completed'
        event = {'at': datetime.now(timezone.utc).isoformat(), 'tool': name, 'outcome': outcome}
        if type(args.get('id')) is int:
            event['deviceId'] = args['id']
        if type(args.get('port')) is int:
            event['port'] = args['port']
        try:
            with self.lock:
                previous = read_mcp_history(self.audit_path)
                write_json(self.audit_path, [event, *previous[:MCP_AUDIT_LIMIT - 1]])
        except (OSError, ValueError):
            print(f'MCP: could not record audit result for {name}', flush=True)

    def ingest_alerts(self, data):
        batch = data if isinstance(data, list) else [data]
        if not 1 <= len(batch) <= 50:
            raise RequestError('Пакет должен содержать от 1 до 50 событий')
        normalized = [normalized_security_event(event) for event in batch]
        with self.lock:
            history = read_mcp_history(self.alert_path)
            keys = {json.dumps({key: value for key, value in item.items() if key != 'receivedAt'}, sort_keys=True)
                    for item in history}
            new = []
            now = datetime.now(timezone.utc).isoformat()
            for event in normalized:
                key = json.dumps(event, sort_keys=True)
                if key not in keys:
                    new.append({**event, 'receivedAt': now})
                    keys.add(key)
            if new:
                write_json(self.alert_path, (list(reversed(new)) + history)[:MCP_ALERT_LIMIT])
            return {'accepted': len(new), 'duplicates': len(batch) - len(new)}

    def tools(self):
        available = MCP_READ_TOOLS.copy()
        for name, spec in MCP_POWER_TOOLS.items():
            if self.settings['power' if name == 'lab_power' else 'links']:
                available[name] = spec
        if self.settings['chrWrite']:
            available.update(MCP_CHR_WRITE_TOOLS)
        if self.settings['archives']:
            available.update(MCP_ARCHIVE_TOOLS)
        return available

    def status(self):
        with self.lock:
            tools = self.tools()
            return {**{key: self.settings[key] for key in MCP_FLAGS},
                    'hasToken': bool(self.settings['token_hash']), 'tools': sorted(tools),
                    'toolDetails': {name: {'description': description, 'readOnly': self.tool_read_only(name)}
                                    for name, (description, _) in tools.items()},
                    'checks': list(self.recent)}

    @staticmethod
    def tool_read_only(name):
        return name in MCP_READ_TOOLS and name != 'chr_capture_settings' or name == 'chr_read_port_comment'

    def save(self, data):
        if not isinstance(data, dict) or data.keys() - MCP_FLAGS:
            raise McpError('Неверные настройки MCP.')
        updates = {}
        for key in MCP_FLAGS:
            if key in data:
                if type(data[key]) is not bool:
                    raise McpError('Неверные настройки MCP.')
                updates[key] = data[key]
        with self.lock:
            write_json(self.path, {**self.settings, **updates})
            self.settings.update(updates)
            if not (self.settings['enabled'] and self.settings['legacy']):
                self.sessions.clear()
            return self.status()

    def rotate_token(self):
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            write_json(self.path, {**self.settings, 'token_hash': digest})
            self.settings['token_hash'] = digest
            self.sessions.clear()
        return {'token': token}

    def check(self, panel_address):
        host, port = panel_address[:2]
        try:
            with self.lock:
                if not self.settings['enabled']:
                    raise McpError('Сначала включите встроенный MCP.')
                probe_token = secrets.token_urlsafe(32)
                self.probe_tokens.add(probe_token)
            try:
                ip = '127.0.0.1' if host == '0.0.0.0' else host
                result = probe_connection(ip, port, probe_token)
            finally:
                with self.lock:
                    self.probe_tokens.discard(probe_token)
            check = {'ok': True, **result}
        except McpError as exc:
            check = {'ok': False, 'error': str(exc)}
        check.update(target='builtin', at=datetime.now(timezone.utc).isoformat())
        with self.lock:
            self.recent.appendleft(check)
        return check

    def authorize(self, handler, legacy):
        if not same_origin(handler):
            raise McpError('Запрос с другого сайта отклонён', 403)
        scheme, _, token = handler.headers.get('Authorization', '').partition(' ')
        with self.lock:
            if not self.settings['enabled'] or legacy and not self.settings['legacy']:
                raise McpError('Транспорт MCP выключен.', 404)
            if scheme.casefold() == 'bearer' and MCP_BEARER.fullmatch(token):
                if not legacy and token in self.probe_tokens:
                    return True
                digest = hashlib.sha256(token.encode()).hexdigest()
                if hmac.compare_digest(self.settings['token_hash'], digest):
                    return False
        raise McpError('Требуется действующий Bearer-токен MCP.', 401)

    def rpc(self, message, legacy=False, probe=False):
        identifier = message.get('id')
        method = message.get('method')
        params = message.get('params', {})
        if (message.get('jsonrpc') != '2.0' or not isinstance(method, str)
                or 'id' in message and type(identifier) not in (str, int)):
            return rpc_error(None, -32600, 'Invalid Request')
        if 'id' not in message:
            return None
        if not isinstance(params, dict):
            return rpc_error(identifier, -32602, 'Invalid params')
        if method == 'initialize':
            versions = MCP_VERSIONS if not legacy else tuple(reversed(MCP_VERSIONS))
            version = params.get('protocolVersion')
            result = {'protocolVersion': version if version in versions else versions[0],
                      'capabilities': {'tools': {}}, 'serverInfo': {'name': 'MikroTik Lab', 'version': '3'}}
        elif method == 'ping':
            result = {}
        elif method == 'tools/list':
            with self.lock:
                tools = self.tools()
            result = {'tools': [
                {'name': name, 'description': description, 'inputSchema': {
                    'type': 'object', 'properties': properties, 'required': list(properties),
                    'additionalProperties': False}, 'annotations': {
                    'readOnlyHint': self.tool_read_only(name),
                    'destructiveHint': name in ('chr_static_ipv4', 'chr_change_record', 'chr_apply_changes', 'chr_rollback_changes',
                                               'chr_apply_fleet', 'chr_rollback_fleet', 'chr_radius_client',
                                               'chr_restore_backup', 'lab_restore_archive')}}
                for name, (description, properties) in tools.items()
            ]}
        elif method == 'tools/call' and not probe:
            name, arguments = params.get('name'), params.get('arguments', {})
            with self.lock:
                spec = self.tools().get(name) if isinstance(name, str) else None
            if spec is None or not isinstance(arguments, dict) or set(arguments) != set(spec[1]):
                return rpc_error(identifier, -32602, 'Unknown tool or invalid arguments')
            try:
                data = self.run_tool(name, arguments)
                self.audit_change(name, arguments, data)
                result = {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False)}]}
            except RequestError as exc:
                self.audit_change(name, arguments)
                result = {'isError': True, 'content': [{'type': 'text', 'text': str(exc)}]}
            except (OSError, ValueError):
                self.audit_change(name, arguments)
                result = {'isError': True, 'content': [{'type': 'text', 'text': 'Lab operation failed.'}]}
        else:
            return rpc_error(identifier, -32601, 'Method not found')
        return rpc_reply(identifier, result=result)

    def run_tool(self, name, args):
        lab = self.lab
        if name == 'chr_plan_changes':
            return self.transactions.prepare(args['id'], args['steps'])
        if name == 'chr_transaction_status':
            return self.transactions.status(args['transaction'])
        if name in ('chr_apply_changes', 'chr_rollback_changes'):
            return self.transactions.execute(args['transaction'], args['confirmed'],
                                             rollback=name == 'chr_rollback_changes')
        if name in ('chr_apply_fleet', 'chr_rollback_fleet'):
            return self.transactions.execute_fleet(args['transactions'], args['confirmed'],
                                                   rollback=name == 'chr_rollback_fleet')
        if name in ('chr_list_backups', 'chr_save_backup', 'chr_restore_backup'):
            try:
                if name == 'chr_list_backups':
                    return lab.list_chr_backups(args['id'])
                if name == 'chr_save_backup':
                    return lab.chr_backup(args['id'], 'save', name=args['name'])
                return lab.chr_backup(args['id'], 'restore', backup=args['backup'], confirmed=args['confirmed'])
            except (ArchiveError, subprocess.SubprocessError) as exc:
                raise RequestError('Не удалось подготовить резервную копию CHR') from exc
        if name == 'chr_finalize_changes':
            return self.transactions.finalize(args['transaction'], args['confirmed'])
        if name == 'chr_capture_settings':
            return self.capture_settings(args['id'], args['sections'])
        if name == 'chr_list_settings':
            with self.lock:
                snapshots = read_mcp_history(self.settings_path)
            return {'snapshots': [self.settings_info(item) for item in snapshots]}
        if name == 'chr_compare_settings':
            return self.compare_settings(args['before'], args['after'])
        if name == 'chr_fleet_diff':
            reference, snapshots = args['reference'], args['snapshots']
            if (not isinstance(reference, str) or not isinstance(snapshots, list) or not 1 <= len(snapshots) <= 4
                    or any(not isinstance(key, str) for key in snapshots) or len(set(snapshots)) != len(snapshots)):
                raise RequestError('Выберите эталон и от одного до четырёх разных снимков')
            with self.lock:
                return {'reference': reference, 'results': [self.compare_settings(reference, key) for key in snapshots]}
        if name == 'chr_fleet_versions':
            catalog = lab.chr.snapshot()
            stable = {}
            for entry in catalog['releases']:
                version = entry['version']
                if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?', version) or 'Stable' not in entry['channels']:
                    continue
                key = tuple(map(int, version.split('.')))
                latest = stable.get(key[0])
                if latest is None or key > latest[0]:
                    stable[key[0]] = (key, version)
            devices = []
            with lab.lock:
                for node in lab.graph['nodes']:
                    if node.get('kind', 'router') != 'router':
                        continue
                    version = node.get('routeros_version', DEFAULT_VERSION)
                    major = int(version.split('.', 1)[0])
                    devices.append({'id': node['id'], 'name': node['name'], 'imageVersion': version,
                                    'latestStableInCatalog': stable.get(major, (None, None))[1]})
            return {'devices': devices, 'catalogUpdated': catalog['updated'], 'defaultVersion': catalog['defaultVersion']}
        if name == 'chr_version_changelog':
            try:
                notes = lab.chr.changelog(args['version'])
            except CatalogError as exc:
                raise RequestError(str(exc), exc.status) from exc
            text = notes['text']
            return {**notes, 'text': text[:24000], 'truncated': len(text) > 24000}
        if name in ('lab_capture_control', 'lab_capture_status'):
            identifier = args['id']
            if not isinstance(identifier, str):
                raise RequestError('Укажите идентификатор кабеля.')
            with lab.lock:
                lab.find_link(identifier)
                if name == 'lab_capture_control':
                    if args['action'] not in ('start', 'stop'):
                        raise RequestError('Некорректное действие захвата')
                    lab.control_capture(identifier, args['action'])
                captures = lab.fabric.call(lab.fabric.capture_status())
                return {'id': identifier, 'capture': captures.get(identifier)}
        if name == 'lab_list_archives':
            return lab.list_configurations()
        if name == 'lab_preview_archive':
            return lab.preview_configuration(args['id'], args['folder'])
        if name == 'lab_compare_archive':
            saved = lab.preview_configuration(args['id'], args['folder'])
            current = lab.snapshot()
            fields = ('name', 'kind', 'x', 'y', 'ports', 'role', 'comment')
            return {'title': {'saved': saved['title'], 'current': current['title']},
                    'devices': self.compare_records(saved['nodes'], current['nodes'], fields),
                    'links': self.compare_records(saved['links'], current['links'], ('a', 'b', 'enabled'))}
        if name == 'lab_save_archive':
            return lab.save_configuration(args['name'], args['folder'])
        if name == 'lab_restore_archive':
            if args['confirmed'] is not True:
                raise RequestError('Подтвердите восстановление выбранной конфигурации')
            lab.preview_configuration(args['id'], args['folder'])
            stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d_%H-%M-%S')
            backup = lab.save_configuration(f'MCP backup {stamp}')
            lab.load_configuration(args['id'], args['folder'])
            return {'restored': args['id'], 'backup': backup['id']}
        if name == 'lab_security_events':
            limit = args['limit']
            if type(limit) is not int or not 1 <= limit <= 50:
                raise RequestError('Запросите от 1 до 50 событий')
            with self.lock:
                return {'events': read_mcp_history(self.alert_path)[:limit]}
        if name == 'lab_security_summary':
            with self.lock:
                events = read_mcp_history(self.alert_path)
            groups = Counter((item['source'], item.get('scenario') or item.get('signatureId')) for item in events)
            return {'total': len(events), 'groups': [{'source': source, 'rule': rule, 'count': count}
                                                    for (source, rule), count in groups.most_common(50)]}
        if name == 'lab_audit_log':
            with self.lock:
                return {'events': read_mcp_history(self.audit_path)}
        if name == 'chr_catalog':
            return {'views': {view: projection.split() for view, (_, projection) in ROUTER_VIEWS.items()},
                    'records': {item: list(keys + fields) for item, (_, keys, fields) in ROUTER_RECORDS.items()},
                    'snapshotSections': {name: fields.split() for name, fields in ROUTER_CONFIG_VIEWS.items()},
                    'transactionUpdates': {'port-comment': ['port', 'expected', 'comment']},
                    'transactionUpdateRecords': sorted(ROUTER_UPDATE_RECORDS),
                    'transactionRemoveRecords': sorted(ROUTER_RECREATE_FIELDS)}
        if name in ('chr_read', 'chr_read_fleet'):
            return self.read_router_views(args, fleet=name == 'chr_read_fleet')
        if name in ('chr_ping', 'chr_traceroute', 'chr_route_lookup'):
            try:
                if not isinstance(args['address'], str):
                    raise ValueError()
                address = ipaddress.ip_address(args['address'])
                (router_data_address if address.version == 4 else router_ipv6_address)(address)
                if address.version == 4 and int(address) == 0xffffffff or getattr(address, 'ipv4_mapped', None):
                    raise ValueError()
            except ValueError as exc:
                raise RequestError('Укажите один IPv4- или IPv6-адрес вне подсети управления CHR') from exc
            if name == 'chr_route_lookup':
                table = args['table']
                if not isinstance(table, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', table):
                    raise RequestError('Укажите таблицу маршрутизации')
                return lab.router_rest_operation(args['id'], lambda router, _: router.route_lookup(address, table))
            return lab.router_rest_operation(args['id'], lambda router, _: router.probe(address, name == 'chr_traceroute'))
        if name == 'chr_port_traffic':
            return lab.router_port_operation(args['id'], args['port'], RouterRest.port_traffic)
        if name == 'chr_log_summary':
            limit = args['limit']
            if type(limit) is not int or not 1 <= limit <= 50:
                raise RequestError('Запросите от 1 до 50 событий')

            def summarize(router, _):
                entries = router.view_rows('log', 'topics')[-limit:]
                groups = Counter(row.get('topics', '') for row in entries)
                return {'total': len(entries), 'groups': [{'topics': topics, 'count': count}
                                                          for topics, count in groups.most_common()]}

            return lab.router_rest_operation(args['id'], summarize)
        if name == 'chr_log_entries':
            topic, limit, offset = (args[key] for key in ('topic', 'limit', 'offset'))
            if (topic not in ('', *MCP_LOG_TOPICS) or type(limit) is not int or not 1 <= limit <= 50
                    or type(offset) is not int or not 0 <= offset <= 100000):
                raise RequestError('Выберите тему и страницу журнала RouterOS')

            def read_log(router, _):
                network_topics = {'interface', 'bridge', 'route', 'bgp', 'ospf', 'ldp', 'vpls', 'wireguard', 'dhcp'}
                fields = 'time topics message' if topic in network_topics else 'time topics'
                entries = []
                for row in reversed(router.view_rows('log', fields)):
                    topics = set(row.get('topics', '').split(','))
                    if topic and topic not in topics:
                        continue
                    if topics - network_topics - {'info', 'warning', 'error'}:
                        row.pop('message', None)
                    entries.append(row)
                return {'rows': entries[offset:offset + limit], 'total': len(entries), 'offset': offset}

            return lab.router_rest_operation(args['id'], read_log)
        if name == 'chr_flow_summary':
            def summarize_flows(router, _):
                entries = router.view_rows('ip/firewall/connection', 'protocol tcp-state')
                groups = Counter((row.get('protocol', ''), row.get('tcp-state', '')) for row in entries)
                return {'total': len(entries), 'groups': [{'protocol': protocol, 'tcpState': state, 'count': count}
                                                          for (protocol, state), count in groups.most_common()]}

            return lab.router_rest_operation(args['id'], summarize_flows)
        if name == 'chr_check_connection':
            slot = args['id']
            with lab.lock:
                if lab.lookup(slot).get('kind', 'router') != 'router':
                    raise RequestError('Операция доступна только для CHR', 404)
            checks = {}
            for label, probe in (
                ('ssh', lambda: lab.router_diagnostics(slot, 'system')['exitCode'] == 0),
                ('rest', lambda: bool(lab.router_rest_operation(slot, lambda router, _: router.view('identity', 1, 0))['rows'])),
            ):
                try:
                    checks[label] = {'ok': probe()}
                except RequestError as exc:
                    checks[label] = {'ok': False, 'error': str(exc)}
            return {'id': slot, **checks}
        if name in ('chr_certificate', 'chr_radius_client', 'chr_aaa_radius'):
            if args['confirmed'] is not True:
                raise RequestError('Подтвердите изменение RouterOS')
            if name == 'chr_certificate':
                target, action = args['name'], args['action']
                if (not isinstance(target, str) or not re.fullmatch(r'mcp-[A-Za-z0-9][A-Za-z0-9-]{0,40}', target)
                        or action not in ('issue', 'trust', 'untrust')):
                    raise RequestError('Укажите сертификат с именем mcp- и действие')
                result = lab.router_rest_operation(args['id'], lambda router, _: router.manage_certificate(target, action),
                                                   exclusive=True)
            elif name == 'chr_radius_client':
                service, action, secret = (args[key] for key in ('service', 'action', 'secret'))
                try:
                    if not isinstance(args['address'], str):
                        raise ValueError()
                    address = router_data_address(args['address'])
                except ValueError as exc:
                    raise RequestError('Укажите IPv4-адрес сервера RADIUS') from exc
                if (service not in MCP_RADIUS_SCOPES or action not in ('add', 'enable', 'disable', 'remove')
                        or not isinstance(secret, str) or (action == 'add' and not (8 <= len(secret) <= 128 and secret.isprintable()))
                        or action != 'add' and secret):
                    raise RequestError('Укажите действие, службу RADIUS и общий секрет только для add')
                result = lab.router_rest_operation(args['id'], lambda router, _: router.manage_radius(address, service, action, secret),
                                                   exclusive=True)
            else:
                scope, expected, enabled = (args[key] for key in ('scope', 'expected', 'enabled'))
                if scope not in MCP_RADIUS_SCOPES or type(expected) is not bool or type(enabled) is not bool:
                    raise RequestError('Укажите область AAA и ожидаемое состояние')
                result = lab.router_rest_operation(args['id'], lambda router, _: router.set_radius_aaa(scope, expected, enabled),
                                                   exclusive=True)
            if result.get('conflict'):
                raise RequestError('Текущее состояние RouterOS не допускает это изменение', 409)
            return result
        if name == 'chr_change_record':
            resource, action, dry_run = args['resource'], args['action'], args['dryRun']
            if action not in ('add', 'remove') or type(dry_run) is not bool:
                raise RequestError('Укажите действие add или remove и dryRun')
            values = router_record_values(resource, args['values'])
            result = lab.router_rest_operation(args['id'],
                                               lambda router, mac: router.change_record(resource, action, values,
                                                                                         dry_run, mac),
                                               values.get('port'))
            if result.get('conflict'):
                raise RequestError('Совпадает ключ, но отличаются параметры записи RouterOS', 409)
            return result
        if name == 'chr_inspect':
            return lab.router_diagnostics(args['id'], args['view'])
        if name == 'chr_inventory':
            nodes = lab.snapshot()['nodes']
            return {'devices': [
                {'id': node['id'], 'name': node['name'], 'status': node['status'], 'ports': node['ports'],
                 'imageVersion': node['routeros_version'], 'sshReady': 'ssh' in node.get('ready', ()),
                 'httpReady': 'http' in node.get('ready', ())}
                for node in nodes if node.get('kind', 'router') == 'router'
            ]}
        if name == 'chr_read_port_comment':
            return lab.router_port_operation(args['id'], args['port'], RouterRest.port_comment)
        if name == 'chr_set_port_comment':
            change = port_comment_change(args['expected'], args['comment'])
            result = lab.router_port_operation(args['id'], args['port'],
                                               lambda router, mac: router.port_comment(mac, change))
            if result.get('conflict'):
                raise RequestError('Комментарий уже изменился. Получите его заново перед применением.', 409)
            return result
        if name == 'chr_wireguard_state':
            interface, public_key = args['interface'], args['publicKey']
            expected, disabled, dry_run = args['expectedDisabled'], args['disabled'], args['dryRun']
            if (not isinstance(interface, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', interface)
                    or not isinstance(public_key, str) or any(type(value) is not bool for value in (expected, disabled, dry_run))):
                raise RequestError('Укажите интерфейс WireGuard и флаги состояния')
            if public_key:
                try:
                    check_wireguard_public_key(public_key)
                except ValueError as exc:
                    raise RequestError('Некорректный открытый ключ WireGuard') from exc
            result = lab.router_rest_operation(args['id'],
                                               lambda router, _: router.wireguard_state(interface, public_key,
                                                                                        expected, disabled, dry_run))
            if result.get('conflict'):
                raise RequestError('Состояние WireGuard уже изменилось', 409)
            return result
        if name == 'chr_ppp_account_state':
            target, expected, disabled, dry_run = (args[key] for key in ('name', 'expectedDisabled', 'disabled', 'dryRun'))
            if (not isinstance(target, str) or not 1 <= len(target) <= 128 or not target.isprintable()
                    or any(type(value) is not bool for value in (expected, disabled, dry_run))):
                raise RequestError('Укажите учётную запись PPP и флаги состояния')
            result = lab.router_rest_operation(args['id'],
                                               lambda router, _: router.ppp_account_state(target, expected, disabled, dry_run))
            if result.get('conflict'):
                raise RequestError('Состояние учётной записи PPP уже изменилось', 409)
            return result
        if name == 'chr_static_ipv4':
            address, action, dry_run = args['address'], args['action'], args['dryRun']
            if (not isinstance(address, str) or '/' not in address or action not in ('add', 'remove')
                    or type(dry_run) is not bool):
                raise RequestError('Укажите IPv4-адрес с префиксом, действие и dryRun')
            try:
                address = ipaddress.IPv4Interface(address)
            except ValueError as exc:
                raise RequestError('Укажите корректный IPv4-адрес с префиксом') from exc
            if (address.network.overlaps(MANAGEMENT_SUBNET) or address.ip.is_multicast
                    or address.ip.is_loopback or address.ip.is_unspecified):
                raise RequestError('Этот IPv4-адрес нельзя назначать порту данных')
            result = lab.router_port_operation(args['id'], args['port'],
                                               lambda router, mac: router.static_ipv4(mac, str(address), action, dry_run))
            if result.get('conflict'):
                raise RequestError('IPv4-адрес уже занят другой записью RouterOS', 409)
            return result
        if name == 'lab_routes':
            if args['view'] not in ('addresses', 'routes'):
                raise RequestError('Выберите addresses или routes.')
            return lab.router_diagnostics(args['id'], args['view'])
        if name == 'lab_log':
            with lab.lock:
                node = lab.lookup(args['id'])
                slot = node['id']
                try:
                    with lab.path(slot, 'log').open('rb') as log:
                        log.seek(max(0, os.fstat(log.fileno()).st_size - 8192))
                        text = log.read(8192).decode('utf-8', errors='replace')
                except FileNotFoundError:
                    text = ''
                return {'id': slot, 'status': lab.status(slot), 'log': text}
        if name == 'lab_power':
            lab.power_selected(args['ids'], args['action'])
        if name == 'lab_link_state':
            if not isinstance(args['id'], str):
                raise RequestError('Укажите идентификатор кабеля.')
            lab.set_link_state(args['id'], args['enabled'])
        snapshot = lab.snapshot()
        safe_node_fields = ('id', 'name', 'kind', 'role', 'status', 'ports', 'routeros_version', 'network', 'subnet')
        nodes = [{key: value for key, value in node.items() if key in safe_node_fields} for node in snapshot['nodes']]
        links = snapshot['links']
        if name == 'lab_interfaces':
            node = next((node for node in nodes if type(args['id']) is int and node['id'] == args['id']), None)
            if node is None:
                raise RequestError('Устройство не найдено', 404)
            return {'id': node['id'], 'ports': node['ports'],
                    'links': [link for link in links if node['id'] in (link['a'][0], link['b'][0])]}
        return {'title': snapshot['title'], 'nodes': nodes, 'links': links, 'roles': snapshot['roles']}

    @staticmethod
    def compare_records(saved, current, fields):
        before = {item['id']: item for item in saved}
        after = {item['id']: item for item in current}
        changed = []
        for key in sorted(before.keys() & after.keys()):
            differences = [field for field in fields if before[key].get(field) != after[key].get(field)]
            if differences:
                changed.append({'id': key, 'fields': differences})
        return {'added': sorted(after.keys() - before.keys()), 'removed': sorted(before.keys() - after.keys()),
                'changed': changed}

    @staticmethod
    def settings_info(item):
        return {key: value for key, value in item.items() if key != 'sections'} | {
            'sections': {name: len(rows) for name, rows in item['sections'].items()}}

    def capture_settings(self, slot, sections):
        if (not isinstance(sections, list) or not 1 <= len(sections) <= 8
                or any(not isinstance(section, str) or section not in ROUTER_CONFIG_VIEWS for section in sections)
                or len(set(sections)) != len(sections)):
            raise RequestError('Выберите от одного до восьми разных разделов настроек')
        data = self.lab.router_rest_operation(slot, lambda router, _: router.config_snapshot(sections))
        snapshot = {'snapshot': secrets.token_hex(12), 'id': slot, 'at': datetime.now(timezone.utc).isoformat(),
                    'sections': data['sections']}
        with self.lock:
            previous = read_mcp_history(self.settings_path)
            write_json(self.settings_path, [snapshot, *previous[:MCP_SETTINGS_LIMIT - 1]])
        return self.settings_info(snapshot)

    def compare_settings(self, before_id, after_id):
        with self.lock:
            items = {item['snapshot']: item for item in read_mcp_history(self.settings_path)}
        if any(not isinstance(key, str) or key not in items for key in (before_id, after_id)):
            raise RequestError('Снимок настроек не найден', 404)
        before, after = items[before_id], items[after_id]
        left, right = before['sections'], after['sections']
        changes = {}
        for name in sorted(left.keys() & right.keys()):
            old = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in left[name]]
            new = [json.dumps(row, sort_keys=True, ensure_ascii=False) for row in right[name]]
            old_counts, new_counts = Counter(old), Counter(new)
            removed, added = old_counts - new_counts, new_counts - old_counts
            order_changed = old_counts == new_counts and old != new
            changes[name] = {
                'removedCount': removed.total(), 'addedCount': added.total(), 'orderChanged': order_changed,
                'removed': [json.loads(row) for row in list(removed.elements())[:25]],
                'added': [json.loads(row) for row in list(added.elements())[:25]],
            }
        return {'before': self.settings_info(before), 'after': self.settings_info(after), 'changes': changes,
                'onlyBefore': sorted(left.keys() - right.keys()), 'onlyAfter': sorted(right.keys() - left.keys())}

    def read_router_views(self, args, fleet):
        view, limit, offset = args['view'], args['limit'], args['offset']
        if (not isinstance(view, str) or view not in ROUTER_VIEWS
                or type(limit) is not int or not 1 <= limit <= 50
                or type(offset) is not int or not 0 <= offset <= 100000):
            raise RequestError('Выберите представление и задайте корректную страницу результатов')

        def read(slot):
            return self.lab.router_rest_operation(slot, lambda router, _: router.view(view, limit, offset))

        if not fleet:
            return read(args['id'])
        ids = args['ids']
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 4 or any(type(slot) is not int for slot in ids)
                or len(set(ids)) != len(ids)):
            raise RequestError('Укажите от одного до четырёх разных ID CHR')
        results = []
        for slot in ids:
            try:
                results.append(read(slot))
            except RequestError as exc:
                results.append({'id': slot, 'error': str(exc), 'status': exc.status})
        return {'results': results}

    def stream(self, handler):
        identifier = secrets.token_urlsafe(18)
        messages = Queue(maxsize=24)
        with self.lock:
            if len(self.sessions) >= 8:
                raise McpError('Слишком много подключений SSE.', 429)
            self.sessions[identifier] = messages
        try:
            handler.send_response(200)
            handler.send_header('Content-Type', 'text/event-stream')
            handler.send_header('Cache-Control', 'no-store')
            handler.send_header('X-Accel-Buffering', 'no')
            handler.send_header('Connection', 'close')
            handler.end_headers()
            handler.connection.settimeout(8)
            handler.wfile.write(event_bytes('endpoint', f'/mcp/messages?sessionId={identifier}'))
            while not self.lab.closing.is_set():
                with self.lock:
                    if identifier not in self.sessions:
                        break
                try:
                    payload = messages.get(timeout=5)
                except Empty:
                    payload = b': keepalive\n\n'
                handler.wfile.write(payload)
        except OSError:
            pass
        finally:
            with self.lock:
                self.sessions.pop(identifier, None)

    def handle(self, handler, path, method, query):
        legacy = path != '/mcp'
        probe = self.authorize(handler, legacy)
        if path == '/mcp/sse' and method == 'GET':
            self.stream(handler)
            return
        if method != 'POST' or path == '/mcp/sse':
            handler.send_response(405)
            handler.send_header('Allow', 'GET' if path == '/mcp/sse' else 'POST')
            handler.send_header('Content-Length', '0')
            handler.end_headers()
            return
        version = handler.headers.get('MCP-Protocol-Version')
        if not legacy and version is not None and version not in MCP_VERSIONS[:-1]:
            raise McpError('Неподдерживаемая версия протокола MCP.')
        messages = None
        if legacy:
            identifier = parse_qs(query).get('sessionId', [''])[0]
            with self.lock:
                messages = self.sessions.get(identifier)
            if messages is None:
                raise McpError('Сеанс SSE не найден.', 404)
        try:
            message = handler.read_json()
        except RequestError as exc:
            if exc.status != 400:
                raise
            handler.json_reply(rpc_error(None, -32700, 'Parse error'), 400)
            return
        response = self.rpc(message, legacy, probe)
        if messages is not None and response is not None:
            try:
                messages.put_nowait(event_bytes('message', json.dumps(response, ensure_ascii=False)))
            except Full as exc:
                raise McpError('Клиент SSE не успевает читать ответы.', 429) from exc
        if messages is not None or response is None:
            handler.send_headers(0, 'application/json', 202)
        else:
            handler.json_reply(response)


class Handler(BaseHTTPRequestHandler):
    def send_headers(self, size, content_type, status=200, attachment=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(size))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        if status == 401 and urlsplit(self.path).path in MCP_PATHS:
            self.send_header('WWW-Authenticate', 'Bearer realm="MikroTik Lab MCP"')
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.end_headers()

    def reply(self, body, content_type, status=200):
        self.send_headers(len(body), content_type, status)
        self.wfile.write(body)

    def json_reply(self, data, status=200):
        self.reply(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)

    def read_json(self, limit=32768, types=(dict,)):
        if self.headers.get_content_type() != 'application/json':
            raise RequestError('Ожидается application/json', 415)
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise RequestError('Запрос с другого сайта отклонён', 403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= limit:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, types):
                raise ValueError()
            return data
        except ValueError as exc:
            raise RequestError('Некорректный JSON') from exc

    def archive_request(self, lab, path, method):
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise RequestError('Запрос с другого сайта отклонён', 403)
        if path == '/api/lab/archive':
            if method == 'GET':
                with tempfile.TemporaryFile(dir=lab.state) as file:
                    lab.archive(file, 'Конфигурация MikroTik Lab')
                    self.send_headers(file.tell(), 'application/zip', attachment='mikrotik-lab.zip')
                    file.seek(0)
                    shutil.copyfileobj(file, self.wfile)
                return
            if method == 'POST':
                if self.headers.get_content_type() not in ('application/zip', 'application/octet-stream'):
                    raise RequestError('Выберите ZIP-архив конфигурации', 415)
                with lab.lock:
                    lab.require_stopped()
                try:
                    remaining = int(self.headers.get('Content-Length', '0'))
                except ValueError:
                    remaining = 0
                if not 0 < remaining <= MAX_ARCHIVE:
                    raise RequestError(f'Некорректный размер архива, максимум {MAX_ARCHIVE // 1024**3} ГиБ', 413)
                self.connection.settimeout(45)
                with tempfile.TemporaryFile(dir=lab.state) as file:
                    while remaining:
                        block = self.rfile.read(min(remaining, 1024**2))
                        if not block:
                            raise RequestError('Загрузка архива прервана')
                        file.write(block)
                        remaining -= len(block)
                    file.seek(0)
                    lab.restore(file)
                self.json_reply(lab.snapshot())
                return
        if path == '/api/configurations':
            if method == 'GET':
                self.json_reply(lab.list_configurations())
                return
            if method == 'POST':
                data = self.read_json()
                self.json_reply(lab.save_configuration(data.get('name'), data.get('folder', '')), 201)
                return
        if path == '/api/configurations/folders':
            if method == 'POST':
                data = self.read_json()
                self.json_reply(lab.create_configuration_folder(data.get('parent', ''), data.get('name')), 201)
                return
            if method == 'PATCH':
                data = self.read_json()
                self.json_reply(lab.rename_configuration_folder(data.get('folder'), data.get('name')))
                return
            if method == 'DELETE':
                lab.delete_configuration_folder(self.read_json().get('folder'))
                self.json_reply({})
                return
        entry = re.fullmatch(r'/api/configurations/([0-9a-f]{24})(/load)?', path)
        if entry:
            identifier, load = entry.groups()
            folder = parse_qs(urlsplit(self.path).query).get('folder', [''])[0]
            if method == 'GET' and not load:
                self.json_reply(lab.preview_configuration(identifier, folder))
                return
            if method == 'PATCH' and not load:
                data = self.read_json()
                update = (lab.rename_configuration(identifier, folder, data['name']) if 'name' in data
                          else lab.move_configuration(identifier, folder, data.get('folder')))
                self.json_reply(update)
                return
            if method == 'POST' and load:
                self.read_json()
                lab.load_configuration(identifier, folder)
                self.json_reply(lab.snapshot())
                return
            if method == 'DELETE' and not load:
                self.read_json()
                lab.delete_configuration(identifier, folder)
                self.json_reply({})
                return
        raise RequestError('Операция не найдена', 404)

    def upload_chr_image(self, lab, query):
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise RequestError('Запрос с другого сайта отклонён', 403)
        if self.headers.get_content_type() != 'application/octet-stream':
            raise RequestError('Выберите файл образа .img или .zip', 415)
        options = parse_qs(query)
        version = options.get('version', [''])[0]
        format_name = options.get('format', [''])[0]
        expected = options.get('sha256', [''])[0].lower()
        if not valid_version(version) or format_name not in ('img', 'zip'):
            raise RequestError('Укажите версию RouterOS и файл .img или .zip')
        try:
            length = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            length = 0
        if not 0 < length <= (MAX_IMAGE if format_name == 'img' else MAX_ZIP):
            raise RequestError('Некорректный размер файла образа CHR', 413)
        self.connection.settimeout(45)
        with tempfile.TemporaryDirectory(dir=lab.chr.root, prefix='.image-upload-') as scratch:
            source = Path(scratch) / 'upload'
            with source.open('wb') as file:
                while length:
                    chunk = self.rfile.read(min(length, 1024**2))
                    if not chunk:
                        raise RequestError('Передача файла образа прервана')
                    file.write(chunk)
                    length -= len(chunk)
            self.json_reply(lab.chr.import_image(version, source, format_name, expected), 201)

    def dispatch(self, method):
        url = urlsplit(self.path)
        path = url.path
        lab = self.server.lab
        try:
            if path == '/healthz' and method == 'GET':
                self.json_reply({'status': 'ok'})
                return
            if path == '/api/ingest/alerts' and method == 'POST':
                lab.mcp.authorize_alert_ingest(self)
                self.connection.settimeout(8)
                batch = self.read_json(limit=256 * 1024, types=(dict, list))
                self.json_reply(lab.mcp.ingest_alerts(batch), 202)
                return
            if path in MCP_PATHS:
                lab.mcp.handle(self, path, method, url.query)
                return
            if path in ('/api/mcp', '/api/mcp/token', '/api/mcp/check'):
                if not same_origin(self):
                    raise RequestError('Запрос с другого сайта отклонён', 403)
                if method == 'GET' and path == '/api/mcp':
                    self.json_reply(lab.mcp.status())
                    return
                if method == 'PATCH' and path == '/api/mcp':
                    self.json_reply(lab.mcp.save(self.read_json()))
                    return
                if method == 'POST' and path == '/api/mcp/check':
                    data = self.read_json()
                    if not isinstance(data, dict) or data.get('target', 'builtin') != 'builtin':
                        raise McpError('Проверка доступна только для встроенного MCP.')
                    self.json_reply(lab.mcp.check(self.server.server_address))
                    return
                if method == 'POST' and path == '/api/mcp/token':
                    self.read_json()
                    self.json_reply(lab.mcp.rotate_token())
                    return
                raise RequestError('Операция не найдена', 404)
            capture = re.fullmatch(r'/api/links/([A-Za-z0-9-]{1,48})/capture', path)
            if method == 'GET' and capture:
                if self.headers.get('Sec-Fetch-Site') == 'cross-site':
                    raise RequestError('Запрос с другого сайта отклонён', 403)
                data = lab.download_capture(capture[1])
                self.send_headers(len(data), 'application/vnd.tcpdump.pcap',
                                  attachment=f'cable-{capture[1]}.pcap')
                self.wfile.write(data)
                return
            if path == '/api/lab/archive' or path == '/api/configurations' or path.startswith('/api/configurations/'):
                self.archive_request(lab, path, method)
                return
            if method == 'GET' and path == '/api/chr':
                self.json_reply(lab.chr.snapshot())
                return
            if method == 'POST' and path == '/api/chr/upload':
                self.upload_chr_image(lab, urlsplit(self.path).query)
                return
            package = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/packages(?:/([a-z0-9-]+))?', path)
            image = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/image', path)
            node = re.fullmatch(r'/api/nodes/(\d+)(?:/(start|stop|credentials|console|settings|terminal|diagnostics|packages|image|rsc))?', path)
            if method == 'GET' and image:
                self.json_reply(lab.chr.image_checksum(image[1]))
                return
            if method == 'GET' and package and not package[2]:
                self.json_reply(lab.chr.packages(package[1]))
                return
            if method == 'GET' and node and node[2] == 'packages':
                inventory = parse_qs(urlsplit(self.path).query).get('inventory') == ['1']
                self.json_reply(lab.router_packages(int(node[1]), inventory))
                return
            changelog = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/changelog', path)
            if method == 'GET' and changelog:
                self.json_reply(lab.chr.changelog(changelog[1]))
                return
            if method == 'GET':
                if path == '/api/lab':
                    self.json_reply(lab.snapshot())
                    return
                files = {'/': 'index.html', '/services': 'index.html', '/style.css': 'style.css', '/app.js': 'app.js', '/favicon.svg': 'favicon.svg', '/vendor/xterm.js': 'vendor/xterm.js',
                         '/vendor/xterm.css': 'vendor/xterm.css'}
                if path not in files:
                    raise RequestError('Страница не найдена', 404)
                file = ASSET / 'ui' / files[path]
                self.reply(file.read_bytes(), mimetypes.guess_type(file)[0])
                return
            payload_limit = 12 * MAX_RSC + 32768 if node and node[2] == 'rsc' else (
                6 * MAX_RSC + 32768 if node and node[2] == 'settings' else 32768)
            data = self.read_json(payload_limit)
            translation = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/changelog/translation', path)
            if method == 'POST' and translation:
                self.json_reply(lab.chr.changelog_translation(translation[1], data.get('language')))
                return
            if method == 'POST' and path == '/api/chr/refresh':
                self.json_reply(lab.chr.refresh())
                return
            if method == 'POST' and path == '/api/chr/downloads':
                self.json_reply(lab.chr.enqueue(data.get('versions')), 202)
                return
            if method == 'POST' and path == '/api/chr/default':
                self.json_reply(lab.chr.set_default(data.get('version')))
                return
            pause = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/downloads/pause', path)
            if method == 'POST' and pause:
                self.json_reply(lab.chr.pause_download(pause[1]))
                return
            discard = re.fullmatch(r'/api/chr/([A-Za-z0-9.]+)/downloads', path)
            if method == 'DELETE' and discard:
                self.json_reply(lab.chr.discard_download(discard[1]))
                return
            if method == 'DELETE' and image:
                self.json_reply(lab.delete_chr_image(image[1]))
                return
            if package:
                if method == 'POST' and not package[2]:
                    self.json_reply(lab.chr.enqueue_packages(package[1], data.get('packages')), 202)
                    return
                if method == 'DELETE' and package[2]:
                    self.json_reply(lab.delete_chr_package(*package.groups()))
                    return
            link = re.fullmatch(r'/api/links/([A-Za-z0-9-]+)', path)
            role = re.fullmatch(r'/api/lab/roles/([a-z][a-z0-9-]{0,31})', path)
            action = re.fullmatch(r'/api/lab/(start|stop)', path)
            if method == 'POST' and path == '/api/nodes':
                lab.add_node(data)
            elif method == 'PATCH' and path == '/api/lab/title':
                lab.rename_topology(data.get('title'))
            elif method == 'POST' and path == '/api/lab/roles':
                lab.save_role(None, data)
            elif method == 'PATCH' and role:
                lab.save_role(role[1], data)
            elif method == 'DELETE' and path == '/api/nodes':
                lab.delete_nodes(data.get('ids'))
            elif method == 'POST' and path == '/api/nodes/power':
                lab.power_selected(data.get('ids'), data.get('action'))
            elif method == 'PATCH' and path == '/api/nodes/role':
                lab.assign_role(data.get('ids'), data.get('role'))
            elif method == 'PATCH' and path == '/api/nodes/positions':
                lab.move_nodes(data.get('positions'))
            elif method == 'POST' and path == '/api/links':
                lab.update_link(data)
            elif method == 'POST' and action:
                getattr(lab, action[1])()
            elif method == 'DELETE' and link:
                lab.update_link(link[1], delete=True)
            elif method == 'PATCH' and link:
                lab.set_link_state(link[1], data.get('enabled'))
            elif method == 'POST' and capture:
                lab.control_capture(capture[1], data.get('action'))
            elif node:
                slot = int(node[1])
                if method in ('POST', 'DELETE') and node[2] == 'console':
                    self.json_reply(lab.console_session(slot, data, method))
                    return
                if method == 'POST' and node[2] == 'terminal':
                    self.json_reply(lab.pc_command(slot, data.get('command')))
                    return
                if method == 'POST' and node[2] == 'diagnostics':
                    self.json_reply(lab.router_diagnostics(slot, data.get('command')))
                    return
                if method == 'POST' and node[2] == 'packages':
                    self.json_reply(lab.install_packages(slot, data.get('packages'), data.get('reboot')), 202)
                    return
                if method == 'POST' and node[2] == 'image':
                    self.json_reply(lab.change_chr_image(slot, data.get('version'), data.get('confirmed')))
                    return
                if method == 'POST' and node[2] == 'rsc':
                    self.json_reply(lab.preview_rsc(slot, data))
                    return
                if method == 'PATCH' and node[2] == 'settings':
                    lab.edit_node(slot, data)
                elif method == 'POST' and node[2] == 'credentials':
                    self.json_reply(lab.credentials(slot))
                    return
                elif method == 'POST' and node[2] in ('start', 'stop'):
                    getattr(lab, node[2])(slot)
                elif method == 'PATCH' and node[2] is None:
                    lab.move_node(slot, data)
                elif method == 'DELETE' and node[2] is None:
                    lab.delete_nodes([slot])
                else:
                    raise RequestError('Операция не найдена', 404)
            else:
                raise RequestError('Операция не найдена', 404)
            self.json_reply(lab.snapshot())
        except (RequestError, CatalogError, McpError) as exc:
            self.json_reply({'error': str(exc)}, exc.status)
        except (ArchiveError, RscError) as exc:
            self.json_reply({'error': str(exc)}, 400)
        except (BrokenPipeError, ConnectionResetError):
            return
        except (OSError, subprocess.SubprocessError) as exc:
            self.log_error('Operation failed: %s', type(exc).__name__)
            self.json_reply({'error': 'Операцию не удалось завершить. Проверьте диск и журнал панели.'}, 500)

    def do_GET(self):
        self.dispatch('GET')

    def do_POST(self):
        self.dispatch('POST')

    def do_PATCH(self):
        self.dispatch('PATCH')

    def do_DELETE(self):
        self.dispatch('DELETE')

    def log_message(self, fmt, *args):
        if (not self.path.startswith('/mcp') and not self.path.endswith('/console')
                and (not self.path.startswith('/api/lab') or self.command != 'GET')):
            super().log_message(fmt, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind', default='127.0.0.1', help='IPv4 address for the UI and WebFig forwarding')
    parser.add_argument('--port', type=int, default=8088)
    parser.add_argument('--state', type=Path, default=Path.home() / '.local/share/mikrotik-lab-web')
    parser.add_argument('--image', type=Path, help='Official CHR 7.25.2 raw disk or ZIP')
    args = parser.parse_args()
    os.umask(0o077)
    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    try:
        server.lab = Lab(args.state.resolve(), args.bind, args.image.resolve() if args.image else None)
    except RUNTIME_ERRORS as exc:
        parser.exit(1, f'{exc}\n')

    def terminate(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, terminate)
    print(f'MikroTik Lab Web: http://{args.bind}:{server.server_port}/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        server.lab.close()


if __name__ == '__main__':
    main()
