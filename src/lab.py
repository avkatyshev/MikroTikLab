#!/usr/bin/env python3
"""Local web editor and QEMU runner for the MikroTik CHR lab."""

import argparse
import errno
import base64
import binascii
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import fcntl
import hashlib
from http.client import HTTPException
import ipaddress
import json
import mimetypes
import os
from pathlib import Path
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
        return {**details, 'nodes': nodes, 'links': graph['links']}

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
                    'links': self.graph['links'], 'captures': self.fabric.call(self.fabric.capture_status())}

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


class Handler(BaseHTTPRequestHandler):
    def send_headers(self, size, content_type, status=200, attachment=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(size))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.end_headers()

    def reply(self, body, content_type, status=200):
        self.send_headers(len(body), content_type, status)
        self.wfile.write(body)

    def json_reply(self, data, status=200):
        self.reply(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)

    def read_json(self, limit=32768):
        if self.headers.get_content_type() != 'application/json':
            raise RequestError('Ожидается application/json', 415)
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise RequestError('Запрос с другого сайта отклонён', 403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= limit:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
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
        path = urlsplit(self.path).path
        lab = self.server.lab
        try:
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
                files = {'/': 'index.html', '/style.css': 'style.css', '/app.js': 'app.js', '/favicon.svg': 'favicon.svg', '/vendor/xterm.js': 'vendor/xterm.js',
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
            action = re.fullmatch(r'/api/lab/(start|stop)', path)
            if method == 'POST' and path == '/api/nodes':
                lab.add_node(data)
            elif method == 'PATCH' and path == '/api/lab/title':
                lab.rename_topology(data.get('title'))
            elif method == 'DELETE' and path == '/api/nodes':
                lab.delete_nodes(data.get('ids'))
            elif method == 'POST' and path == '/api/nodes/power':
                lab.power_selected(data.get('ids'), data.get('action'))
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
        except (RequestError, CatalogError) as exc:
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
        if not self.path.endswith('/console') and (not self.path.startswith('/api/lab') or self.command != 'GET'):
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
