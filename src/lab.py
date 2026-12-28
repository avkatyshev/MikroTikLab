#!/usr/bin/env python3
"""Local web editor and QEMU runner for the MikroTik CHR lab."""

import argparse
import errno
import base64
import binascii
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import hmac
from http.client import HTTPConnection, HTTPSConnection, HTTPException
from http.cookies import CookieError, SimpleCookie
import ipaddress
import json
import logging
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

from archive_store import (LINUX_DISK_CAPACITY, MAX_ARCHIVE, MAX_GRAPH, PROJECT_BACKUPS, RESTORE, ArchiveError, configuration_name, create_archive, describe,
                           estimate_archive_size, read_json as archive_json, recover_restore, stage_archive, sync_directory)
from fabric import (NAT_DEFAULT, PCAP_FILTER_PROTOCOLS, PCAP_LIMIT, PC_NETWORK, Fabric, PcapFilter, TestPc, filter_pcap,
                    UPLINK_NAME, link_profile, nat_interfaces, nat_settings, uplink_interfaces)
from physical_monitor import (MAX_TARGETS, SOCKET_PATH as MONITOR_SOCKET, device_address, local_target,
                              request as monitor_request, update_credentials)
from serial_console import SerialSession
from routeros import (RELEASE_PAGE, DEFAULT_VERSION, DIAGNOSTIC_COMMANDS, IMAGE_FILE, IMAGE_RAW_HASH, MAX_CHR_PORTS, MAX_IMAGE, MAX_RSC, MAX_ZIP, CatalogError,
                      ChrCatalog, RouterConsole, RscError, StartupImportError, adapt_draft_rsc, adapt_rsc, ensure_image, normalize_rsc, qmp, script_parts, sha256,
                      DIAGNOSTIC_WINDOW_LIMIT, DIAGNOSTIC_WINDOW_ROWS, LOG_NETWORK_TOPICS, LOG_TOPICS,
                      P2_CERT_STORES, P2_CLIENTS, P2_EXPORTS, P2_FILE_LIMIT, P2_FILE_NAME, P2_METRICS, P2_NAME,
                      P2_OBJECT_ACTIONS, P2_PEM, P2_SERVICE_NAMES, P2_TUNNELS,
                      TORCH_PROTOCOLS, statements, upgrade_compatibility,
                      L2_PORT_FIELDS, L2_RECORDS, L2_SETTINGS, MANAGEMENT_SUBNET,
                      ROUTER_CONFIG_VIEWS, ROUTER_RECORDS, ROUTER_RECREATE_FIELDS, comparison_addresses, vlan_numbers, vlan_ranges,
                      ROUTER_UPDATE_RECORDS, ROUTER_VIEWS, POLICY_TABLES, RouterPolicy, RouterRest, policy_step,
                      WIFI_POLICY_TABLES, WIFI_ENUMS, WIFI_LIST_FIELDS, POLICY_PARENTS,
                      netwatch_wan_rows, router_dns_name, ssh_diagnostic, valid_version)


ASSET = Path(__file__).resolve().parent
DEVELOPMENT_SOURCE = Path('/mnt/mikrotik-src')
DEVELOPMENT_VERSION = b'v3 r6-dev'
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,20}')
MAX_DEVICES = 64
MAX_SLOTS = 254
MAX_COORD = 16384
DRAFT_IMPORT_LIMIT = 2 * 1024**2
DRAFT_IMPORT_TTL = 600
DRAFT_RSC_FILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.rsc', re.I)
MAX_PORTS = MAX_CHR_PORTS
IMAGE_CHANGE = '.chr-image-change'
CHR_VERSION_FILE = 'routeros-version.json'
CHR_STARTUP_RECEIPT = 'startup-applied.json'
IMAGE_RUNTIME_FILES = ('qcow2', 'ready', 'ready.tmp', 'hardware.json', 'pending.qcow2', 'ssh-known-hosts',
                       CHR_VERSION_FILE, CHR_STARTUP_RECEIPT)
CHR_ROOT_PORTS = 8
CHR_PORTS_PER_BRIDGE = 23
MAX_COMMENT = 500
CHR_MEMORY_MIB = (256, 512, 1024, 2048, 4096)
CHR_VCPUS = (1, 2, 4)
CHR_PROFILES = {
    'chr': {'model': '', 'category': 'generic', 'prefix': 'CHR', 'ports': 3,
            'memory_mib': CHR_MEMORY_MIB[0], 'vcpus': CHR_VCPUS[0]},
    'hex': {'model': 'hEX (RB750Gr3)', 'category': 'router', 'prefix': 'HEX', 'ports': 5,
            'memory_mib': 256, 'vcpus': 1, 'physical_ports': [(5, '1G Ethernet')]},
    'ccr2004': {'model': 'CCR2004-16G-2S+', 'category': 'router', 'prefix': 'CCR2004-', 'ports': 18,
                'memory_mib': 1024, 'vcpus': 2, 'physical_ports': [(16, '1G Ethernet'), (2, '10G SFP+')]},
    'ccr2216': {'model': 'CCR2216-1G-12XS-2XQ', 'category': 'router', 'prefix': 'CCR2216-', 'ports': 15,
                'memory_mib': 1024, 'vcpus': 2,
                'physical_ports': [(1, '1G Ethernet'), (12, '25G SFP28'), (2, '100G QSFP28')]},
    'rb4011': {'model': 'RB4011iGS+RM', 'category': 'router', 'prefix': 'RB4011-', 'ports': 11,
               'memory_mib': 512, 'vcpus': 2, 'physical_ports': [(10, '1G Ethernet'), (1, '10G SFP+')]},
    'rb5009': {'model': 'RB5009UG+S+IN', 'category': 'router', 'prefix': 'RB5009-', 'ports': 9,
               'memory_mib': 512, 'vcpus': 2,
               'physical_ports': [(1, '2.5G Ethernet'), (7, '1G Ethernet'), (1, '10G SFP+')]},
    'l009': {'model': 'L009UiGS-RM', 'category': 'router', 'prefix': 'L009-', 'ports': 9,
             'memory_mib': 512, 'vcpus': 1, 'physical_ports': [(8, '1G Ethernet'), (1, '2.5G SFP')]},
    'hap-ax3': {'model': 'hAP ax³', 'category': 'router', 'prefix': 'HAP', 'ports': 5,
                'memory_mib': 512, 'vcpus': 1, 'wifi': 'Wi-Fi 6',
                'physical_ports': [(1, '2.5G Ethernet'), (4, '1G Ethernet')]},
    'chateau-lte18-ax': {'model': 'Chateau LTE18 ax', 'category': 'router', 'prefix': 'Chateau', 'ports': 5,
                         'memory_mib': 512, 'vcpus': 1, 'wifi': 'Wi-Fi 6', 'cellular': 'LTE Cat 18',
                         'physical_ports': [(1, '2.5G Ethernet'), (4, '1G Ethernet')]},
    'crs310': {'model': 'CRS310-8G+2S+IN', 'category': 'switch', 'prefix': 'CRS310-', 'ports': 10,
               'memory_mib': 512, 'vcpus': 2, 'physical_ports': [(8, '2.5G Ethernet'), (2, '10G SFP+')]},
    'crs326': {'model': 'CRS326-24G-2S+RM', 'category': 'switch', 'prefix': 'CRS', 'ports': 26,
               'memory_mib': 512, 'vcpus': 2, 'physical_ports': [(24, '1G Ethernet'), (2, '10G SFP+')]},
    'crs354': {'model': 'CRS354-48G-4S+2Q+RM', 'category': 'switch', 'prefix': 'CRS354-', 'ports': 54,
               'memory_mib': 1024, 'vcpus': 2,
               'physical_ports': [(48, '1G Ethernet'), (4, '10G SFP+'), (2, '40G QSFP+')],
               'physical_management': '100M Ethernet'},
    'cap-ax': {'model': 'cAP ax', 'category': 'ap', 'prefix': 'CAP', 'ports': 2,
               'memory_mib': 256, 'vcpus': 1, 'wifi': 'Wi-Fi 6', 'physical_ports': [(2, '1G Ethernet')]},
    'wap-ax': {'model': 'wAP ax', 'category': 'ap', 'prefix': 'WAP', 'ports': 2,
               'memory_mib': 256, 'vcpus': 1, 'wifi': 'Wi-Fi 6', 'physical_ports': [(2, '1G Ethernet')]},
    'audience': {'model': 'Audience', 'category': 'ap', 'prefix': 'Audience', 'ports': 2,
                 'memory_mib': 512, 'vcpus': 1, 'wifi': 'Wi-Fi 5', 'physical_ports': [(2, '1G Ethernet')]},
}
LINUX_MEMORY_MIB = 768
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
PORT_LIMITS = {'router': MAX_PORTS, 'switch': 8, 'nat': 1, 'pc': 1, 'linux': 1, 'physical': 1}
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
ARCHIVE_SAVE_HISTORY = 32
ARCHIVE_SAVING = 'Дождитесь окончания сохранения конфигурации'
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
    script_report: dict | None = None
    ports_ready: set = field(default_factory=set)
    webfig_disabled: bool = False
    remote_management: bool = False
    remote_error: str = ''
    diagnostic_lock: threading.Lock = field(default_factory=threading.Lock)
    instance_id: str = field(default_factory=lambda: secrets.token_hex(16))
    configuration_busy: bool = False
    reservation: str | None = None
    installed_version: str = ''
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


PANEL_CREDENTIALS = ('read', 'write')
PANEL_COOKIE = 'mikrotik_lab_session'
PANEL_SESSION_SECONDS = 8 * 60 * 60
PANEL_TOKEN = re.compile(r'[A-Za-z0-9_-]{43}')
PANEL_PASSWORD_MIN = 8
PANEL_PASSWORD_MAX = 128


class PanelAccess:
    """Keep independent REST credentials on disk and browser sessions in memory."""

    def __init__(self, state):
        self.path = state / 'panel-access.json'
        self.account_path = state / 'panel-account.json'
        self.lock = threading.Lock()
        self.sessions = {}
        self.failed = {}

    def credentials(self):
        try:
            data = json.loads(self.path.read_text(encoding='ascii'))
        except FileNotFoundError:
            return {}
        if (not isinstance(data, dict) or data.keys() - {'browser', *PANEL_CREDENTIALS}
                or not all(isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest)
                           for digest in data.values())):
            raise RuntimeError('Invalid panel access file')
        return data

    def rotate(self, scope, revoke=False):
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with self.path.with_suffix('.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = self.credentials()
            token = None
            if revoke:
                data.pop(scope, None)
            else:
                token = secrets.token_urlsafe(32)
                data[scope] = self.digest(token)
            write_json(self.path, data)
            return token

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode('ascii')).hexdigest()

    def account(self):
        try:
            data = json.loads(self.account_path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {'enabled': False, 'revision': 'open'}
        if (not isinstance(data, dict) or type(data.get('enabled')) is not bool
                or not isinstance(data.get('revision'), str)):
            raise RuntimeError('Invalid panel account file')
        if data['enabled'] and (not self.valid_username(data.get('username'))
                or not re.fullmatch(r'[0-9a-f]{32}', str(data.get('salt')))
                or not re.fullmatch(r'[0-9a-f]{64}', str(data.get('digest')))):
            raise RuntimeError('Invalid panel account file')
        return data

    @staticmethod
    def valid_username(username):
        return isinstance(username, str) and 1 <= len(username) <= 64 and username.isprintable()

    @staticmethod
    def password_digest(password, salt):
        return hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                              n=2**14, r=8, p=5, dklen=32, maxmem=32 * 1024**2).hex()

    def settings(self):
        account = self.account()
        credentials = self.credentials()
        return {'enabled': account['enabled'], 'username': account.get('username', ''),
                'keys': {scope: scope in credentials for scope in PANEL_CREDENTIALS}}

    def save_account(self, enabled, username=None, password=None):
        with self.lock:
            if type(enabled) is not bool:
                raise RequestError('Некорректные параметры входа')
            account = {'enabled': enabled, 'revision': secrets.token_hex(16)}
            if enabled:
                username = username.strip() if isinstance(username, str) else None
                if not self.valid_username(username):
                    raise RequestError('Укажите имя пользователя длиной от 1 до 64 символов')
                if (not isinstance(password, str) or not PANEL_PASSWORD_MIN <= len(password) <= PANEL_PASSWORD_MAX
                        or re.search(r'[\ud800-\udfff]', password)):
                    raise RequestError(f'Пароль должен содержать от {PANEL_PASSWORD_MIN} до {PANEL_PASSWORD_MAX} символов')
                salt = secrets.token_hex(16)
                account.update(username=username, salt=salt, digest=self.password_digest(password, salt))
            self.account_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            write_json(self.account_path, account)
            self.sessions.clear()
            self.failed.clear()
            return self.create_browser_session(account['revision'], time.monotonic())

    def create_browser_session(self, revision, now):
        self.sessions = {key: value for key, value in self.sessions.items()
                         if value[0] > now and value[1] == revision}
        if len(self.sessions) >= 64:
            del self.sessions[next(iter(self.sessions))]
        session = secrets.token_urlsafe(32)
        self.sessions[self.digest(session)] = (now + PANEL_SESSION_SECONDS, revision)
        return session

    def has_session(self, session, revision, now):
        if session and PANEL_TOKEN.fullmatch(session):
            entry = self.sessions.get(self.digest(session))
            return bool(entry and entry[0] > now and entry[1] == revision)
        return False

    def start_browser(self, session):
        with self.lock:
            account = self.account()
            now = time.monotonic()
            if account['enabled'] or self.has_session(session, account['revision'], now):
                return account['enabled'], None
            return False, self.create_browser_session(account['revision'], now)

    def login(self, username, password, peer):
        now = time.monotonic()
        with self.lock:
            account = self.account()
            if not account['enabled']:
                raise RequestError('Вход по паролю выключен', 409)
            self.failed = {key: value for key, value in self.failed.items() if value[1] > now}
            failures, end = self.failed.get(peer, (0, now + 60))
            if failures >= 8 or peer not in self.failed and len(self.failed) >= 512:
                raise RequestError('Слишком много попыток входа. Повторите через минуту.', 429)
            match = (isinstance(password, str) and PANEL_PASSWORD_MIN <= len(password) <= PANEL_PASSWORD_MAX
                     and not re.search(r'[\ud800-\udfff]', password)
                     and hmac.compare_digest(self.password_digest(password, account['salt']), account['digest']))
            if not match or username != account['username']:
                self.failed[peer] = (failures + 1, end)
                raise RequestError('Неверное имя пользователя или пароль', 401)
            self.failed.pop(peer, None)
            return self.create_browser_session(account['revision'], now)

    def scope(self, authorization, session):
        if authorization:
            scheme, _, token = authorization.partition(' ')
            if scheme.casefold() == 'bearer' and PANEL_TOKEN.fullmatch(token):
                data = self.credentials()
                digest = self.digest(token)
                for scope in PANEL_CREDENTIALS:
                    if hmac.compare_digest(digest, data.get(scope, '')):
                        return scope
            return None
        if session:
            with self.lock:
                if self.has_session(session, self.account()['revision'], time.monotonic()):
                    return 'browser'
        return None

    def logout(self, session):
        if session and PANEL_TOKEN.fullmatch(session):
            with self.lock:
                self.sessions.pop(self.digest(session), None)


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


def script_revision(script):
    return hashlib.sha256(script.encode('utf-8')).hexdigest()


def startup_script_mode(value):
    if value not in ('always', 'once'):
        raise RequestError('Выберите режим запуска скрипта')
    return value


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


LEGACY_ROLE_IDS = {'PE': 'pe', 'Ядро': 'core', 'P': 'core', 'Клиент': 'ce', 'CE': 'ce'}


def topology_role_id(node, role_ids):
    value = node.get('role')
    if value == '':
        return None
    explicit = LEGACY_ROLE_IDS.get(value, value)
    if explicit in role_ids:
        return explicit
    if node.get('kind', 'router') == 'router':
        inferred = LEGACY_ROLE_IDS.get((node.get('comment') or '').strip())
        if inferred in role_ids:
            return inferred
    return None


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


def chr_profile(value, kind):
    if kind != 'router' or not isinstance(value, str) or value not in CHR_PROFILES:
        raise RequestError('Выберите профиль оборудования MikroTik для CHR')
    return value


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


def archive_network_plan(value, ports):
    if not isinstance(value, dict) or not value.keys() <= set(map(str, ports)):
        raise ValueError('Некорректное описание сети CHR в архиве')
    result = {}
    for port, fields in value.items():
        if not isinstance(fields, dict) or not fields or not fields.keys() <= {'vlans', 'addresses'}:
            raise ValueError('Некорректное описание порта CHR в архиве')
        entry = {}
        if 'vlans' in fields:
            modes = fields['vlans']
            if not isinstance(modes, dict) or set(modes) != {'tagged', 'untagged'}:
                raise ValueError('Некорректное описание VLAN в архиве')
            entry['vlans'] = {}
            for mode, value in modes.items():
                numbers = set() if value == '' else vlan_numbers(value) if isinstance(value, str) and len(value) <= 20480 else None
                if numbers is None:
                    raise ValueError('Некорректные номера VLAN в архиве')
                entry['vlans'][mode] = vlan_ranges(numbers)
        if 'addresses' in fields:
            entry['addresses'] = comparison_addresses(fields['addresses'])
        result[port] = entry
    return result


def topology_site_name(value):
    if not isinstance(value, str):
        raise RequestError('Укажите название площадки')
    name = unicodedata.normalize('NFC', value).strip()
    if not 1 <= len(name) <= 48 or any(unicodedata.category(char).startswith('C') for char in name):
        raise RequestError('Введите название площадки длиной от 1 до 48 символов')
    return name


def site_coordinates(data):
    if not isinstance(data, dict) or any(type(data.get(axis)) is not int or not 0 <= data[axis] <= MAX_COORD
                                        for axis in ('x', 'y')):
        raise RequestError('Координаты вне рабочей области')
    return {'x': data['x'], 'y': data['y']}


def validate_sites(value):
    if not isinstance(value, list) or len(value) > MAX_DEVICES:
        raise RequestError('Некорректный список площадок')
    sites, parents, names = [], {}, set()
    for site in value:
        if not isinstance(site, dict):
            raise RequestError('Некорректная площадка')
        identifier, name, collapsed = site.get('id'), topology_site_name(site.get('name')), site.get('collapsed', False)
        parent = site.get('parent')
        if (not isinstance(identifier, str) or not re.fullmatch(r'[0-9a-f]{12}', identifier)
                or identifier in parents or (parent is not None and not isinstance(parent, str))
                or type(collapsed) is not bool):
            raise RequestError('Некорректный идентификатор или состояние площадки')
        if (parent, name.casefold()) in names:
            raise RequestError('Площадка с таким названием уже есть на этом уровне', 409)
        entry = {'id': identifier, 'name': name, 'collapsed': collapsed}
        if parent is not None:
            entry['parent'] = parent
        for field in ('position', 'viewOrigin'):
            if field in site:
                entry[field] = site_coordinates(site[field])
        if 'portalColumn' in site:
            column = site['portalColumn']
            if type(column) is not int or not 0 <= column <= MAX_COORD:
                raise RequestError('Некорректная позиция внешних переходов')
            entry['portalColumn'] = column
        if 'portals' in site:
            portals = site['portals']
            if (not isinstance(portals, dict) or len(portals) > MAX_DEVICES
                    or any(not isinstance(key, str) or not re.fullmatch(r'[1-9][0-9]{0,2}', key)
                           or int(key) > MAX_SLOTS for key in portals)):
                raise RequestError('Некорректный список внешних переходов')
            entry['portals'] = {key: site_coordinates(position) for key, position in portals.items()}
        sites.append(entry)
        parents[identifier] = parent
        names.add((parent, name.casefold()))
    for identifier in parents:
        seen = set()
        while identifier is not None:
            if identifier not in parents or identifier in seen:
                raise RequestError('Выберите существующую родительскую площадку без циклов')
            seen.add(identifier)
            identifier = parents[identifier]
    return sites


def site_subtree(sites, identifier):
    children = {}
    for site in sites:
        children.setdefault(site.get('parent'), []).append(site['id'])
    pending = [identifier]
    found = set()
    while pending:
        current = pending.pop()
        if current not in found:
            found.add(current)
            pending.extend(children.get(current, ()))
    return found


def site_portal_layout(site, links, member_ids, port_counts):
    remote = Counter()
    for link in links:
        first, second = link['a'][0], link['b'][0]
        if (first in member_ids) != (second in member_ids):
            remote[second if first in member_ids else first] += 1
    portals = dict(site.get('portals', {}))
    occupied = []
    for key, point in portals.items():
        count = remote.get(int(key), port_counts.get(int(key), 1))
        occupied.append((point['x'], point['y'], point['y'] + 63 + 23 * count))
    column = site['portalColumn']
    step = 228 if column < MAX_COORD // 2 else -228
    for slot, count in sorted(remote.items()):
        if str(slot) in portals:
            continue
        height = 63 + 23 * count
        for x in range(column, MAX_COORD + 1 if step > 0 else -1, step):
            y = 58
            for other_x, top, bottom in sorted(occupied, key=lambda span: span[1]):
                if abs(other_x - x) < 220 and y < bottom + 21 and y + height + 21 > top:
                    y = bottom + 21
            if y + height <= MAX_COORD:
                break
        portals[str(slot)] = {'x': x, 'y': min(MAX_COORD, y)}
        occupied.append((x, y, y + height))
    if portals:
        site['portals'] = portals


def site_layout(sites, nodes, links):
    indexed = {site['id']: (index, site) for index, site in enumerate(sites)}
    scopes = {site['id']: site_subtree(sites, site['id']) for site in sites}
    members = {identifier: [node for node in nodes if node.get('site') in scope]
               for identifier, scope in scopes.items()}
    port_counts = {node['id']: len(node['ports']) for node in nodes}

    def anchor(site):
        if 'position' not in site:
            index, _ = indexed[site['id']]
            parent = indexed.get(site.get('parent'))
            base = anchor(parent[1]) if parent else {'x': 0, 'y': 0}
            site['position'] = {axis: min((node[axis] for node in members[site['id']]),
                                          default=min(MAX_COORD, base[axis] + 72 + 28 * (index % 12)))
                                for axis in ('x', 'y')}
        return site['position']

    for site in sites:
        anchor(site)
    for site in sites:
        identifier = site['id']
        points = [indexed[key][1]['position'] for key in scopes[identifier]] + members[identifier]
        origin = site.get('viewOrigin', site['position'])
        # Expand the view to the left or top when needed, without re-centring it on edits.
        site['viewOrigin'] = {axis: min(origin[axis], min(point[axis] for point in points) + margin)
                              for axis, margin in (('x', 42), ('y', 58))}
        x = site['viewOrigin']['x']
        site.setdefault('portalColumn', min(MAX_COORD, max(440, max((node['x'] for node in members[identifier]), default=x) - x + 346)))
        site_portal_layout(site, links, {node['id'] for node in members[identifier]}, port_counts)


def archive_graph(data):
    if not isinstance(data, dict):
        raise ArchiveError('В архиве отсутствует схема')
    source_nodes, source_links, next_id = (data.get(key) for key in ('nodes', 'links', 'next_id'))
    if (not isinstance(source_nodes, list) or len(source_nodes) > MAX_DEVICES
            or not isinstance(source_links, list) or len(source_links) > MAX_DEVICES * MAX_PORTS // 2
            or type(next_id) is not int or not 1 <= next_id <= MAX_SLOTS + 1):
        raise ArchiveError('Некорректная схема стенда')
    try:
        sites = validate_sites(data.get('sites', []))
    except RequestError as exc:
        raise ArchiveError(str(exc)) from exc
    site_ids = {site['id'] for site in sites}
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
        if 'chr_profile' in source:
            try:
                node['chr_profile'] = chr_profile(source['chr_profile'], kind)
            except RequestError as exc:
                raise ArchiveError(str(exc)) from exc
        if 'site' in source:
            if not isinstance(source['site'], str) or source['site'] not in site_ids:
                raise ArchiveError('В архиве устройство ссылается на отсутствующую площадку')
            node['site'] = source['site']
        if 'comment' in source:
            node['comment'] = validate_comment(source['comment'])
        if 'role' in source:
            role = source['role']
            if not isinstance(role, str) or not re.fullmatch(r'[\w .-]{0,40}', role):
                raise ArchiveError('Некорректная роль устройства в архиве')
            node['role'] = role
        if kind == 'router':
            management = source.get('management')
            if type(management) is not int or not 2 <= management <= MAX_PORTS + 1:
                raise ArchiveError('В архиве отсутствует порт управления CHR')
            node['management'] = management
            try:
                node.update(chr_resources(source))
                if 'network_plan' in source:
                    node['network_plan'] = archive_network_plan(source['network_plan'], ports)
            except (RequestError, ValueError) as exc:
                raise ArchiveError(str(exc)) from exc
            if 'routeros_version' in source:
                version = source['routeros_version']
                if not valid_version(version):
                    raise ArchiveError('В архиве указана некорректная версия RouterOS CHR')
                node['routeros_version'] = version
            if 'script' in source:
                node['script'] = validate_script(source['script'])
            if 'script_mode' in source:
                try:
                    node['script_mode'] = startup_script_mode(source['script_mode'])
                except RequestError as exc:
                    raise ArchiveError(str(exc)) from exc
            if 'config' in source:
                config = source['config']
                if (not isinstance(config, str) or not re.fullmatch(r'[A-Za-z0-9_-]+\.rsc', config)
                        or not (ASSET / 'configs' / config).is_file()):
                    raise ArchiveError('Архив ссылается на отсутствующий шаблон RouterOS')
                node['config'] = config
        if kind == 'pc':
            node['network'] = pc_network(source.get('network', PC_NETWORK))
        if kind == 'physical' and source.get('address'):
            try:
                node['address'] = device_address(source['address'])
            except ValueError as exc:
                raise ArchiveError('Некорректный адрес физического устройства') from exc
        if kind == 'nat' and 'nat' in source:
            try:
                node['nat'] = nat_settings(source['nat'])
            except ValueError as exc:
                raise ArchiveError(str(exc)) from exc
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
        kinds = {nodes[endpoint[0]]['kind'] for endpoint in (first, second)}
        if 'physical' in kinds and kinds != {'physical', 'switch'}:
            raise ArchiveError('Физическое устройство подключается через коммутатор')
        enabled = link.get('enabled', True)
        if type(enabled) is not bool:
            raise ArchiveError('Некорректное состояние кабеля в архиве')
        identifiers.add(identifier)
        cable = {'id': identifier, 'a': first, 'b': second}
        if not enabled:
            cable['enabled'] = False
        if 'profile' in link:
            try:
                profile = link_profile(link['profile'])
            except ValueError as exc:
                raise ArchiveError(str(exc)) from exc
            if any(profile.values()):
                cable['profile'] = profile
        links.append(cable)
    graph = {'nodes': list(nodes.values()), 'links': links, 'next_id': next_id}
    if sites:
        node_ids = set(map(str, nodes))
        if any(not site.get('portals', {}).keys() <= node_ids for site in sites):
            raise ArchiveError('Внешний переход ссылается на отсутствующее устройство')
        site_layout(sites, graph['nodes'], graph['links'])
        graph['sites'] = sites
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
        self.archive_staging = self.catalog / '.pending'
        self.archive_staging.mkdir(mode=0o700, exist_ok=True)
        if self.archive_staging.is_symlink():
            raise RuntimeError('Invalid configuration staging directory')
        for path in self.archive_staging.glob('save-*.zip'):
            path.unlink(missing_ok=True)
        self.catalog_names = self.catalog / '.names.json'
        self.catalog_lock = threading.Lock()
        self.lock = threading.RLock()
        self.archive_active = False
        self.managed_archive = False
        self.project_instance = secrets.token_hex(12)
        self.configuration_plan_key = secrets.token_bytes(32)
        self.configuration_jobs = {}
        self.topology_drafts = {}
        self.physical_inventory_path = state / 'physical-monitor.json'
        self.physical_profiles_path = state / 'physical-profiles.json'
        self.physical_socket = Path(os.environ.get('LAB_PHYSICAL_MONITOR_SOCKET', str(MONITOR_SOCKET)))
        self.physical_results = {}
        self.physical_probe = threading.Lock()
        self.archive_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='configuration-save')
        self.image_lock = threading.Lock()
        self.linux_image_lock = threading.Lock()
        self.diagnostic_key_lock = threading.Lock()
        self.diagnostic_key = state / 'diagnostic-ssh'
        self.diagnostic_slots = threading.BoundedSemaphore(4)
        self.chr = ChrCatalog(self.state, (self.legacy_image, self.state / IMAGE_FILE, *([image] if image else [])))
        self.package_installs = {}
        self.package_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='chr-install')
        self.runs = {}
        self.cpu_sample = None
        self.wave = None
        self.children = set()
        self.carriers = {}
        if self.graph_path.exists():
            self.graph = json.loads(self.graph_path.read_text())
        else:
            self.graph = json.loads((ASSET / 'topology.json').read_text())
            write_json(self.graph_path, self.graph)
        for node in self.graph['nodes']:
            normalize_ports(node)
        if self.graph.get('sites'):
            self.graph['sites'] = validate_sites(self.graph['sites'])
            site_layout(self.graph['sites'], self.graph['nodes'], self.graph['links'])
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
        clouds = {node['id']: (self.path(node['id'], 'qmp'), nat_settings(node.get('nat', NAT_DEFAULT)))
                  for node in self.graph['nodes'] if node.get('kind') == 'nat'}
        physical = {node['id'] for node in self.graph['nodes'] if node.get('kind') == 'physical'}
        links = [link for link in self.graph['links'] if not physical.intersection((link['a'][0], link['b'][0]))]
        uplinks = {node['id']: node['uplink'] for node in self.graph['nodes']
                   if node['id'] in switches and node.get('uplink') and UPLINK_NAME.fullmatch(node['uplink'])}
        self.fabric.call(self.fabric.patch(links, switches, clouds, retain_captures, uplinks))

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
                attached.update(slot for slot, status in nat.items() if status['status'] == 'running')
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
        if self.managed_archive:
            self.require_archive_idle()
        if graph.get('sites'):
            sites = [dict(site) for site in graph['sites']]
            site_layout(sites, graph['nodes'], graph['links'])
            graph = {**graph, 'sites': sites}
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

    def lookup_site(self, identifier):
        for site in self.graph.get('sites', []):
            if site['id'] == identifier:
                return site
        raise RequestError('Площадка не найдена', 404)

    def save_site(self, identifier, data, *, delete=False):
        with self.lock:
            self.require_archive_idle()
            previous = self.lookup_site(identifier) if identifier else None
            sites = list(self.graph.get('sites', []))
            nodes = self.graph['nodes']
            if delete:
                parent = previous.get('parent')
                sites = [{**site, 'parent': parent} if site.get('parent') == identifier else site
                         for site in sites if site is not previous]
                nodes = [self.place_node_in_site(node, parent) if node.get('site') == identifier else node for node in nodes]
            else:
                site = dict(previous) if previous else {'id': secrets.token_hex(6), 'collapsed': False}
                if 'name' in data or previous is None:
                    site['name'] = topology_site_name(data.get('name'))
                if 'parent' in data:
                    site['parent'] = data['parent']
                if 'collapsed' in data:
                    if type(data['collapsed']) is not bool:
                        raise RequestError('Некорректное состояние площадки')
                    site['collapsed'] = data['collapsed']
                if 'ids' in data:
                    ids = data['ids']
                    if not isinstance(ids, list):
                        raise RequestError('Выберите устройства площадки')
                    members = self.lookup_selection(ids) if ids else []
                    if any(node.get('site') not in (None, site['id'], site.get('parent')) for node in members):
                        raise RequestError('Сначала снимите назначение устройства с другой площадки', 409)
                    selected = {node['id'] for node in members}
                    updated = []
                    for node in nodes:
                        if node['id'] in selected:
                            updated.append(self.place_node_in_site(node, site['id']))
                        elif node.get('site') == site['id']:
                            updated.append(self.place_node_in_site(node, site.get('parent')))
                        else:
                            updated.append(node)
                    nodes = updated
                sites = [site if item is previous else item for item in sites] if previous else [*sites, site]
            sites = validate_sites(sites)
            self.commit({**self.graph, 'sites': sites, 'nodes': nodes})

    @staticmethod
    def place_node_in_site(node, identifier):
        if identifier is not None:
            return {**node, 'site': identifier}
        return {key: value for key, value in node.items() if key != 'site'}

    def move_site(self, identifier, delta):
        if (not isinstance(delta, dict)
                or any(type(delta.get(axis)) is not int or abs(delta[axis]) > MAX_COORD for axis in ('x', 'y'))):
            raise RequestError('Координаты вне рабочей области')
        with self.lock:
            self.require_archive_idle()
            self.lookup_site(identifier)
            sites = self.graph['sites']
            subtree = site_subtree(sites, identifier)

            def translated(position):
                return site_coordinates({axis: position[axis] + delta[axis] for axis in ('x', 'y')})

            moved = [{**site, 'position': translated(site['position']),
                      'viewOrigin': {axis: max(0, min(MAX_COORD, site['viewOrigin'][axis] + delta[axis])) for axis in ('x', 'y')}}
                     if site['id'] in subtree else site for site in sites]
            nodes = [{**node, **translated(node)} if node.get('site') in subtree else node for node in self.graph['nodes']]
            self.commit({**self.graph, 'sites': moved, 'nodes': nodes})

    def move_site_portal(self, identifier, remote, data):
        position = site_coordinates(data)
        with self.lock:
            self.require_archive_idle()
            site = self.lookup_site(identifier)
            target = self.lookup(remote)
            sites = self.graph['sites']
            subtree = site_subtree(sites, identifier)
            members = {node['id'] for node in self.graph['nodes'] if node.get('site') in subtree}
            attached = any((remote == link['a'][0] and link['b'][0] in members)
                           or (remote == link['b'][0] and link['a'][0] in members) for link in self.graph['links'])
            if target.get('site') in subtree or not attached:
                raise RequestError('Внешний переход больше не связан с площадкой', 409)
            portals = {**site.get('portals', {}), str(remote): position}
            updated = [{**item, 'portals': portals} if item is site else item for item in sites]
            self.commit({**self.graph, 'sites': updated})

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

    def delete_role(self, identifier, data):
        with self.lock:
            roles = self.graph.get('roles', DEFAULT_ROLES)
            role = next((role for role in roles if role['id'] == identifier), None)
            if role is None:
                raise RequestError('Роль не найдена', 404)
            role_ids = {role['id'] for role in roles}
            targets = [node for node in self.graph['nodes'] if topology_role_id(node, role_ids) == identifier]
            expected = [{'id': node['id'], 'name': node['name']} for node in targets]
            if data.get('expectedRole') != role or data.get('expectedDevices') != expected:
                raise RequestError('Роль или список устройств изменились. Проверьте их перед удалением.', 409)
            target_ids = {node['id'] for node in targets}
            nodes = [{**node, 'role': ''} if node['id'] in target_ids else node for node in self.graph['nodes']]
            self.commit({**self.graph, 'nodes': nodes, 'roles': [item for item in roles if item['id'] != identifier]})

    def assign_role(self, slots, value):
        with self.lock:
            selected = self.lookup_selection(slots)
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

    def project_busy(self):
        return bool(self.children or any(run.status not in ('stopped', 'error') for run in self.runs.values())
                    or self.wave and self.wave['status'] == 'running'
                    or any(self.package_busy(slot) for slot in self.package_installs))

    def require_stopped(self):
        self.require_archive_idle()
        if self.project_busy():
            raise RequestError('Остановите все CHR и ПК перед сохранением или загрузкой стенда', 409)

    def require_archive_idle(self):
        if self.archive_active:
            raise RequestError(ARCHIVE_SAVING, 409)

    def begin_archive(self):
        with self.lock:
            self.require_stopped()
            graph = deepcopy(self.graph)
            self.archive_active = True
            return graph

    def archive(self, destination, name):
        graph = self.begin_archive()
        try:
            return create_archive(destination, graph, self.runtime, name)
        finally:
            with self.lock:
                self.archive_active = False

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
            self.require_archive_idle()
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
                self.path(slot, CHR_VERSION_FILE).unlink(missing_ok=True)
                self.path(slot, CHR_STARTUP_RECEIPT).unlink(missing_ok=True)
                sync_directory(self.runtime)
                if run:
                    run.installed_version = ''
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
                path = self.configuration_path(identifier, folder)
                with path.open('rb') as current, ZipFile(current) as archive:
                    details = describe(archive)
                    details['name'] = self.read_catalog_names().get(identifier, details['name'])
                    graph = archive_graph(archive_json(archive, 'topology.json', MAX_GRAPH))
                    details['bytes'] = os.fstat(current.fileno()).st_size
        except FileNotFoundError as exc:
            raise RequestError('Конфигурация не найдена', 404) from exc
        except (BadZipFile, ValueError, KeyError) as exc:
            raise ArchiveError('Не удалось прочитать схему сохранённой конфигурации') from exc
        nodes = [{key: value for key, value in node.items()
                  if key in ('id', 'name', 'kind', 'x', 'y', 'ports', 'role', 'comment', 'chr_profile')} for node in graph['nodes']]
        return {**details, 'title': graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'nodes': nodes,
                'links': graph['links'], 'roles': graph.get('roles', DEFAULT_ROLES)}

    def configuration_estimate(self):
        with self.lock:
            if self.project_busy():
                return {'estimatedBytes': None}
            current = self.graph
            graph = deepcopy(current)
        try:
            size = estimate_archive_size(graph, self.runtime)
        except RUNTIME_ERRORS:
            size = None
        with self.lock:
            return {'estimatedBytes': size if self.graph is current and not self.project_busy() else None}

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

    def configuration_save_plan(self):
        with self.lock:
            self.require_archive_idle()
            if (self.wave and self.wave['status'] == 'running'
                    or any(self.package_busy(slot) for slot in self.package_installs)
                    or any(run.status not in ('running', 'stopped', 'error') or run.configuration_busy
                           for run in self.runs.values())):
                raise RequestError('Дождитесь окончания запуска, остановки или обслуживания устройств.', 409)
            nodes = [{'id': node['id'], 'name': node['name'], 'kind': node.get('kind', 'router')}
                     for node in self.graph['nodes'] if self.status(node['id']) == 'running']
            instances = [self.runs[node['id']].instance_id for node in nodes]
            payload = json.dumps([self.graph, instances], sort_keys=True).encode()
            return {'nodes': nodes, 'plan': hmac.new(self.configuration_plan_key, payload, 'sha256').hexdigest()}

    def queue_configuration_save(self, name, folder, identifier, *, stop_plan=None):
        name = configuration_name(name)
        if not isinstance(identifier, str) or not re.fullmatch(r'[0-9a-f]{24}', identifier):
            raise RequestError('Некорректный идентификатор сохранения конфигурации')
        with self.lock:
            previous = self.configuration_jobs.get(identifier)
            if previous:
                if (previous['name'], previous['folder']) != (name, folder):
                    raise RequestError('Этот запрос сохранения уже используется', 409)
                return deepcopy(previous), None
            with self.catalog_lock:
                destination = self.configuration_path(identifier, folder)
                directory_stat = destination.parent.stat()
                if destination.exists():
                    with ZipFile(destination) as archive:
                        info = describe(archive)
                    if info['name'] != name:
                        raise RequestError('Этот запрос сохранения уже используется', 409)
                    return {'id': identifier, 'name': name, 'folder': folder, 'status': 'saved',
                            'entry': {'id': identifier, 'folder': folder, **info}}, None
            nodes = []
            if stop_plan is not None:
                plan = self.configuration_save_plan()
                if (not isinstance(stop_plan, str) or not re.fullmatch(r'[0-9a-f]{64}', stop_plan)
                        or not hmac.compare_digest(stop_plan, plan['plan'])):
                    raise RequestError('Состав или состояние стенда изменились. Проверьте список устройств заново.', 409)
                nodes = plan['nodes']
            if nodes:
                graph = deepcopy(self.graph)
                self.archive_active = self.managed_archive = True
            else:
                graph = self.begin_archive()
            job = {'id': identifier, 'name': name, 'folder': folder, 'status': 'saving',
                   'disksDone': 0, 'disksTotal': None, 'phase': 'stopping' if nodes else 'archiving',
                   'nodes': [{**node, 'stop': 'pending', 'restart': 'pending'} for node in nodes]}
            try:
                future = self.archive_worker.submit(self.run_configuration_save, job, graph, directory_stat)
            except RuntimeError:
                self.archive_active = self.managed_archive = False
                raise
            if len(self.configuration_jobs) >= ARCHIVE_SAVE_HISTORY:
                del self.configuration_jobs[next(iter(self.configuration_jobs))]
            self.configuration_jobs[identifier] = job
            return deepcopy(job), future

    def configuration_save_status(self, identifier):
        with self.lock:
            job = self.configuration_jobs.get(identifier)
            if job is None:
                raise RequestError('Запрос сохранения не найден', 404)
            return deepcopy(job)

    def wait_configuration_power(self, job, action, desired, timeout):
        deadline = time.monotonic() + timeout
        while True:
            with self.lock:
                pending = False
                for node in job['nodes']:
                    if node[action] != 'inProgress':
                        continue
                    slot = node['id']
                    status = self.status(slot)
                    if status == desired:
                        node[action] = 'done'
                        if action == 'restart':
                            run = self.runs[slot]
                            warning = run.script_error or run.management_error
                            if warning:
                                node.update(restart='warning', restartError=warning)
                    elif (status == 'error' or (action == 'restart' and status == 'stopped')
                          or self.closing.is_set() or time.monotonic() >= deadline):
                        node[action] = 'failed'
                        node[action + 'Error'] = self.runs[slot].error or (
                            'Устройство не остановилось вовремя.' if action == 'stop'
                            else 'Устройство не запустилось вовремя.')
                    else:
                        pending = True
            if not pending:
                return
            self.closing.wait(.25)

    def stop_configuration_nodes(self, job):
        with self.lock:
            for node in job['nodes']:
                if self.closing.is_set():
                    break
                try:
                    self.stop(node['id'], for_archive=True)
                    node['stop'] = 'inProgress'
                except (RequestError, *RUNTIME_ERRORS) as exc:
                    node.update(stop='failed', stopError=str(exc))
        self.wait_configuration_power(job, 'stop', 'stopped', 60)
        with self.lock:
            if self.closing.is_set() or self.project_busy() or any(node['stop'] != 'done' for node in job['nodes']):
                raise RequestError('Архив не записан: не удалось остановить все устройства из списка.', 409)

    def restart_configuration_nodes(self, job):
        with self.lock:
            job['phase'] = 'restarting'
            for node in job['nodes']:
                slot = node['id']
                if node['stop'] != 'done' or self.closing.is_set():
                    node['restart'] = 'skipped'
                    continue
                try:
                    self.start(slot, for_archive=True)
                    node['restart'] = 'inProgress'
                except (RequestError, *RUNTIME_ERRORS) as exc:
                    node.update(restart='failed', restartError=str(exc))
        self.wait_configuration_power(job, 'restart', 'running', 600)

    def run_configuration_save(self, job, graph, directory_stat):
        identifier, name, folder = (job[key] for key in ('id', 'name', 'folder'))
        result = {'status': 'failed', 'error': 'Операцию не удалось завершить. Проверьте диск и журнал панели.'}

        def progress(done, total):
            with self.lock:
                job.update(disksDone=done, disksTotal=total)

        try:
            if job['nodes']:
                self.stop_configuration_nodes(job)
                with self.lock:
                    job['phase'] = 'archiving'
            with tempfile.NamedTemporaryFile(dir=self.archive_staging, prefix='save-', suffix='.zip', delete=False) as file:
                path = Path(file.name)
                try:
                    info = create_archive(file, graph, self.runtime, name, progress=progress)
                    file.flush()
                    os.fsync(file.fileno())
                    with self.catalog_lock:
                        destination = self.configuration_path(identifier, folder)
                        current = destination.parent.stat()
                        if not os.path.samestat(directory_stat, current) or destination.exists():
                            raise RequestError('Папка сохранения изменилась. Выберите папку заново.', 409)
                        path.replace(destination)
                        try:
                            sync_directory(destination.parent)
                        except OSError:
                            destination.unlink(missing_ok=True)
                            raise
                finally:
                    path.unlink(missing_ok=True)
            entry = {'id': identifier, 'folder': folder, **info}
            result = {'status': 'saved', 'entry': entry}
            return entry
        except (ArchiveError, RequestError) as exc:
            result['error'] = str(exc)
            raise
        except OSError as exc:
            if exc.errno == errno.ENOSPC:
                result['error'] = 'Недостаточно места для сохранения конфигурации'
            elif exc.errno in (errno.EACCES, errno.EPERM, errno.EROFS):
                result['error'] = 'Нет доступа на запись архива конфигурации'
            logging.error('Configuration save %s failed: %s', identifier, exc)
            raise RequestError(result['error'], 500) from exc
        except Exception:
            logging.exception('Configuration save %s failed', identifier)
            raise
        finally:
            try:
                if job['nodes']:
                    self.restart_configuration_nodes(job)
            finally:
                with self.lock:
                    job.update(result, phase='done')
                    self.archive_active = self.managed_archive = False

    def save_configuration(self, name, folder=''):
        job, future = self.queue_configuration_save(name, folder, secrets.token_hex(12))
        return future.result() if future else job['entry']

    def load_configuration(self, identifier, folder='', checkpoint=None):
        try:
            file = self.configuration_path(identifier, folder).open('rb')
        except FileNotFoundError as exc:
            raise RequestError('Конфигурация не найдена', 404) from exc
        with file:
            return self.restore(file, checkpoint=checkpoint)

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

    def restore(self, file, *, checkpoint=None):
        with self.lock:
            self.require_stopped()
            original = self.graph
            original_version = self.project_reset_preview()['version'] if checkpoint is not None else None
        with tempfile.TemporaryDirectory(dir=self.state, prefix='.import-') as scratch:
            workspace = Path(scratch)
            graph = stage_archive(file, workspace, archive_graph)
            write_json(workspace / 'topology.json', graph)
            for path in (workspace / 'run').iterdir():
                with path.open('rb') as current:
                    os.fsync(current.fileno())
            sync_directory(workspace / 'run')
            sync_directory(workspace)
            saved = None
            if checkpoint is not None:
                with self.lock:
                    if self.graph is not original or self.project_reset_preview()['version'] != original_version:
                        raise RequestError('Текущий проект изменился. Повторите загрузку.', 409)
                saved = self.save_configuration(checkpoint)
                saved = {**saved, 'bytes': self.configuration_path(saved['id']).stat().st_size}
            with self.lock:
                self.require_stopped()
                if checkpoint is not None and (self.graph is not original
                                               or self.project_reset_preview()['version'] != original_version):
                    raise RequestError('Текущий проект изменился. Повторите загрузку.', 409)
                self.replace_project(graph, workspace)
            return saved

    def replace_project(self, graph, workspace, *, reset=False):
        transaction = self.state / RESTORE
        if transaction.exists():
            raise RequestError('Предыдущая загрузка ещё не завершена', 409)
        previous = self.graph
        active = (self.graph_path, self.runtime)
        removed = [self.state / name for name in PROJECT_BACKUPS if (self.state / name).exists()] if reset else []
        workspace.rename(transaction)
        sync_directory(self.state)
        try:
            self.fabric.call(self.fabric.patch([], set(), {}, retain_captures=True))
            for current in (*active, *removed):
                current.rename(transaction / ('previous-' + current.name))
            sync_directory(transaction)
            sync_directory(self.state)
            for current in active:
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
            self.patch_fabric(retain_captures=True)
            raise
        self.project_instance = secrets.token_hex(12)
        self.runs.clear()
        self.wave = None
        self.package_installs.clear()
        self.topology_drafts.clear()
        self.carriers.clear()
        self.fabric.call(self.fabric.clear_captures())
        self.wake_carrier.set()
        recover_restore(self.state)

    def project_reset_preview(self):
        with self.lock:
            inventory = {}
            for folder in ('run', *PROJECT_BACKUPS):
                for path in (self.state / folder).rglob('*'):
                    if path.is_file():
                        try:
                            info = path.stat()
                        except FileNotFoundError:
                            continue
                        inventory[path.relative_to(self.state).as_posix()] = (info.st_size, info.st_mtime_ns, info.st_ino)
            captures = self.fabric.call(self.fabric.capture_inventory())
            disks = {'chr': [], 'pc': []}
            backup_count = 0
            for path, (size, _, _) in inventory.items():
                if not path.startswith('run/'):
                    backup_count += 1
                elif path.endswith('.linux.qcow2'):
                    disks['pc'].append(size)
                elif path.endswith('.qcow2'):
                    disks['chr'].append(size)
            version = hashlib.sha256(json.dumps([self.graph, inventory, captures], sort_keys=True).encode()).hexdigest()
            return {
                'title': self.graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'version': version, 'blocked': self.project_busy(),
                'nodes': len(self.graph['nodes']), 'links': len(self.graph['links']),
                'roles': len(self.graph.get('roles', DEFAULT_ROLES)), 'backups': backup_count,
                'disks': {kind: {'count': len(sizes), 'bytes': sum(sizes)} for kind, sizes in disks.items()},
                'captures': {'count': len(captures), 'bytes': sum(captures.values())},
            }

    def reset_project(self, data):
        if data.get('confirmed') is not True:
            raise RequestError('Подтвердите очистку текущего проекта')
        with self.lock:
            self.require_archive_idle()
            if self.project_busy():
                raise RequestError('Остановите все CHR и ПК перед очисткой проекта', 409)
            if data.get('version') != self.project_reset_preview()['version']:
                raise RequestError('Текущий проект изменился. Проверьте данные и подтвердите очистку снова.', 409)
            graph = {'next_id': 1, 'nodes': [], 'links': [], 'roles': []}
            with tempfile.TemporaryDirectory(dir=self.state, prefix='.new-project-') as scratch:
                workspace = Path(scratch)
                (workspace / 'run').mkdir(mode=0o700)
                write_json(workspace / 'topology.json', graph)
                sync_directory(workspace / 'run')
                sync_directory(workspace)
                self.replace_project(graph, workspace, reset=True)
            return self.snapshot()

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
            profile_id = chr_profile(data['chr_profile'], kind) if 'chr_profile' in data else None
            profile = CHR_PROFILES[profile_id] if profile_id else {}
            if 'ports' not in data and profile:
                ports = profile['ports']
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
            if data.get('site') is not None:
                node['site'] = self.lookup_site(data['site'])['id']
            if 'comment' in data:
                node['comment'] = validate_comment(data['comment'])
            if 'role' in data:
                node['role'] = self.role_assignment(data['role'])
            if kind == 'router':
                node['management'] = MAX_PORTS + 1
                if profile_id:
                    node['chr_profile'] = profile_id
                node.update(chr_resources(profile | data))
                release = data.get('routeros_version', self.chr.default_version)
                if not valid_version(release):
                    raise RequestError('Выберите версию RouterOS CHR')
                if release != DEFAULT_VERSION and not self.chr.local(release):
                    raise RequestError(f'Сначала скачайте образ RouterOS {release} в каталоге', 409)
                node['routeros_version'] = release
            if kind == 'pc':
                node['network'] = PC_NETWORK.copy()
            if kind == 'nat' and 'nat' in data:
                node['nat'] = self.validate_nat_settings(data['nat'])
            self.commit({**self.graph, 'nodes': [*nodes, node], 'next_id': slot + 1})
            if kind in ('switch', 'nat'):
                self.patch_fabric()
                self.wake_carrier.set()
            return node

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
        script = validate_script(data['script']) if 'script' in data else None
        mode = startup_script_mode(data['scriptMode']) if 'scriptMode' in data else None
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
                if 'network_plan' in updated:
                    updated['network_plan'] = {key: fields for key, fields in updated['network_plan'].items() if int(key) in ports}
            if script is not None or mode is not None:
                run = self.runs.get(slot)
                if run and run.reservation:
                    raise RequestError('Дождитесь завершения поэтапной операции', 409)
                if node.get('kind', 'router') != 'router':
                    raise RequestError('Скрипт запуска доступен только для CHR')
                if script is not None:
                    current = node.get('script', '')
                    if script != current:
                        if 'scriptRevision' in data and data['scriptRevision'] != script_revision(current):
                            raise RequestError('Скрипт запуска уже изменён. Откройте редактор заново.', 409)
                        updated['script'] = script
                if mode is not None:
                    current_mode = node.get('script_mode', 'always')
                    if mode != current_mode:
                        if data.get('expectedScriptMode', current_mode) != current_mode:
                            raise RequestError('Режим запуска уже изменён. Откройте редактор заново.', 409)
                        updated['script_mode'] = mode
                if updated == node and set(data) <= {'script', 'scriptRevision', 'scriptMode', 'expectedScriptMode'}:
                    return
            if 'network' in data:
                if node.get('kind') != 'pc':
                    raise RequestError('Настройки IPv4 доступны только для тестового ПК')
                if self.status(slot) not in ('stopped', 'error'):
                    raise RequestError('Остановите ПК перед изменением настроек IPv4', 409)
                updated['network'] = pc_network(data['network'])
            if 'nat' in data:
                if node.get('kind') != 'nat':
                    raise RequestError('Настройки NAT доступны только облаку NAT')
                updated['nat'] = self.validate_nat_settings(data['nat'])
            nodes = [updated if item['id'] == slot else item for item in self.graph['nodes']]
            try:
                self.commit({**self.graph, 'nodes': nodes})
            except OSError as exc:
                if script is None and mode is None:
                    raise
                message = ('Недостаточно места для сохранения скрипта запуска' if exc.errno == errno.ENOSPC
                           else 'Не удалось записать скрипт запуска. Проверьте диск и права на каталог проекта.')
                raise RequestError(message, 500) from exc
            if node.get('kind') == 'switch' and 'ports' in data:
                self.patch_fabric()
            if node.get('kind') == 'nat' and 'nat' in data:
                self.patch_fabric()
                self.wake_carrier.set()

    @staticmethod
    def validate_nat_settings(value):
        try:
            settings = nat_settings(value)
            if settings['interface'] and settings['interface'] not in {entry['name'] for entry in nat_interfaces()}:
                raise ValueError('Исходящий интерфейс NAT недоступен')
            return settings
        except ValueError as exc:
            raise RequestError(str(exc)) from exc
        except (OSError, subprocess.SubprocessError) as exc:
            raise RequestError('Не удалось получить список интерфейсов NAT', 503) from exc

    def preview_rsc(self, slot, data):
        with self.lock:
            node = self.lookup(slot)
            if node.get('kind', 'router') != 'router':
                raise RequestError('Адаптация экспорта доступна только для CHR', 404)
            ports = tuple(node['ports'])
        return adapt_rsc(data.get('source'), ports, data.get('mapping', {}),
                         data.get('template', 'empty'), data.get('excludeHardware', True),
                         edited=data.get('edited'), diff=data.get('diff') is True)

    def preview_topology_import(self, data):
        manifest, scripts = data.get('manifest'), data.get('scripts', {})
        mappings = data.get('mappings', {})
        if not isinstance(manifest, dict) or set(manifest) - {'devices', 'links'}:
            raise RequestError('Выберите JSON черновика топологии с устройствами и связями')
        devices, links = manifest.get('devices'), manifest.get('links', [])
        if (not isinstance(devices, list) or not 1 <= len(devices) <= MAX_DEVICES
                or not isinstance(links, list) or len(links) > 512
                or not isinstance(scripts, dict) or len(scripts) > MAX_DEVICES
                or not isinstance(mappings, dict) or len(mappings) > MAX_DEVICES):
            raise RequestError('Некорректный список устройств, связей или файлов .rsc')
        rows = {}
        with self.lock:
            version = self.chr.default_version
        for item in devices:
            if not isinstance(item, dict) or set(item) - {'name', 'kind', 'ports', 'rsc', 'mapping'}:
                raise RequestError('Некорректная запись устройства в черновике')
            name, kind, count = item.get('name'), item.get('kind', 'router'), item.get('ports')
            if not isinstance(name, str) or not NAME.fullmatch(name) or name.lower() in rows:
                raise RequestError('Имена устройств в черновике должны быть допустимыми и уникальными')
            if kind not in ('router', 'switch', 'pc') or type(count) is not int or not 1 <= count <= PORT_LIMITS[kind]:
                raise RequestError('Некорректный тип устройства или количество портов')
            ports = list(range(1, count + 1))
            row = {'name': name, 'kind': kind, 'ports': ports}
            file = item.get('rsc')
            if file is not None:
                if kind != 'router' or not isinstance(file, str) or not DRAFT_RSC_FILE.fullmatch(file):
                    raise RequestError('Укажите имя файла .rsc без пути для устройства CHR')
                row['rsc'] = file
                mapping = mappings.get(name, item.get('mapping', {}))
                available = {f'ether{port}' for port in ports}
                if (not isinstance(mapping, dict) or len(mapping) > MAX_PORTS
                        or any(not isinstance(value, str) or value not in available for value in mapping.values())):
                    raise RequestError('Сопоставьте интерфейсы с портами данных CHR')
                try:
                    if file not in scripts:
                        raise RscError('Добавьте указанный файл .rsc')
                    row['adaptation'] = adapt_draft_rsc(scripts[file], ports, mapping)
                except RscError as exc:
                    row['error'] = str(exc)
                else:
                    result = row['adaptation']
                    targets = [mapping.get(entry['name'], entry['suggested']) for entry in result['interfaces']]
                    if result['importError']:
                        row['error'] = result['importError']
                    elif result['missing']:
                        row['error'] = 'Сопоставьте все интерфейсы экспорта'
                    elif len(set(targets)) != len(targets):
                        row['error'] = 'Несколько интерфейсов экспорта сопоставлены с одним портом CHR'
            if kind == 'router':
                row['version'] = version
            rows[name.lower()] = row

        def endpoint(value):
            if (not isinstance(value, list) or len(value) != 2 or not isinstance(value[0], str)
                    or value[0].lower() not in rows or type(value[1]) is not int):
                raise RequestError('Укажите устройство и номер порта на каждом конце связи')
            return rows[value[0].lower()]['name'], value[1]

        wires, confirmed_ports = [], Counter()
        for index, item in enumerate(links):
            if not isinstance(item, dict) or set(item) - {'a', 'b', 'uncertain'} or type(item.get('uncertain', False)) is not bool:
                raise RequestError('Некорректная запись связи в черновике')
            a, b = endpoint(item.get('a')), endpoint(item.get('b'))
            valid = a[0] != b[0] and all(port in rows[name.lower()]['ports'] for name, port in (a, b))
            uncertain = item.get('uncertain', False)
            wires.append({'id': index + 1, 'a': a, 'b': b, 'uncertain': uncertain, 'valid': valid})
            if valid and not uncertain:
                confirmed_ports.update((a, b))
        for wire in wires:
            wire['conflict'] = any(confirmed_ports[wire[key]] > (0 if wire['uncertain'] else 1) for key in ('a', 'b'))

        with self.lock:
            existing = {node['name'].lower() for node in self.graph['nodes']}
            for name in existing & rows.keys():
                rows[name]['error'] = 'Устройство с таким именем уже есть'
            token = secrets.token_hex(16)
            now = time.monotonic()
            self.topology_drafts = {key: draft for key, draft in self.topology_drafts.items() if draft[0] > now}
            if len(self.topology_drafts) >= 8:
                del self.topology_drafts[next(iter(self.topology_drafts))]
            self.topology_drafts[token] = (now + DRAFT_IMPORT_TTL, self.graph['next_id'], list(rows.values()), wires)
            return {'draft': token, 'devices': list(rows.values()), 'links': wires}

    def apply_topology_import(self, data):
        token, names, ids = (data.get(key) for key in ('draft', 'devices', 'links'))
        if (not isinstance(token, str) or not isinstance(names, list) or not 1 <= len(names) <= MAX_DEVICES
                or not all(isinstance(name, str) for name in names) or len(set(names)) != len(names)
                or not isinstance(ids, list) or len(ids) > 512 or not all(type(key) is int for key in ids)
                or len(set(ids)) != len(ids)):
            raise RequestError('Выберите устройства и связи для импорта')
        with self.lock:
            draft = self.topology_drafts.get(token)
            if not draft or draft[0] <= time.monotonic() or draft[1] != self.graph['next_id']:
                raise RequestError('Предпросмотр устарел. Повторите проверку файлов.', 409)
            graph = self.graph
            selected = [row for row in draft[2] if row['name'] in names]
            wires = [wire for wire in draft[3] if wire['id'] in ids]
            if len(selected) != len(names) or len(wires) != len(ids) or any(row.get('error') for row in selected):
                raise RequestError('Выберите доступные устройства и связи из предпросмотра')
            next_slot = graph['next_id']
            if len(graph['nodes']) + len(selected) > MAX_DEVICES or next_slot + len(selected) - 1 > MAX_SLOTS:
                raise RequestError('Достигнут предел размера этого стенда')
            first_y = max((node['y'] for node in graph['nodes'] if not node.get('site')), default=-140) + 220
            first_y = min(first_y, MAX_COORD - (len(selected) // 4) * 240)
            created = {}
            for index, row in enumerate(selected):
                name = self.device_name(row['name'])
                node = {'id': next_slot + index, 'name': name, 'kind': row['kind'], 'ports': row['ports'],
                        'x': 80 + (index % 4) * 235, 'y': first_y + (index // 4) * 240}
                if node['kind'] == 'router':
                    version = row['version']
                    if version != DEFAULT_VERSION and not self.chr.local(version):
                        raise RequestError('Образ RouterOS из предпросмотра недоступен', 409)
                    node.update(chr_resources({}), management=MAX_PORTS + 1, routeros_version=version)
                    if script := row.get('adaptation', {}).get('script', '').strip():
                        node.update(script=validate_script(script), script_mode='once')
                elif node['kind'] == 'pc':
                    node['network'] = PC_NETWORK.copy()
                created[name] = node
            cables, occupied = [], set()
            for wire in wires:
                a, b = wire['a'], wire['b']
                if not wire['valid'] or a[0] not in created or b[0] not in created:
                    raise RequestError('Связь требует двух выбранных устройств и доступных портов')
                if a in occupied or b in occupied:
                    raise RequestError('Несколько связей используют один порт')
                occupied.update((a, b))
                cables.append({'id': secrets.token_hex(6), 'a': [created[a[0]]['id'], a[1]],
                               'b': [created[b[0]]['id'], b[1]]})
            self.commit({**graph, 'next_id': next_slot + len(created), 'nodes': [*graph['nodes'], *created.values()],
                         'links': [*graph['links'], *cables]})
            del self.topology_drafts[token]
            if cables or any(node['kind'] == 'switch' for node in created.values()):
                self.patch_fabric(retain_captures=True)
                self.wake_carrier.set()
            return self.snapshot()

    def delete_nodes(self, slots):
        with self.lock:
            selected = {node['id'] for node in self.lookup_selection(slots)}
            if any(self.status(slot) not in ('stopped', 'error') or self.package_busy(slot) for slot in selected):
                raise RequestError('Сначала остановите устройства перед удалением', 409)
            nodes = [node for node in self.graph['nodes'] if node['id'] not in selected]
            links = [link for link in self.graph['links']
                     if link['a'][0] not in selected and link['b'][0] not in selected]
            graph = {**self.graph, 'nodes': nodes, 'links': links}
            if 'sites' in graph:
                removed = set(map(str, selected))
                graph['sites'] = [{**site, 'portals': {key: point for key, point in site['portals'].items() if key not in removed}}
                                  if site.get('portals', {}).keys() & removed else site for site in graph['sites']]
            self.commit(graph)
            for slot in selected:
                self.runs.pop(slot, None)
                self.package_installs.pop(slot, None)
            self.patch_fabric()
            self.wake_carrier.set()
            return sorted(selected)

    @staticmethod
    def physical_neighbor_topology(label, result):
        used_names = set()

        def node(name, fallback):
            base = re.sub(r'[^A-Za-z0-9_-]+', '-', name).strip('-_')[:21] or fallback
            unique = base
            sequence = 2
            while unique.lower() in used_names:
                suffix = f'-{sequence}'
                unique = base[:21 - len(suffix)] + suffix
                sequence += 1
            used_names.add(unique.lower())
            return {'name': unique, 'kind': 'router', 'ports': 1}

        def port_number(value):
            match = re.fullmatch(r'ether([1-9]\d?)', value)
            return int(match[1]) if match and int(match[1]) <= MAX_PORTS else 0

        def single_port(*labels):
            choices = set(filter(None, map(port_number, labels)))
            return choices.pop() if len(choices) == 1 else 0

        source = node(result['name'] or label, 'LLDP-Local')
        source_ports = set(filter(None, map(port_number, result['interfaces'])))
        source['ports'] = max(source_ports, default=1)
        peers, links, candidates = {}, [], set()
        groups = {'ethernet': [], 'tunnel': [], 'other': []}
        truncated = result['truncated']
        for index, row in enumerate(result['neighbors']):
            chassis = row.get('chassis', '')
            display_name = row.get('name') or chassis or row.get('address', '')
            port_id = row.get('portId', '')
            port_description = row.get('portDescription', '')
            observation = {'name': display_name, 'localPort': row['localDescription'] or row['localId'],
                           'remotePort': port_description or port_id, 'candidate': False}
            if 'address' in row:
                observation['address'] = row['address']
            category = row.get('category', 'ethernet')
            groups[category].append(observation)
            if category != 'ethernet':
                continue
            local = single_port(row['localId'], row['localDescription'])
            remote = single_port(port_id, port_description)
            # Do not merge two observations by system name when their chassis is unknown.
            identity = (row.get('chassisType'), chassis) if chassis else ('observation', index)
            if display_name and identity not in peers:
                if len(peers) < MAX_DEVICES - 1:
                    peers[identity] = node(display_name, f'LLDP-{index + 1}')
                else:
                    truncated = True
            peer = peers.get(identity)
            candidate = bool(peer and local in source_ports and remote)
            observation['candidate'] = candidate
            if peer:
                peer['ports'] = max(peer['ports'], remote)
            if candidate:
                observation.update(draftPeer=peer['name'], localPort=f'ether{local}', remotePort=f'ether{remote}')
                key = (local, peer['name'], remote)
                if key not in candidates:
                    candidates.add(key)
                    links.append({'a': [source['name'], local], 'b': [peer['name'], remote], 'uncertain': True})
        return {'neighbors': groups['ethernet'], 'tunnels': groups['tunnel'], 'other': groups['other'], 'truncated': truncated,
                'manifest': {'devices': [source, *peers.values()], 'links': links}}

    def physical_inventory(self, method, data=None):
        data = data or {}
        if not isinstance(data, dict):
            raise RequestError('Выберите физическое устройство из списка')
        action = data.get('action')
        collector = monitor_request('status', path=self.physical_socket) if method == 'GET' or action == 'save' else None
        with self.lock:
            path = self.physical_inventory_path
            try:
                devices = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
            except (OSError, ValueError) as exc:
                raise RequestError('Не удалось прочитать список физических устройств', 500) from exc
            if method == 'GET':
                return {'collector': collector, 'devices': [
                    {'address': address, 'name': name, 'result': self.physical_results.get(address)}
                    for address, name in devices.items()]}
            try:
                address = device_address(data.get('address'))
            except ValueError as exc:
                raise RequestError('Укажите IPv4 устройства управления') from exc
            if method == 'DELETE':
                if address not in devices:
                    raise RequestError('Физическое устройство не найдено', 404)
                del devices[address]
                write_json(path, devices)
                self.physical_results.pop(address, None)
                return {'ok': True}
            if action == 'save':
                name = data.get('name')
                if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64 or not name.isprintable():
                    raise RequestError('Укажите название устройства длиной до 64 символов')
                if collector['status'] != 'ok' or address not in collector['allowed']:
                    raise RequestError('Адрес не разрешён для коллектора SNMP', 409)
                if address not in devices and len(devices) >= MAX_TARGETS:
                    raise RequestError('Список физических устройств заполнен', 409)
                devices[address] = name.strip()
                write_json(path, devices)
                return {'ok': True}
            if action not in ('poll', 'lldp', 'mndp') or address not in devices:
                raise RequestError('Выберите физическое устройство из списка', 404)
            label = devices[address]
        if not self.physical_probe.acquire(blocking=False):
            raise RequestError('Дождитесь завершения текущего опроса SNMP', 409)
        try:
            result = monitor_request(action, address, path=self.physical_socket)
            if action in ('lldp', 'mndp'):
                if result['status'] != 'ok':
                    return result
                return {'status': 'ok', 'checkedAt': datetime.now(timezone.utc).isoformat(),
                        'sourceName': result['name'] or label, **self.physical_neighbor_topology(label, result)}
            result['checkedAt'] = datetime.now(timezone.utc).isoformat()
            with self.lock:
                last = self.physical_results.get(address, {})
                if result['status'] == 'ok':
                    result['lastSuccess'] = result['checkedAt']
                elif last.get('lastSuccess'):
                    result.update(lastSuccess=last['lastSuccess'], ports=last['ports'])
                if json.loads(self.physical_inventory_path.read_text(encoding='utf-8')).get(address):
                    self.physical_results[address] = result
            return result
        finally:
            self.physical_probe.release()

    def external_settings(self, slot, method, data=None):
        data = data or {}
        with self.lock:
            node = self.lookup(slot)
            kind = node.get('kind')
            if kind not in ('switch', 'physical'):
                raise RequestError('Настройки доступны для коммутатора и физического устройства', 404)
            if kind == 'switch':
                available = uplink_interfaces()
                if method == 'POST':
                    raise RequestError('Выберите аплинк в настройках коммутатора', 400)
                if method == 'PATCH':
                    name = data.get('uplink')
                    if not isinstance(name, str) or name and name not in available:
                        raise RequestError('Выберите подготовленный интерфейс аплинка')
                    edited = {**node}
                    if name:
                        edited['uplink'] = name
                    else:
                        edited.pop('uplink', None)
                    original = self.graph
                    self.commit({**original, 'nodes': [edited if item['id'] == slot else item
                                                        for item in original['nodes']]})
                    self.patch_fabric(retain_captures=True)
                    if name and self.fabric.uplink_status.get(slot) != 'connected':
                        state = self.fabric.uplink_status.get(slot)
                        self.commit(original)
                        self.patch_fabric(retain_captures=True)
                        raise RequestError('В сегменте уже есть аплинк' if state == 'conflict'
                                           else 'Интерфейс аплинка недоступен', 409)
                    self.wake_carrier.set()
                    node = edited
                return {'uplink': node.get('uplink', ''), 'interfaces': available,
                        'status': self.fabric.uplink_status.get(slot, 'off')}

            address = node.get('address', '')
            physical_port = [slot, 1]
            old_links = self.graph['links']
            connected = next((link for link in old_links if physical_port in (link['a'], link['b'])), None)
            peer = (connected['b'] if connected['a'] == physical_port else connected['a']) if connected else None
            profiles_path = self.physical_profiles_path
            profiles = json.loads(profiles_path.read_text(encoding='utf-8')) if profiles_path.exists() else {}
            if method == 'PATCH':
                try:
                    address = device_address(data.get('address'))
                    credentials = update_credentials(data.get('credentials', {}), profiles.get(address))
                except ValueError as exc:
                    raise RequestError(str(exc)) from exc
                collector = monitor_request('status', path=self.physical_socket)
                if collector['status'] != 'ok' or not collector.get('network'):
                    raise RequestError('Интерфейс управления физическими устройствами недоступен', 503)
                if not local_target(ipaddress.IPv4Interface(collector['network']), address):
                    raise RequestError('Адрес должен находиться в выделенной подсети управления')
                if address not in profiles and len(profiles) >= MAX_TARGETS and credentials:
                    raise RequestError('Достигнут предел профилей опроса', 409)
                occupied = next((item for item in self.graph['nodes']
                                 if item['id'] != slot and item.get('kind') == 'physical'
                                 and item.get('address') == address), None)
                if occupied:
                    raise RequestError('Физическое устройство с этим адресом уже на схеме', 409)
                selected = data.get('peer', peer)
                links = old_links
                if selected != peer:
                    links = [link for link in old_links if link is not connected]
                    if selected is not None:
                        self.endpoint(selected)
                        if self.lookup(selected[0]).get('kind') != 'switch':
                            raise RequestError('Подключите физическое устройство через коммутатор')
                        if any(selected in (link['a'], link['b']) for link in links):
                            raise RequestError('Порт коммутатора уже занят', 409)
                        links.append({'id': secrets.token_hex(6), 'a': selected, 'b': physical_port})
                    peer = selected
                old_graph = self.graph
                new_node = {**node, 'address': address}
                self.commit({**old_graph, 'links': links, 'nodes': [new_node if item['id'] == slot else item
                                                                     for item in old_graph['nodes']]})
                try:
                    if data.get('credentials'):
                        profiles[address] = credentials
                        write_json(profiles_path, profiles)
                except OSError:
                    self.commit(old_graph)
                    raise
            credentials = profiles.get(address)
            if method != 'POST':
                report = {'address': address, 'peer': peer, 'snmp': None, 'mndp': None,
                          'legacy': address != '' and credentials is None}
                for protocol, username in (('snmp', 'user'), ('mndp', 'username')):
                    if credentials and protocol in credentials:
                        profile = credentials[protocol]
                        report[protocol] = {key: profile[key] for key in (username, 'certificate_sha256')
                                            if key in profile}
                return report
        action = data.get('action')
        if action not in ('poll', 'mndp', 'lldp') or not address:
            raise RequestError('Сначала сохраните IPv4 и выберите вид опроса')
        if not self.physical_probe.acquire(blocking=False):
            raise RequestError('Дождитесь завершения текущего опроса', 409)
        try:
            result = monitor_request(action, address, path=self.physical_socket, credentials=credentials)
            if action != 'poll' and result['status'] == 'ok':
                return {'status': 'ok', **self.physical_neighbor_topology(node['name'], result)}
            return result
        finally:
            self.physical_probe.release()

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
                link = self.find_link(data)
                links = [item for item in links if item['id'] != data]
            else:
                first, second = self.endpoint(data.get('a')), self.endpoint(data.get('b'))
                if first[0] == second[0]:
                    raise RequestError('Выберите порты на двух разных устройствах')
                kinds = {self.lookup(endpoint[0]).get('kind', 'router') for endpoint in (first, second)}
                if 'physical' in kinds and kinds != {'physical', 'switch'}:
                    raise RequestError('Подключите физическое устройство через коммутатор')
                if any(first in (link['a'], link['b']) or second in (link['a'], link['b']) for link in links):
                    raise RequestError('Порт уже подключён. Сначала удалите существующий кабель.', 409)
                link = {'id': secrets.token_hex(6), 'a': first, 'b': second}
                links = [*links, link]
            self.commit({**self.graph, 'links': links})
            self.patch_fabric()
            self.wake_carrier.set()
            return link

    def find_link(self, identifier):
        for link in self.graph['links']:
            if link['id'] == identifier:
                return link
        raise RequestError('Соединение уже удалено', 404)

    def set_link_profile(self, identifier, data):
        try:
            profile = link_profile(data)
        except ValueError as exc:
            raise RequestError(str(exc)) from exc
        with self.lock:
            link = self.find_link(identifier)
            updated = link.copy()
            if any(profile.values()):
                updated['profile'] = profile
            else:
                updated.pop('profile', None)
            if link != updated:
                self.commit({**self.graph, 'links': [updated if item is link else item for item in self.graph['links']]})
                self.patch_fabric(retain_captures=True)

    def vlan_path(self, source, destination, vlan):
        if type(vlan) is not int or not 1 <= vlan <= 4094 or source == destination:
            raise RequestError('Выберите два устройства и VLAN от 1 до 4094')
        with self.lock:
            self.lookup(source)
            self.lookup(destination)
            graph = self.graph
            nodes = {node['id']: node for node in graph['nodes']}
            neighbors = {slot: [] for slot in nodes}
            for cable in sorted(graph['links'], key=lambda item: not item.get('enabled', True)):
                a, b = cable['a'], cable['b']
                neighbors[a[0]].append((a, b, cable))
                neighbors[b[0]].append((b, a, cable))
            paths, seen = deque([(source, [])]), {source}
            while paths:
                slot, path = paths.popleft()
                if slot == destination:
                    break
                for a, b, cable in neighbors[slot]:
                    if b[0] in seen or b[0] != destination and nodes[b[0]].get('kind', 'router') not in ('router', 'switch'):
                        continue
                    seen.add(b[0])
                    paths.append((b[0], [*path, (a, b, cable)]))
            else:
                return {'vlan': vlan, 'status': 'no_path', 'hops': [], 'firstIssue': None}
        if len(path) > 16:
            raise RequestError('Укажите участок пути не длиннее 16 кабелей')

        def observe(endpoint):
            slot, port = endpoint
            node = nodes[slot]
            info = {'device': node['name'], 'port': port, 'id': slot}
            kind = node.get('kind', 'router')
            if kind != 'router':
                return {**info, 'source': 'topology', 'status': 'transparent' if kind == 'switch' else 'endpoint'}
            try:
                observation = self.router_port_operation(slot, port, lambda router, mac: router.bridge_port_vlan(mac, vlan))
            except (RequestError, *RUNTIME_ERRORS):
                return {**info, 'source': 'topology', 'status': 'unknown'}
            return {**info, 'source': 'routeros', **observation}

        hops, first_issue, unknown = [], None, False
        previous = None
        for a, b, cable in path:
            left, right = observe(a), observe(b)
            states = {left['status'], right['status']}
            issue = None
            if not cable.get('enabled', True):
                issue = 'disabled_cable'
            elif 'inactive' in states or 'not_member' in states:
                issue = 'missing_membership'
            elif states == {'tagged', 'untagged'}:
                issue = 'tag_mismatch'
            elif any(side['status'] == 'untagged' and side.get('portSettings', {}).get('pvid') != vlan
                     for side in (left, right)):
                issue = 'pvid_mismatch'
            elif previous and previous.get('bridge') and left.get('bridge') and previous['bridge']['name'] != left['bridge']['name']:
                issue = 'different_bridges'
            if issue and first_issue is None:
                first_issue = {'link': cable['id'], 'reason': issue}
            unknown |= bool(states & {'unknown', 'not_bridged', 'mixed_membership'})
            hops.append({'link': cable['id'], 'enabled': cable.get('enabled', True), 'a': left, 'b': right, 'issue': issue})
            previous = right
        with self.lock:
            stale = self.graph is not graph
        return {'vlan': vlan, 'status': 'stale' if stale else 'break' if first_issue else 'unconfirmed' if unknown else 'consistent',
                'firstIssue': first_issue, 'hops': hops}

    def compare_chr_network(self, data, *, importing=False):
        slots = data.get('ids')
        if not isinstance(slots, list) or not 1 <= len(slots) <= 4:
            raise RequestError('Выберите от одного до четырёх CHR')
        with self.lock:
            nodes = self.lookup_selection(slots)
            if any(node.get('kind', 'router') != 'router' for node in nodes):
                raise RequestError('Сверка доступна только для CHR')
            graph = self.graph
            runs = {node['id']: self.runs.get(node['id']) for node in nodes}
            instances = {slot: run.instance_id if run else None for slot, run in runs.items()}
            states = {slot: run.status if run else None for slot, run in runs.items()}

        devices, rows = [], []
        for node in nodes:
            slot = node['id']
            macs = {port: self.data_mac(node, port) for port in node['ports']}
            try:
                observed = self.router_rest_operation(slot, lambda router, _: router.topology_network(macs),
                                                      instance_id=instances[slot])['ports']
            except RequestError:
                observed = {}
            devices.append({'id': slot, 'name': node['name'], 'available': bool(observed),
                            'unmappedPorts': [port for port in macs if port not in observed] if observed else [],
                            'unfilteredPorts': [port for port, entry in observed.items() if entry['vlans'] is None]})
            plan = node.get('network_plan', {})
            for port in node['ports']:
                configured, actual = plan.get(str(port), {}), observed.get(port, {})
                for category in ('vlans', 'addresses'):
                    before, after = configured.get(category), actual.get(category)
                    if before is None and (after is None or after == [] or after == {'tagged': '', 'untagged': ''}):
                        continue
                    status = ('unavailable' if after is None else 'unspecified' if before is None
                              else 'match' if before == after else 'different')
                    rows.append({'key': f'{slot}:{port}:{category}', 'id': slot, 'name': node['name'],
                                 'port': port, 'interface': actual.get('interface'), 'category': category,
                                 'before': before, 'after': after, 'status': status})

        revision = script_revision(json.dumps([instances, devices, rows], sort_keys=True, ensure_ascii=False))
        with self.lock:
            if self.graph is not graph or any(self.runs.get(slot) is not run or run and
                                               (run.instance_id != instances[slot] or run.status != states[slot])
                                               for slot, run in runs.items()):
                raise RequestError('Схема или состояние CHR изменились. Повторите сверку.', 409)
            if not importing:
                return {'devices': devices, 'rows': rows, 'revision': revision}
            if data.get('revision') != revision:
                raise RequestError('Данные изменились после предпросмотра. Повторите сверку.', 409)
            changes = data.get('changes')
            if not isinstance(changes, list) or not changes or any(not isinstance(key, str) for key in changes):
                raise RequestError('Выберите изменения для импорта в схему')
            candidates = {row['key']: row for row in rows if row['status'] in ('different', 'unspecified')}
            if len(set(changes)) != len(changes) or not set(changes) <= candidates.keys():
                raise RequestError('Выберите изменения для импорта в схему')
            self.require_archive_idle()
            plans = {}
            for key in changes:
                row = candidates[key]
                node = self.lookup(row['id'])
                if row['id'] not in plans:
                    plans[row['id']] = deepcopy(node.get('network_plan', {}))
                plans[row['id']].setdefault(str(row['port']), {})[row['category']] = row['after']
            self.commit({**graph, 'nodes': [{**node, 'network_plan': plans[node['id']]} if node['id'] in plans else node
                                           for node in graph['nodes']]})
            return {'imported': len(changes)}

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
                public = {key: value for key, value in node.items() if key != 'script'}
                if kind not in STARTABLE:
                    result = {**public, 'status': 'running'}
                    if kind == 'nat':
                        result.update(nat=nat_settings(node.get('nat', NAT_DEFAULT)),
                                      subnet=f'10.78.{slot}.0/24', gateway=f'10.78.{slot}.2')
                        result.update(nat.get(slot, {'status': 'error', 'error': 'Не удалось запустить выход через NAT'}))
                    if kind == 'physical':
                        result['status'] = 'stopped'
                    if kind == 'switch' and node.get('uplink'):
                        result['uplinkStatus'] = self.fabric.uplink_status.get(slot, 'unavailable')
                    nodes.append(result)
                    continue
                run = self.runs.get(slot)
                status = self.status(slot)
                result = {**public, 'status': status}
                if kind == 'router':
                    result['hasStartupScript'] = bool(node.get('script', '').strip())
                    result.setdefault('script_mode', 'always')
                    result.setdefault('routeros_version', DEFAULT_VERSION)
                    result.setdefault('memory_mib', CHR_MEMORY_MIB[0])
                    result.setdefault('vcpus', CHR_VCPUS[0])
                    installed = self.installed_chr_version(slot)
                    if installed:
                        result['installed_routeros_version'] = installed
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
                    if run.script_report:
                        result['scriptReport'] = run.script_report
                nodes.append(result)
            return {'title': self.graph.get('title', DEFAULT_TOPOLOGY_TITLE), 'nodes': nodes,
                    'links': self.graph['links'], 'roles': self.graph.get('roles', DEFAULT_ROLES),
                    'sites': self.graph.get('sites', []),
                    'projectInstance': self.project_instance, 'chrProfiles': CHR_PROFILES,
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
                if run.reservation is not None:
                    raise RequestError('Дождитесь завершения поэтапной операции', 409)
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
            self.require_archive_idle()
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
            self.require_archive_idle()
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
        return self.package_installs.get(slot, {}).get('status') in ('queued', 'downloading', 'uploading', 'restarting')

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

    def chr_disk_record(self, slot, kind):
        try:
            disk = self.path(slot, 'qcow2').stat()
            with self.path(slot, kind).open(encoding='utf-8') as file:
                cached = json.loads(file.read(512))
        except (OSError, ValueError):
            return {}
        if isinstance(cached, dict) and cached.get('device') == disk.st_dev and cached.get('inode') == disk.st_ino:
            return cached
        return {}

    def write_chr_disk_record(self, slot, kind, value):
        disk = self.path(slot, 'qcow2').stat()
        write_json(self.path(slot, kind), {**value, 'device': disk.st_dev, 'inode': disk.st_ino})

    def installed_chr_version(self, slot):
        run = self.runs.get(slot)
        if run and run.installed_version:
            return run.installed_version
        version = self.chr_disk_record(slot, CHR_VERSION_FILE).get('version')
        return version if valid_version(version) else None

    def remember_chr_version(self, slot, run, instance, version):
        with self.lock:
            if self.runs.get(slot) is not run or run.instance_id != instance or run.status not in ('running', 'starting'):
                return
            previous = self.installed_chr_version(slot)
            run.installed_version = version
            try:
                marker = self.path(slot, CHR_VERSION_FILE)
                if previous != version or not marker.is_file():
                    self.write_chr_disk_record(slot, CHR_VERSION_FILE, {'version': version})
            except OSError as exc:
                print(f'CHR {slot}: could not remember confirmed RouterOS version ({type(exc).__name__})', flush=True)

    def observe_console_chr_version(self, slot, run, console):
        instance = run.instance_id
        try:
            output = console.run(':put ("LAB-ROS-VERSION=" . [/system resource get version])', timeout=8)
        except RUNTIME_ERRORS:
            return
        for line in output.splitlines():
            if line.startswith('LAB-ROS-VERSION='):
                version = line.removeprefix('LAB-ROS-VERSION=').partition(' ')[0]
                if valid_version(version):
                    self.remember_chr_version(slot, run, instance, version)
                    return

    def router_package_inventory(self, slot):
        with self.lock:
            run = self.runs.get(slot)
            instance = run.instance_id if run else None
        result = ssh_diagnostic(REMOTE_PORTS['ssh'][1] + slot, self.diagnostic_key,
                                self.path(slot, 'ssh-known-hosts'), 'packages')
        if result['exitCode']:
            raise RuntimeError('Не удалось прочитать список установленных пакетов CHR')
        inventory = {}
        for line in result['output'].splitlines():
            fields = re.search(r'\bname=([a-z0-9-]+)\s+version=([a-z0-9.]+)\b', line)
            if fields and not re.match(r'^\s*\d+\s+[A-Z]*A[A-Z]*\s', line):
                inventory[fields[1]] = fields[2]
        if not valid_version(inventory.get('routeros')):
            raise RuntimeError('Не удалось определить фактическую версию RouterOS')
        if run:
            self.remember_chr_version(slot, run, instance, inventory['routeros'])
        return inventory

    def router_packages(self, slot, inventory=False):
        with self.lock:
            version = self.router_package_version(slot)
            run = self.runs.get(slot)
            installed_version = self.installed_chr_version(slot)
            can_install = bool(run and run.status == 'running' and 'ssh' in run.ports_ready
                               and not run.configuration_busy and not self.package_busy(slot))
            operation = dict(self.package_installs.get(slot, {}))
        installed = operation.get('installed')
        if inventory and can_install:
            try:
                versions = self.router_package_inventory(slot)
                installed = sorted(versions)
                installed_version = versions['routeros']
            except RUNTIME_ERRORS as exc:
                raise RequestError('Не удалось прочитать список установленных пакетов CHR', 409) from exc
        listing = self.chr.packages(installed_version or version, local_only=True)
        return {**listing, 'imageVersion': version, 'installedVersion': installed_version or None,
                'canInstall': can_install, 'operation': operation, 'installed': installed}

    def install_packages(self, slot, names, reboot, *, expected_version=None, upgrade_version=None):
        if reboot is not True:
            raise RequestError('Подтвердите перезагрузку CHR')
        upgrade = upgrade_version is not None
        names = [] if upgrade and names == [] else self.chr.validate_package_names(names)
        if 'routeros' in names:
            raise RequestError('Основной пакет RouterOS устанавливается только при обновлении версии')
        if expected_version is not None and not valid_version(expected_version):
            raise RequestError('Укажите ожидаемую версию установленной RouterOS')
        if upgrade:
            validate_router_upgrade(expected_version, upgrade_version)
        with self.lock, self.chr.lock:
            self.require_archive_idle()
            image_version = self.router_package_version(slot)
            run = self.runs.get(slot)
            if not run or run.status != 'running' or 'ssh' not in run.ports_ready:
                raise RequestError('Запустите CHR и дождитесь доступности SSH', 409)
            if run.configuration_busy:
                raise RequestError('Дождитесь завершения транзакции RouterOS', 409)
            if self.package_busy(slot):
                raise RequestError('На CHR уже выполняется установка пакетов', 409)
            if run.console and not run.console.closed:
                raise RequestError('Закройте консоль QEMU перед установкой пакетов', 409)
            current = self.installed_chr_version(slot) or image_version
            expected_version = expected_version or current
            if run.installed_version and run.installed_version != expected_version:
                raise RequestError('Фактическая версия RouterOS изменилась. Обновите список пакетов', 409)
            version = upgrade_version if upgrade else expected_version
            if upgrade:
                self.chr.require_version(version)
            elif any(not self.chr.package_path(version, name).is_file() for name in names):
                raise RequestError('Сначала скачайте выбранные пакеты этой версии', 409)
            job = {'status': 'queued', 'version': version, 'expectedVersion': expected_version, 'names': names,
                   'operation': 'upgrade' if upgrade else 'install'}
            self.package_installs[slot] = job
            self.package_worker.submit(self.install_packages_job, slot, version, job)
        return self.router_packages(slot)

    def install_packages_job(self, slot, version, job, *, prepared=None, expected_inventory=None):
        try:
            with self.lock:
                job['status'] = 'uploading'
                node = self.lookup(slot)
                run = self.runs[slot]
            installed = self.router_package_inventory(slot)
            if installed['routeros'] != job['expectedVersion']:
                raise RuntimeError('Фактическая версия RouterOS изменилась. Обновите список пакетов')
            if expected_inventory is not None and installed != expected_inventory:
                raise RuntimeError('Состав установленных пакетов изменился после предпросмотра')
            upgrade = job['operation'] == 'upgrade'
            names = (sorted((set(installed) - {'routeros'}) | set(job['names'])) if upgrade
                     else [name for name in job['names'] if name not in installed])
            if prepared is not None:
                filenames = [f'routeros-{version}.npk', *(f'{name}-{version}.npk' for name in names)]
                self.upload_and_reboot(slot, node, run, prepared, filenames, job)
            elif upgrade or names:
                with tempfile.TemporaryDirectory(dir=self.state, prefix='.npk-upload-') as scratch:
                    directory = Path(scratch)
                    if upgrade:
                        with self.lock:
                            job.update(status='downloading', names=names)
                        filenames = self.chr.stage_upgrade_packages(version, names, directory)
                        with self.lock:
                            job['status'] = 'uploading'
                    else:
                        with self.chr.lock:
                            files = [self.chr.package_path(version, name) for name in names]
                            for file in files:
                                os.link(file, directory / file.name)
                        filenames = [file.name for file in files]
                    self.upload_and_reboot(slot, node, run, directory, filenames, job)
            if upgrade or names:
                installed = self.wait_package_inventory(slot)
                if installed.get('routeros') != version or any(installed.get(name) != version for name in names):
                    raise RuntimeError('RouterOS не подтвердил установку всех выбранных пакетов')
            with self.lock:
                job.update(status='ready', installed=sorted(installed))
        except (*RUNTIME_ERRORS, HTTPException, BadZipFile, CatalogError) as exc:
            message = str(exc) if isinstance(exc, (RuntimeError, ValueError, CatalogError)) else 'Не удалось установить пакеты на CHR'
            with self.lock:
                job.update(status='failed', error=message)

    def wait_package_inventory(self, slot):
        deadline = time.monotonic() + 40
        while True:
            try:
                return self.router_package_inventory(slot)
            except RUNTIME_ERRORS:
                if time.monotonic() >= deadline or self.closing.wait(1):
                    raise

    def reboot_router(self, slot, node, run, console, job):
        with self.lock:
            self.path(slot, CHR_VERSION_FILE).unlink(missing_ok=True)
            run.installed_version = ''
            job['status'] = 'restarting'
            run.instance_id = secrets.token_hex(16)
        console.reboot(self.closing)
        extended = any(port > CHR_ROOT_PORTS for port in node['ports'])
        try:
            console.synchronize()
        except RUNTIME_ERRORS:
            if extended:
                raise
            return
        if extended:
            nics = {f'ether{port}': self.chr_data_nic(node, port) for port in node['ports']}
            nics['lab-mgmt'] = self.nic('nicmgmt', 'netmgmt', self.mac(slot, node['management']), 20)
            self.detect_chr_interfaces(slot, run, console, nics, extended=True)
        self.observe_console_chr_version(slot, run, console)

    def upload_and_reboot(self, slot, node, run, directory, filenames, job):
        password = self.path(slot, 'ready').read_text().strip()
        try:
            with RouterConsole(self.path(slot, 'serial'), password, login_timeout=25) as console:
                if filenames:
                    console.stage_packages(directory, filenames, REMOTE_PORTS['ssh'][1] + slot,
                                           self.diagnostic_key, self.path(slot, 'ssh-known-hosts'),
                                           self.diagnostic_public_key())
                self.reboot_router(slot, node, run, console, job)
        except (RuntimeError, ValueError) as exc:
            raise RuntimeError(str(exc).replace(password, '***') if password else str(exc)) from exc

    def router_diagnostics(self, slot, command):
        if not isinstance(command, str) or command not in DIAGNOSTIC_COMMANDS:
            raise RequestError('Выберите команду диагностики из списка')
        with self.lock:
            if self.lookup(slot).get('kind', 'router') != 'router':
                raise RequestError('SSH-диагностика доступна только для CHR', 404)
            run = self.runs.get(slot)
            if not run or run.status != 'running' or 'ssh' not in run.ports_ready:
                raise RequestError('SSH-диагностика доступна после запуска CHR и подготовки SSH', 409)
            if run.reservation is not None:
                raise RequestError('CHR зарезервирован для поэтапной операции', 409)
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

    def router_rest_operation(self, slot, operation, port=None, instance_id=None, exclusive=False, *, reservation=None):
        with self.lock:
            if self.managed_archive and exclusive:
                self.require_archive_idle()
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
            if run.reservation != reservation:
                raise RequestError('CHR зарезервирован для поэтапной операции', 409)
            mac = self.data_mac(node, port) if port is not None else None
            management_mac = self.mac(slot, node['management'])
            password = self.path(slot, 'ready').read_text(encoding='utf-8').strip()
            if not run.diagnostic_lock.acquire(blocking=False):
                raise RequestError('На этом CHR уже выполняется диагностика', 409)
            run.configuration_busy = exclusive or reservation is not None
        try:
            if not self.diagnostic_slots.acquire(blocking=False):
                raise RequestError('Слишком много запросов диагностики. Повторите попытку.', 429)
            try:
                router = RouterRest(WEB_PORTS['http'][1] + slot, password, management_mac=management_mac)
                result = operation(router, mac)
            finally:
                self.diagnostic_slots.release()
        except (*RUNTIME_ERRORS, HTTPException) as exc:
            raise RequestError('Не удалось получить подтверждение от RouterOS REST API', 502) from exc
        finally:
            with self.lock:
                run.configuration_busy = run.reservation is not None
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
            if self.runs.get(slot) is not run or run.status != 'running':
                return
            ready = web_ready | ({'ssh'} if ssh_ready else set())
            if run.ports_ready and not ready:
                run.installed_version = ''
            run.ports_ready = ready
            if run.webfig_disabled:
                return
            if len(web_ready) == 2:
                run.management_error = ''
            else:
                missing = '/'.join(protocol.upper() for protocol in ('http', 'https') if protocol not in web_ready)
                run.management_error = f'WebFig не отвечает по {missing}. Консоль доступна.'
            observe = 'http' in ready and not run.installed_version and not self.package_busy(slot)
            instance = run.instance_id
        if observe:
            try:
                result = self.router_rest_operation(slot, lambda router, _: {
                    'versions': router.view_rows('system/resource', 'version')}, instance_id=instance)
                versions = result['versions']
                if len(versions) == 1:
                    version = str(versions[0].get('version', '')).partition(' ')[0]
                    if valid_version(version):
                        self.remember_chr_version(slot, run, instance, version)
            except RequestError:
                pass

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

    @staticmethod
    def server_memory():
        entries = {}
        for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines():
            key, _, value = line.partition(':')
            if key in ('MemTotal', 'MemAvailable'):
                entries[key] = int(value.split()[0]) * 1024
        return entries['MemTotal'], entries['MemAvailable']

    def readiness(self):
        checks = []

        def record(component, status, detail=''):
            checks.append({'component': component, 'status': status, 'detail': detail})

        for tool in ('qemu-system-x86_64', 'qemu-img'):
            record(tool, 'ok' if shutil.which(tool) else 'error')
        kvm = os.access('/dev/kvm', os.R_OK | os.W_OK)
        record('KVM', 'ok' if kvm else 'warning', '' if kvm else 'TCG')
        with self.lock:
            versions = {node.get('routeros_version', DEFAULT_VERSION) for node in self.graph['nodes']
                        if node.get('kind', 'router') == 'router'}
        for version in sorted(versions or {self.chr.default_version}):
            record(f'CHR {version}', 'ok' if self.chr.local(version) else 'missing')
        free = shutil.disk_usage(self.state).free
        _, available = self.server_memory()
        record('Диск', 'ok' if free >= 1024**3 else 'warning', f'{free / 1024**3:.2f} GiB')
        record('Свободная память', 'ok' if available >= CHR_MEMORY_MIB[0] * 1024**2 else 'warning',
               f'{available // 1024**2} MiB')
        record('Виртуальная сеть', 'ok' if self.fabric.loop.is_running() else 'error')
        with self.mcp.lock:
            enabled = self.mcp.settings['enabled']
            configured = bool(self.mcp.settings['token_hash'])
        record('MCP', 'disabled' if not enabled else 'ok' if configured else 'error')
        try:
            inventory = json.loads(self.physical_inventory_path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            inventory = {}
        except (OSError, ValueError):
            inventory = None
        monitor = 'disabled'
        if inventory is None:
            monitor = 'error'
        elif inventory:
            collector = monitor_request('status', path=self.physical_socket)
            monitor = 'ok' if collector.get('status') == 'ok' else 'error'
        record('Мониторинг устройств', monitor)
        try:
            with urlopen(RELEASE_PAGE, timeout=3) as response:
                reachable = response.status == 200 and bool(response.read(1))
        except (OSError, HTTPException, ValueError):
            reachable = False
        record('Каталог MikroTik', 'ok' if reachable else 'warning')
        return {'checkedAt': datetime.now(timezone.utc).isoformat(), 'checks': checks}

    def resources(self):
        total, available = self.server_memory()
        cpu = [int(value) for value in Path('/proc/stat').read_text(encoding='ascii').splitlines()[0].split()[1:9]]
        ticks, idle = sum(cpu), cpu[3] + cpu[4]
        with self.lock:
            previous, self.cpu_sample = self.cpu_sample, (ticks, idle)
            processes = [(node['id'], node['name'], node.get('kind', 'router'), node.get('memory_mib', CHR_MEMORY_MIB[0]), run.process.pid)
                         for node in self.graph['nodes'] if (run := self.runs.get(node['id']))
                         and run.process and run.process.poll() is None]
        utilization = (round(100 * (1 - (idle - previous[1]) / (ticks - previous[0])), 1)
                       if previous and ticks > previous[0] else None)
        devices = []
        for slot, name, kind, ram, pid in processes:
            rss = None
            try:
                for line in Path(f'/proc/{pid}/status').read_text().splitlines():
                    if line.startswith('VmRSS:'):
                        rss = int(line.split()[1]) * 1024
                        break
            except OSError:
                pass
            configured = ram if kind == 'router' else LINUX_MEMORY_MIB if kind == 'linux' else None
            devices.append({'id': slot, 'name': name, 'configuredMiB': configured, 'rssBytes': rss})
        return {'source': 'linux-proc', 'totalBytes': total, 'availableBytes': available,
                'cpuPercent': utilization, 'devices': devices}

    def wave_status(self):
        with self.lock:
            return deepcopy(self.wave)

    def start_wave(self, slots, delay, minimum, *, resume=False):
        if (type(delay) is not int or not 0 <= delay <= 300 or type(minimum) is not int
                or not 0 <= minimum <= 1048576):
            raise RequestError('Укажите паузу 0–300 секунд и минимальную RAM в МиБ')
        with self.lock:
            if self.wave and self.wave['status'] == 'running':
                raise RequestError('Очередь запуска уже работает', 409)
            if resume:
                if not self.wave or self.wave['status'] != 'paused':
                    raise RequestError('Нет приостановленной очереди', 409)
                previous = self.wave
                slots = previous['remaining']
            else:
                previous = None
            nodes = self.lookup_selection(slots)
            if any(node.get('kind', 'router') != 'router' for node in nodes):
                raise RequestError('В очередь можно добавить только CHR')
            self.require_archive_idle()
            job = {'status': 'running', 'remaining': [node['id'] for node in nodes],
                   'started': list(previous['started']) if previous else [], 'delaySeconds': delay, 'minimumMiB': minimum}
            self.wave = job
            threading.Thread(target=self.run_wave, args=(job,), daemon=True, name='chr-start-wave').start()
            return self.wave_status()

    def run_wave(self, job):
        try:
            while not self.closing.is_set():
                with self.lock:
                    if job['status'] != 'running':
                        return
                    if not job['remaining']:
                        job.update(status='complete', current=None)
                        return
                    slot = job['remaining'][0]
                    node = self.lookup(slot)
                    required = max(job['minimumMiB'], node.get('memory_mib', CHR_MEMORY_MIB[0]))
                    available = self.server_memory()[1] // 1024**2
                    job.update(current=slot, availableMiB=available, requiredMiB=required)
                    phase = self.status(slot)
                    if phase in ('stopped', 'error'):
                        if available < required:
                            job.update(status='paused', reason='memory')
                            return
                        self.start(slot)
                deadline = time.monotonic() + 600
                while not self.closing.wait(.25):
                    with self.lock:
                        if job['status'] != 'running':
                            return
                        phase = self.status(slot)
                        if phase == 'running':
                            job['remaining'].pop(0)
                            job['started'].append(slot)
                            break
                        if phase in ('stopped', 'error', 'stopping') or time.monotonic() >= deadline:
                            job.update(status='paused', reason='boot')
                            return
                if job['remaining'] and self.closing.wait(job['delaySeconds']):
                    break
        except (RequestError, *RUNTIME_ERRORS, KeyError) as exc:
            with self.lock:
                job.update(status='paused', reason='operation')
            logging.warning('Start queue paused: %s', exc)
        finally:
            with self.lock:
                if job['status'] == 'running':
                    job.update(status='paused', reason='shutdown')

    def start(self, slot=None, *, for_archive=False):
        with self.lock:
            if not for_archive:
                self.require_archive_idle()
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
            command = self.qemu_command(node, disk, memory=LINUX_MEMORY_MIB, disk_bus='virtio')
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
            once_revision = script_revision(script) if script.strip() and node.get('script_mode') == 'once' else None
            already_applied = once_revision is not None and not fresh and (
                self.chr_disk_record(slot, CHR_STARTUP_RECEIPT).get('revision') == once_revision)
            apply_script = bool(script.strip()) and not already_applied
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
            needs_console = fresh or ports_changed or extended or apply_script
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
                        self.observe_console_chr_version(slot, run, console)
                        if apply_script:
                            try:
                                parts = script_parts(script, include_context=True)
                                commands = list(statements(script))
                                # An interrupted or failed import can leave changes on the disk.
                                self.path(slot, CHR_STARTUP_RECEIPT).unlink(missing_ok=True)
                                for index, (line, part, prefix) in enumerate(parts, 1):
                                    if run.cancelled.is_set():
                                        return
                                    with self.lock:
                                        run.phase = (f'Выполнение скрипта запуска ({index}/{len(parts)})'
                                                     if len(parts) > 1 else 'Выполнение скрипта запуска')
                                    try:
                                        version = re.match(r'(\d+)\.(\d+)', release)
                                        detailed = version is not None and tuple(map(int, version.groups())) >= (7, 16)
                                        console.import_script(part, 'lab-start.rsc', report_lines=detailed)
                                    except (OSError, RuntimeError) as exc:
                                        end = line + part.count('\n') - prefix - 1
                                        reported = exc.line if isinstance(exc, StartupImportError) else None
                                        failed = line + reported - prefix - 1 if reported else None
                                        source = next((item for item in commands if failed and item.line <= failed <=
                                                       item.line + item.text.rstrip('\n').count('\n')), None)
                                        first = source.line if source else line
                                        last = source.line + source.text.rstrip('\n').count('\n') if source else end
                                        remaining = last + 1 if source else (parts[index][0] if index < len(parts) else None)
                                        run.script_report = {'fromLine': first, 'toLine': last, 'exact': source is not None,
                                                             'routerResponse': exc.reason if isinstance(exc, StartupImportError) else 'transfer failed',
                                                             'remainingFromLine': remaining if remaining and remaining <= len(script.splitlines()) else None}
                                        raise RuntimeError(f'строки {first}–{last}: {run.script_report["routerResponse"]}') from exc
                            except (OSError, RuntimeError, RscError) as exc:
                                run.script_error = f'Скрипт запуска не выполнен: {exc}'
                            else:
                                if once_revision is not None:
                                    with self.lock:
                                        if not run.cancelled.is_set():
                                            try:
                                                self.write_chr_disk_record(slot, CHR_STARTUP_RECEIPT, {'revision': once_revision})
                                            except OSError:
                                                run.script_error = 'Скрипт выполнен, но результат не удалось сохранить. При следующем запуске он повторится.'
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

    def router_data_macs(self, slot, ports):
        with self.lock:
            node = self.lookup(slot)
            if node.get('kind', 'router') != 'router' or not ports <= set(node['ports']):
                raise RequestError('Выберите порт данных CHR', 404)
            return {port: self.data_mac(node, port) for port in ports}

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

    def stop(self, slot=None, *, for_archive=False):
        with self.lock:
            if self.managed_archive and not (for_archive or self.closing.is_set()):
                self.require_archive_idle()
            if self.wave and self.wave['status'] == 'running' and (slot is None or slot in self.wave['remaining']):
                self.wave.update(status='paused', reason='operator')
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
        self.archive_worker.shutdown(wait=True)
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
MCP_HTTP_VERSIONS = MCP_VERSIONS[:-1]
MCP_MONITORS = ('port-traffic', 'ethernet')
MCP_PATHS = ('/mcp', '/mcp/sse', '/mcp/messages')
MCP_CAPTURE_DOWNLOAD = re.compile(r'/mcp/pcap/([0-9a-f]{24})')
MCP_CAPTURE_TTL = 300
MCP_ROUTER_VIEW = {'enum': list(ROUTER_VIEWS)}
MCP_ROUTER_PAGE = {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50},
                   'offset': {'type': 'integer', 'minimum': 0, 'maximum': 100000}}
MCP_CHR_PORT = {'id': {'type': 'integer'}, 'port': {'type': 'integer', 'minimum': 1, 'maximum': MAX_CHR_PORTS}}
MCP_DIAGNOSTIC_WINDOW = {'seconds': {'type': 'integer', 'minimum': 1, 'maximum': DIAGNOSTIC_WINDOW_LIMIT},
                         'limit': {'type': 'integer', 'minimum': 1, 'maximum': DIAGNOSTIC_WINDOW_ROWS}}
MCP_P2_ID = {'id': {'type': 'integer'}}
MCP_P2_CONFIRMED = {'confirmed': {'type': 'boolean'}}
MCP_P2_OPTIONS = {'options': {'type': 'object'}}
MCP_P2_SECRET = {'secret': {'type': 'string', 'writeOnly': True, 'maxLength': 128}}
MCP_P2_MANAGED = {'name': {'type': 'string', 'pattern': P2_NAME.pattern},
                  'action': {'enum': list(P2_OBJECT_ACTIONS)}, **MCP_P2_OPTIONS, **MCP_P2_CONFIRMED}
MCP_P2_TOOL_NAMES = frozenset({
    'chr_p2_inventory', 'chr_export_rsc', 'chr_read_managed_file', 'chr_metrics', 'chr_passive_audit',
    'chr_vpn_client', 'chr_vpn_credential', 'chr_vpn_tunnel', 'chr_pki', 'chr_service_account',
    'chr_service_settings', 'chr_manage_file', 'chr_telemetry', 'chr_review_audit', 'chr_app_control',
})
P2_INVENTORY_TABLES = {
    'vpn': {'ppp/secret': 'name profile service disabled', 'interface/pppoe-client': 'name interface profile disabled running',
            'interface/ovpn-client': 'name connect-to port protocol certificate disabled running',
            'ip/ipsec/identity': 'peer auth-method disabled', 'interface/wireguard/peers': 'interface public-key last-handshake disabled',
            **{path: 'name local-address remote-address running disabled' for path in P2_TUNNELS.values()}},
    'access': {'certificate': 'name common-name issuer fingerprint trusted trust-store private-key expired',
               'user': 'name group address disabled', 'user/group': 'name policy',
               'ip/service': 'name address port disabled certificate'},
    'files': {'file': 'name size type last-modified'},
    'telemetry': {'tool/netwatch': P2_METRICS['checks'][1], 'snmp': 'enabled',
                  'snmp/community': 'name security addresses read-access write-access', 'ip/traffic-flow': 'enabled interfaces',
                  'ip/traffic-flow/target': 'dst-address port version',
                  'system/logging/action': 'name target remote remote-port', 'system/logging': 'topics action disabled'},
}
MCP_RADIUS_SCOPES = ('login', 'ppp')
MCP_PACKAGE_NAMES = {'type': 'array', 'maxItems': 32, 'uniqueItems': True, 'items': {'type': 'string'}}
MCP_FLEET_COMMAND = {'transactions': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'uniqueItems': True,
                   'items': {'type': 'string'}}, 'confirmed': {'type': 'boolean'}}
MCP_ROLLOUT_ID = {'type': 'string', 'pattern': '^[0-9a-f]{24}$'}
MCP_ROLLOUT_COMMAND = {'rollout': MCP_ROLLOUT_ID, 'confirmed': {'type': 'boolean'}}
MCP_ROLLOUT_CHECK_PROPERTIES = {'id': {'type': 'integer', 'description': 'CHR in the same rollout'},
                               'address': {'type': 'string', 'description': 'Literal data-plane IPv4 or IPv6 address'}}
MCP_ROLLOUT_CHECK = {'oneOf': [
    {'type': 'object', 'properties': {'type': {'const': 'ping'}, **MCP_ROLLOUT_CHECK_PROPERTIES},
     'required': ['type', 'id', 'address'], 'additionalProperties': False},
    {'type': 'object', 'properties': {'type': {'const': 'route'}, **MCP_ROLLOUT_CHECK_PROPERTIES,
                                     'table': {'type': 'string'}, 'prefix': {'type': 'string'}},
     'required': ['type', 'id', 'address', 'table', 'prefix'], 'additionalProperties': False},
]}
# Common response fields. REST can additionally expose browser-only metadata.
def response_fields(**fields):
    return {'type': 'object', 'properties': fields, 'required': list(fields)}


TOPOLOGY_RESPONSE = response_fields(
    title={'type': 'string'},
    nodes={'type': 'array', 'items': response_fields(id={'type': 'integer'}, name={'type': 'string'})},
    links={'type': 'array', 'items': {'type': 'object'}},
    roles={'type': 'array', 'items': {'type': 'object'}})
RESOURCE_RESPONSE = response_fields(
    source={'type': 'string'}, totalBytes={'type': 'integer'}, availableBytes={'type': 'integer'},
    cpuPercent={'type': ['number', 'null']},
    devices={'type': 'array', 'items': response_fields(
        id={'type': 'integer'}, name={'type': 'string'}, configuredMiB={'type': ['integer', 'null']},
        rssBytes={'type': ['integer', 'null']})})
WAVE_RESPONSE = response_fields(wave={'type': ['object', 'null']})
VLAN_FIELDS = {'source': {'type': 'integer'}, 'destination': {'type': 'integer'},
               'vlan': {'type': 'integer', 'minimum': 1, 'maximum': 4094}}
VLAN_RESPONSE = response_fields(vlan=VLAN_FIELDS['vlan'], status={'type': 'string'},
                                hops={'type': 'array', 'items': {'type': 'object'}},
                                firstIssue={'type': ['object', 'null']})
ARCHIVE_FIELDS = {'name': {'type': 'string'}, 'created': {'type': 'string'}, 'version': {'type': 'integer'}}
ARCHIVE_ENTRY = response_fields(id={'type': 'string'}, folder={'type': 'string'}, **ARCHIVE_FIELDS)
ARCHIVE_LIST = response_fields(configurations={'type': 'array', 'items': ARCHIVE_ENTRY},
                               folders={'type': 'array', 'items': {'type': 'string'}},
                               emptyFolders={'type': 'array', 'items': {'type': 'string'}})
ARCHIVE_PREVIEW = response_fields(**TOPOLOGY_RESPONSE['properties'], **ARCHIVE_FIELDS, bytes={'type': 'integer'})
ARCHIVE_JOB = response_fields(id={'type': 'string'}, status={'enum': ['saving', 'saved', 'failed']})
ARCHIVE_SAVE = {'type': 'object', 'oneOf': [ARCHIVE_ENTRY, ARCHIVE_JOB]}
DIAGNOSTIC_RESPONSE = response_fields(output={'type': 'string'}, truncated={'type': 'boolean'},
                                      exitCode={'type': 'integer'})
MCP_OUTPUTS = {'lab_list_archives': ARCHIVE_LIST, 'lab_preview_archive': ARCHIVE_PREVIEW,
               'lab_save_archive': ARCHIVE_SAVE, 'lab_link_state': TOPOLOGY_RESPONSE,
               'lab_routes': DIAGNOSTIC_RESPONSE, 'chr_inspect': DIAGNOSTIC_RESPONSE,
               'lab_topology': TOPOLOGY_RESPONSE, 'lab_resources': RESOURCE_RESPONSE,
               'lab_wave_status': WAVE_RESPONSE, 'lab_vlan_path': VLAN_RESPONSE}


MCP_READ_TOOLS = {
    'chr_p2_inventory': ('Read a page of VPN, PKI, files, service, telemetry or container records with public fields only.',
                         {**MCP_P2_ID, 'view': {'enum': ['vpn', 'access', 'files', 'telemetry', 'containers', 'apps', 'capabilities']},
                          **MCP_ROUTER_PAGE}),
    'chr_export_rsc': ('Create a sanitized RouterOS text export from allowed system or network fields.',
                       {**MCP_P2_ID, 'scope': {'enum': list(P2_EXPORTS)}}),
    'chr_read_managed_file': ('Read a bounded managed .txt or .rsc file and its SHA-256.',
                              {**MCP_P2_ID, 'name': {'type': 'string', 'pattern': P2_FILE_NAME.pattern}}),
    'chr_metrics': ('Read a page of resource, interface or Netwatch metrics, including health grouped by WAN VRF.',
                    {**MCP_P2_ID, 'view': {'enum': list(P2_METRICS)}, **MCP_ROUTER_PAGE}),
    'chr_passive_audit': ('Evaluate enabled services and SNMP policy without modifying the CHR.', MCP_P2_ID),
    'chr_maintenance_status': ('Read progress and per-stage verification of a CHR maintenance plan.',
                               {'maintenance': MCP_ROLLOUT_ID}),
    'chr_rollout_status': ('Read the progress, check results and rollback outcomes of a staged CHR rollout.',
                           {'rollout': MCP_ROLLOUT_ID}),
    'chr_policy_table': ('Read typed RouterOS settings and policy tables with stable IDs and record order for planning.',
                         {'id': {'type': 'integer'}, 'resource': {'enum': list(POLICY_TABLES)},
                          'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50},
                          'offset': {'type': 'integer', 'minimum': 0}}),
    'lab_topology': ('Read the lab topology and current device and cable states.', {}),
    'lab_resources': ('Read Linux guest/server memory, sampled CPU and individual emulator resident memory.', {}),
    'lab_wave_status': ('Read the current ordered CHR startup queue and its pause reason.', {}),
    'lab_vlan_path': ('Trace a candidate VLAN path across the current topology and identify likely bridge or trunk breaks.',
                      VLAN_FIELDS),
    'lab_interfaces': ('Read the configured Ethernet ports and their lab connections.', {'id': {'type': 'integer'}}),
    'lab_routes': ('Read IPv4 interface addresses or routes on a running CHR using SSH diagnostics.',
                   {'id': {'type': 'integer'}, 'view': {'enum': ['addresses', 'routes']}}),
    'lab_log': ('Read the tail of the device process log and its current status.', {'id': {'type': 'integer'}}),
    'chr_inventory': ('List CHRs with state, management readiness, imageVersion and the confirmed installedVersion (null if unknown).',
                      {}),
    'chr_inspect': ('Read live data from a running RouterOS 7 CHR. Choose a view for system, interfaces, addressing, '
                    'bridging, routing protocols, MPLS and VPNs, DHCP or firewall counters.',
                    {'id': {'type': 'integer'}, 'view': {'enum': list(DIAGNOSTIC_COMMANDS)}}),
    'chr_diagnostic': ('Run an allowlisted read-only print, one-shot monitor or sanitized export on a lab CHR. '
                       'Find valid targets in chr_catalog. Supply a data port only for monitor.',
                       {**MCP_CHR_PORT, 'operation': {'enum': ['print', 'monitor', 'export']},
                        'target': {'enum': sorted(set(DIAGNOSTIC_COMMANDS) | set(MCP_MONITORS) | set(P2_EXPORTS))}}),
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
    'chr_torch': ('Run RouterOS Torch on one lab data port for a bounded window. Returns the newest flow samples. '
                   'Use any, ICMP, TCP or UDP as the protocol filter. Torch temporarily disables FastPath/FastTrack.',
                   {**MCP_CHR_PORT, 'protocol': {'enum': list(TORCH_PROTOCOLS)}, **MCP_DIAGNOSTIC_WINDOW}),
    'chr_dns_probe': ('Resolve one A or AAAA record from a running CHR against the specified DNS server on port 53. '
                      'Optional vrf pins the query to a WAN VRF without retrying on the main table (RouterOS 7.21+). '
                      'Returns the address or a lookup failure status.',
                      {'id': {'type': 'integer'}, 'name': {'type': 'string', 'maxLength': 254},
                       'server': {'type': 'string', 'description': 'Literal IPv4 or IPv6 data-plane DNS server'},
                       'type': {'enum': ['A', 'AAAA']}, 'vrf': {'type': 'string', 'maxLength': 63,
                                                              'description': 'Existing dedicated RouterOS VRF'}}),
    'chr_bridge_port_vlan': ('Summarize bridge membership, PVID, filtering, and configured and current VLAN membership '
                             'for one CHR data port. Supply a VLAN ID or null to summarize the port.',
                             {**MCP_CHR_PORT, 'vlan': {'type': ['integer', 'null'], 'minimum': 1, 'maximum': 4094}}),
    'chr_log_summary': ('Count recent RouterOS log entries by topics without returning free-form log messages.',
                        {'id': {'type': 'integer'}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 50}}),
    'chr_log_entries': ('Read a page of recent RouterOS log events by topic. Messages are limited to network events.',
                        {'id': {'type': 'integer'}, 'topic': {'enum': ['', *LOG_TOPICS]}, **MCP_ROUTER_PAGE}),
    'chr_log_watch': ('Observe new RouterOS log events for a bounded window. An empty topic returns metadata for all topics. '
                      'Free-form messages are limited to an explicitly selected network topic.',
                      {'id': {'type': 'integer'}, 'topic': {'enum': ['', *LOG_TOPICS]}, **MCP_DIAGNOSTIC_WINDOW}),
    'chr_flow_summary': ('Summarize IPv4 connection tracking entries by protocol and TCP state without addresses.',
                         {'id': {'type': 'integer'}}),
    'chr_list_backups': ('List local disk backups for one CHR.', {'id': {'type': 'integer'}}),
    'chr_check_connection': ('Check SSH and REST on the management interfaces of a running lab CHR.',
                             {'id': {'type': 'integer'}}),
    'chr_fleet_versions': ('List CHR imageVersion and confirmed installedVersion separately, with the latest stable catalog version.', {}),
    'chr_version_changelog': ('Read the official MikroTik changelog for one RouterOS version in the catalog.',
                              {'version': {'type': 'string'}}),
    'chr_package_catalog': ('List official x86 extra packages for a RouterOS version, including local download status.',
                            {'version': {'type': 'string'}}),
    'chr_package_status': ('Read a lab CHR package inventory, imageVersion, confirmed installedVersion and latest maintenance job.',
                           {'id': {'type': 'integer'}}),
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
MCP_CAPTURE_FILTER = {'type': 'object', 'properties': {
    'protocol': {'enum': list(PCAP_FILTER_PROTOCOLS)},
    'vlan': {'type': 'integer', 'minimum': 1, 'maximum': 4094},
    'source': {'type': 'string', 'description': 'Source IP address or CIDR'},
    'destination': {'type': 'string', 'description': 'Destination IP address or CIDR'},
    'port': {'type': 'integer', 'minimum': 1, 'maximum': 65535, 'description': 'Either TCP or UDP port'},
    'sourcePort': {'type': 'integer', 'minimum': 1, 'maximum': 65535},
    'destinationPort': {'type': 'integer', 'minimum': 1, 'maximum': 65535},
}, 'additionalProperties': False}
MCP_POWER_TOOLS = {
    'lab_power': ('Start stopped devices or stop running devices in this lab. Set wave for ordered CHR startup; '
                  'resume-wave continues a paused queue using the supplied thresholds.',
                  {'ids': {'type': 'array', 'minItems': 1, 'maxItems': 64, 'items': {'type': 'integer'}},
                   'action': {'enum': ['start', 'stop', 'resume-wave']},
                   'wave': {'type': 'object', 'properties': {'delaySeconds': {'type': 'integer', 'minimum': 0, 'maximum': 300},
                                                             'minimumMiB': {'type': 'integer', 'minimum': 0, 'maximum': 1048576}},
                            'required': ['delaySeconds', 'minimumMiB'], 'additionalProperties': False}}),
    'lab_link_state': ('Enable or disable an existing cable in this lab.',
                       {'id': {'type': 'string'}, 'enabled': {'type': 'boolean'}}),
    'lab_capture_control': ('Start or stop a packet capture on one lab cable. Returns metadata only.',
                            {'id': {'type': 'string'}, 'action': {'enum': ['start', 'stop']}}),
    'lab_capture_filter': ('Count matching frames in the selected cable capture without changing it. '
                           'Filter by protocol, VLAN, IP/CIDR or TCP/UDP ports. An empty filter matches all frames.',
                           {'id': {'type': 'string'}, 'filter': MCP_CAPTURE_FILTER}),
    'lab_capture_export': ('Prepare a PCAP snapshot of the selected cable using the same filter as lab_capture_filter. '
                           'Download downloadPath from the MCP server with the same Bearer token.',
                           {'id': {'type': 'string'}, 'filter': MCP_CAPTURE_FILTER}),
}
MCP_DEVICE = {
    'type': 'object',
    'properties': {
        'name': {'type': 'string', 'pattern': NAME.pattern},
        'kind': {'enum': list(KINDS)},
        'ports': {'type': 'integer', 'minimum': 1, 'maximum': MAX_PORTS, 'description': 'Number of data ports'},
        'x': {'type': 'integer', 'minimum': 0, 'maximum': MAX_COORD},
        'y': {'type': 'integer', 'minimum': 0, 'maximum': MAX_COORD},
        'comment': {'type': 'string', 'maxLength': MAX_COMMENT},
        'role': {'type': 'string', 'description': 'An existing topology role ID or an empty string'},
        'routeros_version': {'type': 'string', 'description': 'CHR image version from the local catalog'},
        'chr_profile': {'type': 'string', 'enum': list(CHR_PROFILES), 'description': 'Optional CHR equipment profile'},
        'memory_mib': {'enum': list(CHR_MEMORY_MIB)},
        'vcpus': {'enum': list(CHR_VCPUS)},
    },
    'required': ['name', 'kind', 'ports', 'x', 'y'],
    'additionalProperties': False,
}
MCP_LINK_ENDPOINT = {
    'type': 'array', 'minItems': 2, 'maxItems': 2, 'items': {'type': 'integer'},
    'description': 'Device ID followed by its data port number',
}
MCP_TOPOLOGY_TOOLS = {
    'lab_create_node': ('Add a device to the lab topology and return its ID. CHR and PCs start in the stopped state. '
                        'For CHR, use the local image catalog to select an optional version.',
                        {'device': MCP_DEVICE}),
    'lab_update_node': ('Change RAM or vCPU allocation of a stopped CHR. Specify one or both resources. '
                        'The new resources take effect at the next start.',
                        {'id': {'type': 'integer'}, 'memory_mib': {'enum': list(CHR_MEMORY_MIB)},
                         'vcpus': {'enum': list(CHR_VCPUS)}}),
    'lab_delete_nodes': ('Remove selected devices and their attached cables from the lab topology. '
                         'Stop the selected CHR and PCs and confirm removal with the user first.',
                         {'ids': {'type': 'array', 'minItems': 1, 'maxItems': MAX_DEVICES, 'items': {'type': 'integer'}},
                          'confirmed': {'type': 'boolean'}}),
    'lab_create_link': ('Connect two free data ports on different lab devices and return the new cable ID.',
                        {'a': MCP_LINK_ENDPOINT, 'b': MCP_LINK_ENDPOINT}),
    'lab_delete_link': ('Remove an existing cable by ID. Confirm removal with the user first.',
                        {'id': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
}
MCP_SCRIPT_ARGS = {
    'id': {'type': 'integer'},
    'script': {'type': 'string', 'maxLength': MAX_RSC,
               'description': 'Text of the adapted UTF-8 RouterOS .rsc file, up to 128 KiB'},
    'mode': {'type': 'string', 'enum': ['always', 'once'],
             'description': 'Keep the current mode if omitted. Once applies per successful script revision and disk.'},
}
MCP_STARTUP_TOOLS = {
    'chr_preview_startup_script': ('Preview the proposed adapted RSC text and whether it replaces a startup script. '
                                   'Returns a preview ID. This does not save or run the script.',
                                   MCP_SCRIPT_ARGS),
    'chr_save_startup_script': ('Save the previewed RSC text as the startup script of the same CHR after confirmation. '
                                'Provide the preview ID, the same script and the same mode if specified.',
                                {**MCP_SCRIPT_ARGS, 'preview': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
}
MCP_PORT_COMMENT = {'type': 'string', 'maxLength': 200}
MCP_CHR_WRITE_TOOLS = {
    'chr_vpn_client': ('Create a disabled PPPoE or OpenVPN client, or enable, disable or delete a managed client.',
                       {**MCP_P2_ID, **MCP_P2_MANAGED, 'kind': {'enum': list(P2_CLIENTS)}, **MCP_P2_SECRET}),
    'chr_vpn_credential': ('Manage PPP accounts, managed IPsec PSK identities and WireGuard peer preshared keys.',
                           {**MCP_P2_ID, **MCP_P2_MANAGED, 'action': {'enum': [*P2_OBJECT_ACTIONS, 'key']},
                            'kind': {'enum': ['ppp','ipsec','wireguard']}, **MCP_P2_SECRET}),
    'chr_vpn_tunnel': ('Manage disabled GRE, IPIP and EoIP tunnel records with explicit data-plane addresses.',
                      {**MCP_P2_ID, **MCP_P2_MANAGED, 'kind': {'enum': list(P2_TUNNELS)}}),
    'chr_pki': ('Generate a CSR, import public PEM certificates, scope certificate trust or bind an existing CSR key.',
                {**MCP_P2_ID, **MCP_P2_MANAGED, 'action': {'enum': ['csr','import','trust','bind']}, **MCP_P2_SECRET}),
    'chr_service_account': ('Manage local service accounts and groups limited to service login and read policies.',
                            {**MCP_P2_ID, **MCP_P2_MANAGED, 'kind': {'enum': ['user','group']}, **MCP_P2_SECRET}),
    'chr_service_settings': ('Set allowed service flags and rotate a TLS certificate while a separate MCP management service remains available.',
                              {**MCP_P2_ID, **MCP_P2_OPTIONS, **MCP_P2_CONFIRMED, 'name': {'enum': list(P2_SERVICE_NAMES)},
                               'expected': {'type': 'object'}}),
    'chr_manage_file': ('Create a managed text file or delete it after checking its SHA-256.',
                        {**MCP_P2_ID, **MCP_P2_CONFIRMED, 'name': {'type': 'string', 'pattern': P2_FILE_NAME.pattern},
                         'action': {'enum': ['add','remove']}, 'text': {'type': 'string'}, 'expectedSha256': {'type': 'string'}}),
    'chr_telemetry': ('Configure SNMPv3, IPFIX targets, network syslog or script-free Netwatch checks. '
                      'Netwatch add options include type, host, interval, sourceAddress, vrf, port, httpCodes, dnsServer and recordType.',
                      {**MCP_P2_ID, **MCP_P2_MANAGED, 'kind': {'enum': ['snmp-user','snmp-agent','ipfix-target',
                       'ipfix-agent','syslog','netwatch']}, 'secrets': {'type': 'object', 'writeOnly': True}}),
    'chr_review_audit': ('Record an operator decision for a finding that is still present in the passive audit.',
                         {**MCP_P2_ID, **MCP_P2_CONFIRMED, 'finding': {'type': 'string'},
                          'decision': {'enum': ['accepted', 'dismissed']}}),
    'chr_app_control': ('Control a managed container from a local TAR or a managed RouterOS app.',
                        {**MCP_P2_ID, **MCP_P2_CONFIRMED, **MCP_P2_OPTIONS, 'name': {'type': 'string', 'pattern': P2_NAME.pattern},
                         'kind': {'enum': ['container','app']}, 'action': {'enum': ['add','start','stop','remove']}}),
    'chr_read_port_comment': ('Read the current comment on a lab data port before preparing a change.', MCP_CHR_PORT),
    'chr_set_port_comment': ('Set a comment on a lab data port. Read the port comment first and pass its current value '
                             'as expected. If it changed meanwhile, read it again before retrying.',
                             {**MCP_CHR_PORT, 'expected': MCP_PORT_COMMENT, 'comment': MCP_PORT_COMMENT}),
    'chr_static_ipv4': ('Preview, add or remove a static IPv4 address on a lab data port. Pass dryRun=true to preview.',
                        {**MCP_CHR_PORT, 'address': {'type': 'string', 'description': 'IPv4 address with prefix length'},
                         'action': {'enum': ['add', 'remove']}, 'dryRun': {'type': 'boolean'}}),
    'chr_change_record': ('Preview, add or remove one typed RouterOS record. Get required fields from chr_catalog. '
                          'For remove, provide the current values to avoid deleting a changed record.',
                          {'id': {'type': 'integer'}, 'resource': {'enum': [item for item in ROUTER_RECORDS if item not in L2_SETTINGS]},
                           'values': {'type': 'object'}, 'action': {'enum': ['add', 'remove']},
                           'dryRun': {'type': 'boolean'}}),
    'chr_plan_changes': ('Preview up to eight changes on one CHR. Get field lists from chr_catalog. '
                         'For policy tables, use chr_policy_table to obtain recordId and before. '
                         'For other updates supply expected and desired values.',
                         {'id': {'type': 'integer'}, 'steps': {'type': 'array', 'minItems': 1, 'maxItems': 8,
                          'items': {'type': 'object', 'properties': {'resource': {'enum': [*ROUTER_RECORDS, *POLICY_TABLES, 'port-comment']},
                                    'action': {'enum': ['add', 'update', 'remove', 'move']}, 'values': {'type': 'object'},
                                    'expected': {'type': 'object'},
                                    'recordId': {'type': 'string', 'description': 'Existing policy record ID'},
                                    'before': {'type': ['string', 'null'],
                                               'description': 'Policy record ID to insert before, or null for the end'}},
                                    'required': ['resource', 'values'],
                                    'additionalProperties': False}}}),
    'chr_apply_changes': ('Apply a previously previewed transaction after the user confirms. '
                          'Completed changes are reversed on error where confirmed by RouterOS.',
                          {'transaction': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_rollback_changes': ('Undo confirmed additions, updates and removals from an applied transaction.',
                             {'transaction': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_apply_fleet': ('Apply up to four approved plans on distinct lab CHRs. Compensate earlier changes if a plan fails.',
                       MCP_FLEET_COMMAND),
    'chr_rollback_fleet': ('Roll back up to four applied plans on distinct lab CHRs in reverse order.', MCP_FLEET_COMMAND),
    'chr_plan_rollout': ('Preview one to four existing transactions on distinct CHRs in the given order, with '
                         'RouterOS REST and optional ping or active route checks after each stage.',
                         {'stages': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'items': {
                             'type': 'object', 'properties': {
                                 'transaction': MCP_ROLLOUT_ID,
                                 'checks': {'type': 'array', 'maxItems': 3, 'items': MCP_ROLLOUT_CHECK}},
                             'required': ['transaction', 'checks'], 'additionalProperties': False}}}),
    'chr_apply_rollout': ('Start a confirmed staged rollout in the background. Stop at the first failed stage or '
                          'check and reverse applied transactions. Poll chr_rollout_status.', MCP_ROLLOUT_COMMAND),
    'chr_rollback_rollout': ('Start reverse-order rollback of a previously applied rollout. Poll chr_rollout_status.',
                             MCP_ROLLOUT_COMMAND),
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
    'lab_save_archive': ('Save a complete local archive while the lab devices are stopped. Use a unique requestId '
                         'to start saving in the background. Repeat with the same arguments to check progress or recover a lost response.',
                         {'name': {'type': 'string'}, 'folder': {'type': 'string'},
                          'requestId': {'type': 'string', 'pattern': '^[0-9a-f]{24}$'}}),
    'lab_restore_archive': ('Restore a selected local archive while the lab devices are stopped. '
                            'Preview first. This operation replaces the topology and device disks. '
                            'Require user confirmation before passing confirmed=true. It saves the previous state.',
                            {'id': {'type': 'string'}, 'folder': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
    'chr_save_backup': ('Save a local backup of the disk of one stopped, initialized CHR.',
                        {'id': {'type': 'integer'}, 'name': {'type': 'string'}}),
    'chr_restore_backup': ('Restore a confirmed disk backup of the same stopped CHR. Saves the previous disk first.',
                           {'id': {'type': 'integer'}, 'backup': {'type': 'string'}, 'confirmed': {'type': 'boolean'}}),
}
MCP_OPTIONAL_ARGUMENTS = {'lab_save_archive': {'requestId'}, 'lab_power': {'wave'}, 'chr_diagnostic': {'port'},
                          'chr_dns_probe': {'vrf'},
                          'lab_update_node': {'memory_mib', 'vcpus'},
                          'chr_preview_startup_script': {'mode'}, 'chr_save_startup_script': {'mode'}}
MCP_MAINTENANCE_TOOLS = {
    'chr_plan_maintenance': ('Preview one to four running CHRs for ordered upgrade or in-guest reboot. '
                             'Specify optional ping and exact active route checks after each stage.',
                             {'stages': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'items': {'oneOf': [
                                 {'type': 'object', 'properties': {
                                     'id': {'type': 'integer'}, 'action': {'const': action},
                                     'checks': {'type': 'array', 'maxItems': 3, 'items': MCP_ROLLOUT_CHECK},
                                     **fields},
                                  'required': ['id', 'action', 'checks', *fields], 'additionalProperties': False}
                                 for action, fields in (('reboot', {}),
                                                        ('upgrade', {'version': {'type': 'string'},
                                                                     'packages': MCP_PACKAGE_NAMES}))
                             ]}}}),
    'chr_apply_maintenance': ('Confirm sequential maintenance. Wait for checks after each CHR and stop on failure. '
                              'Poll chr_maintenance_status for progress.',
                              {'maintenance': MCP_ROLLOUT_ID, 'confirmed': {'type': 'boolean'}}),
    'chr_download_packages': ('Queue selected official extra packages for a RouterOS version on the lab host.',
                              {'version': {'type': 'string'}, 'packages': {**MCP_PACKAGE_NAMES, 'minItems': 1},
                               'confirmed': {'type': 'boolean'}}),
    'chr_install_packages': ('Install downloaded packages matching the CHR version and reboot. Confirm the restart '
                             'with the user. Poll chr_package_status for the verified result.',
                             {'id': {'type': 'integer'}, 'expectedVersion': {'type': 'string'},
                              'packages': {**MCP_PACKAGE_NAMES, 'minItems': 1}, 'confirmed': {'type': 'boolean'}}),
    'chr_upgrade_routeros': ('Upgrade an existing lab CHR disk to a newer stable or long-term RouterOS 7 version. '
                             'Existing extra packages are carried forward. Use packages for optional additions. '
                             'Offer a stopped CHR backup and obtain confirmation before rebooting. Poll chr_package_status.',
                             {'id': {'type': 'integer'}, 'expectedVersion': {'type': 'string'}, 'version': {'type': 'string'},
                              'packages': MCP_PACKAGE_NAMES, 'confirmed': {'type': 'boolean'}}),
}
MCP_FLAGS = ('enabled', 'legacy', 'power', 'links', 'chrWrite', 'archives', 'maintenance', 'topologyWrite', 'scriptWrite')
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


def l2_record_values(resource, values):
    def checked_refs(field, items, *, names=True, ports=True):
        if not isinstance(items, list) or len(items) > MAX_CHR_PORTS:
            raise RequestError(f'В поле {field} укажите массив портов или имён')
        for item in items:
            if type(item) is int and ports and 1 <= item <= MAX_CHR_PORTS:
                continue
            if (names and isinstance(item, str) and item.casefold() != 'lab-mgmt'
                    and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', item)):
                continue
            raise RequestError(f'Некорректная ссылка в поле {field}')
        if len(set(items)) != len(items):
            raise RequestError(f'Повторяющаяся ссылка в поле {field}')

    if resource == 'interface-list':
        name = values['name']
        if name.casefold() in ('all', 'none', 'dynamic', 'static'):
            raise RequestError('Выберите пользовательский список интерфейсов')
        for field in ('include', 'exclude'):
            checked_refs(field, values[field], ports=False)
            if name in values[field]:
                raise RequestError('Список не может ссылаться на себя')
    elif resource == 'interface-list-member':
        checked_refs('interface', [values['interface']])
        if values['list'].casefold() in ('all', 'none', 'dynamic', 'static'):
            raise RequestError('Выберите пользовательский список интерфейсов')
    elif resource == 'bridge-vlan':
        vlans = vlan_numbers(values['vlan-ids'])
        if vlans is None:
            raise RequestError('Укажите VLAN через запятую или диапазоном, от 1 до 4094')
        for field in ('tagged', 'untagged'):
            checked_refs(field, values[field])
        if (not values['tagged'] and not values['untagged']
                or set(values['tagged']) & set(values['untagged'])
                or values['untagged'] and len(vlans) > 1):
            raise RequestError('Укажите членство VLAN без пересечений и только один VLAN для untagged')
    elif resource == 'bonding':
        checked_refs('slaves', values['slaves'], names=False)
        if (len(values['slaves']) < 2 or values['mode'] not in (
                'active-backup', '802.3ad', 'balance-rr', 'balance-xor', 'broadcast', 'balance-tlb', 'balance-alb')
                or values['link-monitoring'] not in ('mii', 'none')):
            raise RequestError('Укажите минимум два порта данных, режим bonding и мониторинг mii или none')
    elif resource == 'bridge-port-settings' and values['frame-types'] not in (
            'admit-all', 'admit-only-vlan-tagged', 'admit-only-untagged-and-priority-tagged'):
        raise RequestError('Выберите допустимые типы кадров моста')
    elif resource == 'ethernet-settings' and values['arp'] not in (
            'enabled', 'disabled', 'proxy-arp', 'local-proxy-arp', 'reply-only'):
        raise RequestError('Выберите режим ARP для Ethernet')


def l2_record_ports(resource, values):
    for field in L2_PORT_FIELDS.get(resource, ()):
        refs = values[field] if isinstance(values[field], list) else [values[field]]
        yield from (ref for ref in refs if type(ref) is int)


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
        if key in L2_PORT_FIELDS.get(resource, ()) or resource == 'interface-list' and key in ('include', 'exclude'):
            continue
        if key == 'comment' and resource in (*L2_RECORDS, 'ethernet-settings'):
            if not isinstance(value, str) or len(value) > 253 or value and not value.isprintable():
                raise RequestError('Некорректный комментарий RouterOS')
        elif key in numeric:
            low, high = numeric[key]
            if type(value) is not int or not low <= value <= high:
                raise RequestError(f'Некорректное значение поля {key}')
        elif key in ('fib', 'advertise', 'nat-traversal', 'passive', 'disabled', 'tunnel',
                     'vlan-filtering', 'ingress-filtering'):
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
            if resource == 'interface-list-member' and field == 'interface':
                continue
            if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', values[field])
                    or values[field].casefold() == 'lab-mgmt'
                    or resource == 'routing-table' and values[field].casefold() == 'main'
                    or field == 'name' and resource in ('ipsec-profile', 'ipsec-proposal', 'ppp-profile')
                    and values[field].casefold() in ('default', 'default-encryption')):
                raise RequestError('Некорректное имя объекта RouterOS')
    if resource in (*L2_RECORDS, *L2_SETTINGS):
        l2_record_values(resource, values)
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


def validate_router_upgrade(current, version):
    if (not all(isinstance(item, str) and re.fullmatch(r'7\.\d{1,3}(?:\.\d{1,3})?', item)
                for item in (current, version))
            or tuple(map(int, (version + '.0').split('.')[:3])) <= tuple(map(int, (current + '.0').split('.')[:3]))):
        raise RequestError('Выберите более новую стабильную версию RouterOS 7')


def router_ipv6_address(value):
    address = ipaddress.IPv6Address(value)
    if address.is_loopback or address.is_multicast or address.is_unspecified or address.scope_id is not None:
        raise ValueError()
    return str(address)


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
        self.reserved = {}

    def save(self, plan):
        with self.lock:
            history = [item for item in read_mcp_history(self.path) if item['transaction'] != plan['transaction']]
            if len(history) >= MCP_TRANSACTION_LIMIT:
                # Keep the operational record of any unverified or interrupted change.
                for index in reversed(range(len(history))):
                    if (history[index]['state'] not in ('applying', 'rolling_back', 'needs_review', 'applied')
                            and history[index]['transaction'] not in self.reserved):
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
            if not isinstance(resource, str):
                raise RequestError('Выберите известный тип записи RouterOS')
            if resource in POLICY_TABLES:
                try:
                    steps.append(policy_step(item))
                except ValueError as exc:
                    raise RequestError(str(exc)) from exc
                continue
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
                if resource in L2_SETTINGS and action != 'update':
                    raise RequestError('Для параметров интерфейса доступно только действие update')
                if action == 'remove' and resource not in ROUTER_RECREATE_FIELDS:
                    raise RequestError('Восстановление этого типа записи после удаления недоступно')
            if identity in seen:
                raise RequestError('В плане повторяется одна запись RouterOS')
            seen.add(identity)
            steps.append({**step, 'values': values})
        policy_paths = {POLICY_TABLES[step['resource']].path for step in steps if step['resource'] in POLICY_TABLES}
        if any(identity[0] in policy_paths for identity in seen):
            raise RequestError('В одном плане используйте один формат изменений для каждой таблицы')
        with self.lab.lock:
            self.lab.lookup(slot)
            run = self.lab.runs.get(slot)
            if not run:
                raise RequestError('Сначала запустите CHR', 409)
        plan = {'transaction': secrets.token_hex(12), 'id': slot, 'instance': run.instance_id,
                'state': 'planned', 'expires': int(time.time()) + MCP_PLAN_TTL,
                'steps': steps, 'receipts': []}

        def preview(router, macs):
            for step, data in zip(steps, self.preview_steps(router, macs, steps)):
                if data.get('conflict'):
                    raise RequestError(data.get('detail', 'Одна из записей не совпадает с планом или её нельзя восстановить'), 409)
                step['preview'] = data
            return {}

        self.with_router(plan, preview)
        self.save(plan)
        return self.status(plan['transaction'])

    def with_router(self, plan, callback, *, exclusive=False, rollout=None):
        slot = plan['id']
        ports = set()
        for step in plan['steps']:
            for values in (step['values'], step.get('expected')):
                if values is not None:
                    if 'port' in values:
                        ports.add(values['port'])
                    ports.update(l2_record_ports(step['resource'], values))
        if any(step['resource'] in POLICY_TABLES for step in plan['steps']):
            with self.lab.lock:
                ports.update(self.lab.lookup(slot)['ports'])
        macs = self.lab.router_data_macs(slot, ports)
        return self.lab.router_rest_operation(slot, lambda router, _: callback(router, macs),
                                              instance_id=plan['instance'], exclusive=exclusive, reservation=rollout)

    @staticmethod
    def change(router, macs, step, action, dry_run, **checks):
        resource, values = step['resource'], step['values']
        mac = macs.get(values.get('port'))
        if resource != 'port-comment':
            values = router.resolve_l2(resource, values, macs)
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
        if step['resource'] in POLICY_TABLES:
            return RouterPolicy(router, macs).preview(step)
        action = step.get('action', 'add')
        if action == 'add':
            return self.change(router, macs, step, 'add', True)
        resource, values = step['resource'], step['values']
        recreate = action == 'remove'
        original = values if recreate else step['expected']
        mac = macs.get(original.get('port'))
        original = router.resolve_l2(resource, original, macs)
        desired = router.resolve_l2(resource, values, macs)
        current = router.transaction_record(resource, original, mac, recreate=recreate)
        _, _, _, expected = router.resource_target(resource, original, mac)
        _, _, _, desired = router.resource_target(resource, desired, mac)
        if (not current or current.get('conflict') or not router.record_matches(resource, current['values'], expected)
                or recreate and router.record_referenced(resource, expected)
                or not recreate and not router.l2_target_allowed(resource, desired)):
            return {'conflict': True}
        return {'before': current, 'wouldChange': recreate or not router.record_matches(resource, current['values'], desired)}

    def preview_steps(self, router, macs, steps):
        policy = RouterPolicy(router, macs)
        tables = {}
        removing = {}
        for index, step in enumerate(steps):
            resource = step['resource']
            if resource not in POLICY_TABLES:
                yield self.preview_step(router, macs, step)
                continue
            if resource not in tables:
                tables[resource] = policy.table(resource)
            rows = tables[resource]
            preview = policy.preview(step, rows, removing, tables)
            yield preview
            tables[resource] = policy.simulate(rows, step, preview, index)
            if step['action'] == 'remove':
                removing.setdefault(resource, set()).add(step['recordId'])

    def apply_step(self, router, macs, step):
        action = step.get('action', 'add')
        if action == 'add':
            return self.change(router, macs, step, 'add', False, expect_absent=True)
        values = step['values']
        result = router.apply_existing_record(step['resource'], action, step['preview']['before'],
                                              router.resolve_l2(step['resource'], values, macs), macs.get(values.get('port')))
        return {**result, 'changed': not result.get('conflict')}

    def undo_step(self, router, macs, step, receipt, dry_run, removing=None, singleton_settings=None):
        if step['resource'] in POLICY_TABLES:
            return RouterPolicy(router, macs).undo(step, receipt['policyReceipt'], dry_run, removing, singleton_settings)
        action = step.get('action', 'add')
        if action == 'add':
            return not self.change(router, macs, step, 'remove', dry_run,
                                   expected_id=receipt['recordId']).get('conflict')
        values = step['values']
        return router.undo_existing_record(step['resource'], action, router.resolve_l2(step['resource'], values, macs), receipt,
                                           macs.get(values.get('port')), dry_run)

    def preview_matches(self, plan, router, macs):
        steps = plan['steps']
        return all(preview == step['preview'] for step, preview in zip(steps, self.preview_steps(router, macs, steps)))

    def apply_plan(self, plan, router, macs):
        if not self.preview_matches(plan, router, macs):
            plan.update(state='stale', detail='Настройки изменились после предпросмотра')
            self.save(plan)
            return {}
        plan['state'] = 'applying'
        self.save(plan)
        policy_hashes = {}
        for index, step in enumerate(plan['steps']):
            resource = step['resource']
            if resource not in POLICY_TABLES and not step['preview']['wouldChange']:
                continue
            plan['pendingStep'] = index
            self.save(plan)
            try:
                if resource in POLICY_TABLES:
                    expected = policy_hashes.get(resource, step['preview']['tableState'])
                    data = RouterPolicy(router, macs).apply(step, expected)
                else:
                    data = self.apply_step(router, macs, step)
                if data.get('conflict'):
                    plan.pop('pendingStep')
                    break
            except MCP_TRANSACTION_ERRORS:
                # If the network lost the acknowledgement, only a confirmed absence is safe to assume.
                try:
                    if resource in POLICY_TABLES:
                        policy = RouterPolicy(router, macs)
                        unchanged = policy.fingerprint(resource, policy.table(resource)) == expected
                    else:
                        unchanged = self.preview_step(router, macs, step) == step['preview']
                    if unchanged:
                        plan.pop('pendingStep')
                except MCP_TRANSACTION_ERRORS:
                    pass
                break
            if data['changed']:
                if resource in POLICY_TABLES:
                    record = {'policyReceipt': data['policyReceipt']}
                    policy_hashes[resource] = record['policyReceipt']['afterHash']
                else:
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
        policy_checked = set()
        removing = {}
        singleton_settings = {}
        for receipt in reversed(plan['receipts']):
            if not receipt['undone']:
                step = plan['steps'][receipt['step']]
                resource = step['resource']
                if resource in POLICY_TABLES:
                    if resource not in policy_checked and not self.undo_step(
                            router, macs, step, receipt, True, removing, singleton_settings):
                        raise RequestError('Одна из записей или её зависимости изменились после применения', 409)
                    policy_checked.add(resource)
                    if step['action'] == 'add':
                        record = receipt['policyReceipt']['after']
                        removing.setdefault(resource, set()).add(record['id'])
                    elif POLICY_TABLES[resource].singleton:
                        singleton_settings[resource] = receipt['policyReceipt']['before']['values']
                elif not self.undo_step(router, macs, step, receipt, True):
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

    def execute(self, identifier, confirmed, *, rollback, rollout=None):
        if not isinstance(identifier, str) or confirmed is not True:
            raise RequestError('Подтвердите выполнение выбранной транзакции')
        with self.lock:
            if identifier in self.active or self.reserved.get(identifier) != rollout:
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
            self.with_router(plan, lambda router, macs: operation(plan, router, macs), exclusive=True, rollout=rollout)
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
            if (len({plan['id'] for plan in plans}) != len(plans)
                    or any(key in self.active or key in self.reserved for key in identifiers)):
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
            if identifier in self.active or identifier in self.reserved:
                raise RequestError('Транзакция уже выполняется', 409)
            plan = self.get(identifier)
            if plan['state'] == 'applied':
                plan['state'] = 'finalized'
                self.save(plan)
            elif plan['state'] != 'finalized':
                raise RequestError('Эту транзакцию нельзя завершить', 409)
            return self.status(identifier)


class RouterRollouts:
    def __init__(self, transactions):
        self.transactions = transactions
        self.lab = transactions.lab
        self.lock = transactions.lock
        self.path = self.lab.state / 'mcp-rollouts.json'
        self.active = None

    def save(self, rollout):
        with self.lock:
            history = [item for item in read_mcp_history(self.path) if item['rollout'] != rollout['rollout']]
            if len(history) >= MCP_TRANSACTION_LIMIT:
                # Preserve recoverable rollouts and records of an interrupted run.
                for index in reversed(range(len(history))):
                    item = history[index]
                    if item['state'] in ('planned', 'stale', 'rolled_back') or (
                            item['state'] == 'applied' and not self.has_rollback(item)):
                        history.pop(index)
                        break
                else:
                    raise RequestError('Журнал поэтапного применения заполнен', 409)
            write_json(self.path, [rollout, *history])

    def has_rollback(self, rollout):
        for stage in rollout['stages']:
            try:
                if self.transactions.status(stage['transaction'])['state'] == 'applied':
                    return True
            except RequestError:
                continue
        return False

    def status(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(MCP_ROLLOUT_ID['pattern'], identifier):
            raise RequestError('Укажите ID поэтапного применения')
        with self.lock:
            for rollout in read_mcp_history(self.path):
                if rollout['rollout'] != identifier:
                    continue
                if rollout['state'] in ('applying', 'rolling_back') and self.active != identifier:
                    return {**rollout, 'state': 'needs_review', 'interrupted': True}
                if rollout['state'] == 'planned' and rollout['expires'] <= time.time():
                    return {**rollout, 'state': 'expired'}
                return rollout
        raise RequestError('План поэтапного применения не найден', 404)

    @staticmethod
    def check_definition(check, slots):
        message = 'Укажите проверку ping или route на одном из CHR плана'
        if not isinstance(check, dict) or type(check.get('id')) is not int or check['id'] not in slots:
            raise RequestError(message)
        kind = check.get('type')
        keys = {'type', 'id', 'address'}
        if kind == 'route':
            keys.update(('table', 'prefix'))
        if kind not in ('ping', 'route') or keys != check.keys() or not isinstance(check['address'], str):
            raise RequestError(message)
        try:
            address = ipaddress.ip_address(check['address'])
            (router_data_address if address.version == 4 else router_ipv6_address)(address)
            if getattr(address, 'ipv4_mapped', None) or address.version == 4 and int(address) == 0xffffffff:
                raise ValueError()
            result = {**check, 'address': str(address)}
            if kind == 'route':
                if (not isinstance(check['table'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', check['table'])
                        or not isinstance(check['prefix'], str) or '/' not in check['prefix']):
                    raise ValueError()
                prefix = ipaddress.ip_network(check['prefix'])
                if address not in prefix:
                    raise ValueError()
                result['prefix'] = str(prefix)
            return result
        except ValueError as exc:
            raise RequestError('Укажите адрес данных, а для route — таблицу и ожидаемый префикс') from exc

    def prepare(self, stages):
        if (not isinstance(stages, list) or not 1 <= len(stages) <= 4 or any(
                not isinstance(stage, dict) or stage.keys() != {'transaction', 'checks'}
                or not isinstance(stage['transaction'], str)
                or not re.fullmatch(MCP_ROLLOUT_ID['pattern'], stage['transaction'])
                or not isinstance(stage['checks'], list) or len(stage['checks']) > 3 for stage in stages)):
            raise RequestError('Укажите от одного до четырёх этапов и до трёх проверок на этап')
        with self.lock:
            plans = [self.transactions.status(stage['transaction']) for stage in stages]
            slots = {plan['id'] for plan in plans}
            if len(slots) != len(stages) or any(plan['state'] != 'planned' for plan in plans):
                raise RequestError('Выберите действующие планы на разных CHR', 409)
            steps = [{'id': plan['id'], 'transaction': plan['transaction'], 'checks': [
                {'type': 'rest', 'id': plan['id']},
                *(self.check_definition(check, slots) for check in stage['checks'])]}
                for stage, plan in zip(stages, plans)]
            rollout = {'rollout': secrets.token_hex(12), 'state': 'planned', 'stages': steps,
                       'expires': min(plan['expires'] for plan in plans)}
            rollout['previewAt'] = datetime.now(timezone.utc).isoformat()
            self.save(rollout)
            return {**rollout, 'stages': [{**step, 'steps': plan['steps']}
                                          for step, plan in zip(steps, plans)]}

    def execute(self, identifier, confirmed, *, rollback):
        if confirmed is not True:
            raise RequestError('Подтвердите выполнение поэтапного плана')
        with self.lock:
            rollout = self.status(identifier)
            busy, done = ('rolling_back', 'rolled_back') if rollback else ('applying', 'applied')
            expected = ('applied', 'needs_review') if rollback else ('planned',)
            if rollout['state'] in (busy, done):
                return rollout
            if rollout['state'] not in expected or self.active is not None or self.lab.closing.is_set():
                raise RequestError('Поэтапная операция сейчас недоступна', 409)
            identifiers = [stage['transaction'] for stage in rollout['stages']]
            if self.transactions.active.intersection(identifiers):
                raise RequestError('Одна из транзакций уже выполняется', 409)
            plans = [self.transactions.get(key) for key in identifiers]
            statuses = [self.transactions.status(key)['state'] for key in identifiers]
            if not rollback and any(state != 'planned' for state in statuses):
                raise RequestError('Один из планов изменился или истёк. Подготовьте новый предпросмотр', 409)
            if rollback and 'applied' not in statuses:
                raise RequestError('Нет применённых транзакций, доступных для отката', 409)
            # Only applied stages need device access during a recovery rollback.
            targets = [plan for plan, state in zip(plans, statuses) if not rollback or state == 'applied']
            with self.lab.lock:
                self.lab.require_archive_idle()
                runs = {plan['id']: self.lab.runs.get(plan['id']) for plan in targets}
                for plan in targets:
                    slot = plan['id']
                    run = runs[slot]
                    if (not run or run.instance_id != plan['instance'] or run.status != 'running'
                            or 'http' not in run.ports_ready or run.configuration_busy or run.diagnostic_lock.locked()
                            or self.lab.package_busy(slot)):
                        raise RequestError(f'CHR {slot} недоступен или его сеанс изменился', 409)
                rollout.pop('interrupted', None)
                rollout['rollbackAt' if rollback else 'confirmedAt'] = datetime.now(timezone.utc).isoformat()
                rollout['state'] = busy
                rollout.pop('finishedAt', None)
                self.save(rollout)
                for run in runs.values():
                    run.reservation = identifier
                    run.configuration_busy = True
                self.transactions.reserved.update(dict.fromkeys(identifiers, identifier))
                self.active = identifier
            try:
                threading.Thread(target=self.worker, args=(rollout, plans, runs, rollback), daemon=True).start()
            except RuntimeError as exc:
                self.release(rollout, runs)
                rollout.pop('rollbackAt' if rollback else 'confirmedAt', None)
                rollout['state'] = 'needs_review' if rollback else 'planned'
                self.save(rollout)
                raise RequestError('Не удалось запустить поэтапную операцию', 503) from exc
            return self.status(identifier)

    def release(self, rollout, runs):
        with self.lock, self.lab.lock:
            for run in runs.values():
                run.reservation = None
                run.configuration_busy = False
            for stage in rollout['stages']:
                self.transactions.reserved.pop(stage['transaction'], None)
            self.active = None

    def worker(self, rollout, plans, runs, rollback):
        try:
            if rollback:
                self.rollback(rollout)
                return
            try:
                for stage, plan in zip(rollout['stages'], plans):
                    current = self.transactions.with_router(
                        plan, lambda router, macs: {'matches': self.transactions.preview_matches(plan, router, macs)},
                        rollout=rollout['rollout'])
                    if not current['matches']:
                        raise RequestError('Настройки изменились после предпросмотра', 409)
            except (RequestError, *MCP_TRANSACTION_ERRORS) as exc:
                rollout.update(state='stale', failure={'phase': 'preflight', 'id': stage['id'],
                                                       'detail': str(exc) if isinstance(exc, RequestError) else 'Ошибка чтения RouterOS'})
                return
            instances = {plan['id']: plan['instance'] for plan in plans}
            for stage in rollout['stages']:
                rollout['current'] = stage['id']
                self.save(rollout)
                result = self.run_transaction(rollout, stage, False)
                stage['apply'] = result
                self.save(rollout)
                if result['state'] != 'applied':
                    rollout['failure'] = {'phase': 'apply', 'id': stage['id']}
                    break
                stage['results'] = []
                for check in stage['checks']:
                    result = self.run_check(rollout['rollout'], check, instances[check['id']])
                    stage['results'].append(result)
                    self.save(rollout)
                    if not result['passed']:
                        rollout['failure'] = {'phase': 'check', 'id': stage['id'], 'check': result}
                        break
                if 'failure' in rollout:
                    break
            else:
                rollout.pop('current', None)
                rollout['state'] = 'applied'
                return
            self.rollback(rollout)
        except Exception as exc:
            print(f'MCP: rollout interrupted ({type(exc).__name__})', flush=True)
            rollout.setdefault('failure', {'phase': 'internal', 'detail': 'Выполнение прервано ошибкой приложения'})
            if rollout['state'] == 'applying':
                try:
                    self.rollback(rollout)
                except Exception:
                    rollout['state'] = 'needs_review'
            else:
                rollout['state'] = 'needs_review'
        finally:
            with self.lock:
                try:
                    rollout['finishedAt'] = datetime.now(timezone.utc).isoformat()
                    self.save(rollout)
                finally:
                    self.release(rollout, runs)

    def run_transaction(self, rollout, stage, rollback):
        identifier = stage['transaction']
        try:
            result = self.transactions.execute(identifier, True, rollback=rollback, rollout=rollout['rollout'])
            return {key: result[key] for key in ('state', 'detail') if key in result}
        except (RequestError, *MCP_TRANSACTION_ERRORS) as exc:
            return {'state': self.transactions.status(identifier)['state'],
                    'detail': str(exc) if isinstance(exc, RequestError) else 'Транзакцию не удалось подтвердить'}

    @staticmethod
    def measure(router, check):
        kind = check['type']
        if kind == 'rest':
            return {'passed': bool(router.view_rows('system/identity', 'name'))}
        address = ipaddress.ip_address(check['address'])
        if kind == 'ping':
            rows = router.probe(address, False)['rows']
            received = max((int(row['received']) for row in rows if str(row.get('received', '')).isdigit()), default=0)
            return {'passed': received > 0, 'received': received}
        routes = router.route_lookup(address, check['table'])['routes']
        prefixes = sorted({row['dst-address'] for row in routes})
        return {'passed': check['prefix'] in prefixes, 'activePrefixes': prefixes}

    def run_check(self, identifier, check, instance):
        for attempt in range(1, 4):
            try:
                result = self.lab.router_rest_operation(check['id'], lambda router, _: self.measure(router, check),
                                                        instance_id=instance, reservation=identifier)
            except RequestError as exc:
                result = {'passed': False, 'detail': str(exc)}
            if result['passed'] or self.lab.closing.wait(1 if attempt < 3 else 0):
                break
        return {**check, **result, 'attempts': attempt}

    def rollback(self, rollout):
        rollout['state'] = 'rolling_back'
        rollout['rollbackOrder'] = []
        self.save(rollout)
        complete = True
        for stage in reversed(rollout['stages']):
            state = self.transactions.status(stage['transaction'])['state']
            if state == 'applied':
                rollout['current'] = stage['id']
                rollout['rollbackOrder'].append(stage['id'])
                self.save(rollout)
                stage['rollback'] = self.run_transaction(rollout, stage, True)
                state = stage['rollback']['state']
                self.save(rollout)
            if state not in ('planned', 'expired', 'stale', 'rolled_back'):
                complete = False
                stage.setdefault('rollback', {'state': state})
        rollout.pop('current', None)
        rollout['state'] = 'rolled_back' if complete else 'needs_review'


class ChrMaintenance:
    def __init__(self, lab, checks):
        self.lab = lab
        self.checks = checks
        self.path = lab.state / 'mcp-maintenance.json'
        self.active = None

    def save(self, plan):
        with self.lab.lock:
            history = [item for item in read_mcp_history(self.path) if item['maintenance'] != plan['maintenance']]
            if len(history) >= MCP_TRANSACTION_LIMIT:
                for index in reversed(range(len(history))):
                    if history[index]['maintenance'] != self.active:
                        history.pop(index)
                        break
            write_json(self.path, [plan, *history])

    def get(self, identifier):
        if not isinstance(identifier, str) or not re.fullmatch(MCP_ROLLOUT_ID['pattern'], identifier):
            raise RequestError('Укажите ID плана обслуживания')
        with self.lab.lock:
            for plan in read_mcp_history(self.path):
                if plan['maintenance'] == identifier:
                    if plan['state'] == 'running' and identifier != self.active:
                        plan.update(state='needs_review', interrupted=True)
                    if plan['state'] == 'planned' and plan['expires'] <= time.time():
                        plan['state'] = 'expired'
                    return plan
        raise RequestError('План обслуживания не найден', 404)

    def status(self, identifier):
        return {key: value for key, value in self.get(identifier).items()
                if key not in ('instances', 'scriptRevisions')}

    def ready_run(self, slot):
        self.lab.router_package_version(slot)
        run = self.lab.runs.get(slot)
        if (not run or run.status != 'running' or not {'ssh', 'http'} <= run.ports_ready
                or run.configuration_busy or run.diagnostic_lock.locked() or self.lab.package_busy(slot)
                or run.console and not run.console.closed):
            raise RequestError(f'CHR {slot} должен быть запущен с доступными SSH и REST и закрытой консолью', 409)
        return run

    def inventory(self, slot, instance, *, reservation=None):
        def read(router, _):
            if not any(row.get('name') for row in router.view_rows('system/identity', 'name')):
                raise RequestError('RouterOS не подтвердил идентификацию по REST', 409)
            packages = router.view_rows('system/package', 'scheduled', clip=False)
            files = router.view_rows('file', 'name', clip=False)
            if any(row.get('scheduled') for row in packages) or any(
                    row.get('name', '').lower().endswith('.npk') for row in files):
                raise RequestError('В CHR найдены ожидающие установки пакеты или запланированные изменения', 409)
            return {'inventory': self.lab.router_package_inventory(slot)}
        return self.lab.router_rest_operation(slot, read, instance_id=instance,
                                              reservation=reservation)['inventory']

    def prepare(self, stages):
        if (not isinstance(stages, list) or not 1 <= len(stages) <= 4 or any(
                not isinstance(stage, dict) or type(stage.get('id')) is not int
                or not isinstance(stage.get('checks'), list) or len(stage['checks']) > 3
                or (stage.get('action') not in ('upgrade', 'reboot'))
                or stage.keys() != ({'id', 'action', 'checks', 'version', 'packages'} if stage['action'] == 'upgrade'
                                    else {'id', 'action', 'checks'}) for stage in stages)):
            raise RequestError('Укажите от одного до четырёх этапов upgrade или reboot и до трёх проверок на этап')
        slots = {stage['id'] for stage in stages}
        if len(slots) != len(stages):
            raise RequestError('Каждый CHR должен встречаться в плане один раз')
        checks = [[self.checks.check_definition(check, slots) for check in stage['checks']] for stage in stages]
        with self.lab.lock:
            instances = {str(slot): self.ready_run(slot).instance_id for slot in slots}
        plan = {'maintenance': secrets.token_hex(12), 'state': 'planned', 'instances': instances, 'stages': []}
        indexes = {}
        for stage, probes in zip(stages, checks):
            slot, action = stage['id'], stage['action']
            installed = self.inventory(slot, instances[str(slot)])
            current = installed['routeros']
            version, selected = current, []
            if action == 'upgrade':
                version = stage['version']
                validate_router_upgrade(current, version)
                self.lab.chr.require_upgrade_release(version)
                selected = [] if stage['packages'] == [] else self.lab.chr.validate_package_names(stage['packages'])
                if 'routeros' in selected:
                    raise RequestError('Основной пакет RouterOS включается в обновление автоматически')
                extras = (installed.keys() - {'routeros'}) | set(selected)
                if extras:
                    if version not in indexes:
                        listing = self.lab.chr.packages(version)
                        if listing['warning']:
                            raise RequestError(listing['warning'], 502)
                        indexes[version] = {item['name'] for item in listing['packages']}
                    if missing := extras - indexes[version]:
                        raise RequestError(f'В RouterOS {version} отсутствуют пакеты: {", ".join(sorted(missing))}', 409)
            elif not current.startswith('7.'):
                raise RequestError('Поэтапное обслуживание доступно для RouterOS 7', 409)
            expected = (dict.fromkeys(sorted(installed.keys() | set(selected)), version)
                        if action == 'upgrade' else installed)
            plan['stages'].append({'id': slot, 'action': action, 'status': 'pending',
                                   'before': installed, 'expected': expected, 'version': version,
                                   'additionalPackages': selected,
                                   'checks': [{'type': 'ssh', 'id': slot}, {'type': 'rest', 'id': slot}, *probes]})
            if action == 'upgrade':
                with self.lab.lock:
                    source = self.lab.lookup(slot).get('script', '')
                plan.setdefault('scriptRevisions', {})[str(slot)] = script_revision(source)
                plan['stages'][-1]['compatibility'] = upgrade_compatibility(source, current, version)
        plan['previewAt'] = datetime.now(timezone.utc).isoformat()
        plan['expires'] = int(time.time()) + MCP_PLAN_TTL
        self.save(plan)
        return self.status(plan['maintenance'])

    def execute(self, identifier, confirmed):
        if confirmed is not True:
            raise RequestError('Подтвердите перезапуск CHR в указанном порядке')
        with self.lab.lock:
            self.lab.require_archive_idle()
            plan = self.get(identifier)
            if plan['state'] in ('running', 'completed'):
                return self.status(identifier)
            if plan['state'] != 'planned' or self.active is not None or self.lab.closing.is_set():
                raise RequestError('Выполнение плана обслуживания сейчас недоступно', 409)
            runs = {stage['id']: self.ready_run(stage['id']) for stage in plan['stages']}
            if any(run.instance_id != plan['instances'][str(slot)] for slot, run in runs.items()):
                raise RequestError('Один из CHR был перезапущен после предпросмотра', 409)
            for stage in plan['stages']:
                if stage['action'] == 'upgrade':
                    self.check_script_revision(plan, stage['id'])
            plan.update(state='running', phase='preflight', confirmedAt=datetime.now(timezone.utc).isoformat())
            self.save(plan)
            self.active = identifier
            for run in runs.values():
                run.reservation = identifier
                run.configuration_busy = True
            try:
                self.lab.package_worker.submit(self.run, plan, runs)
            except RuntimeError as exc:
                self.release(runs)
                plan.pop('confirmedAt', None)
                plan['state'] = 'planned'
                self.save(plan)
                raise RequestError('Не удалось запланировать обслуживание', 503) from exc
            return self.status(identifier)

    def release(self, runs):
        for run in runs.values():
            run.reservation = None
            run.configuration_busy = False
        self.active = None

    def check_script_revision(self, plan, slot):
        with self.lab.lock:
            current = self.lab.lookup(slot).get('script', '')
        if plan.get('scriptRevisions', {}).get(str(slot)) != script_revision(current):
            raise RequestError(f'CHR {slot}: повторите предпросмотр для текущего скрипта запуска', 409)

    def verify_before(self, plan, stage, run):
        if stage['action'] == 'upgrade':
            self.check_script_revision(plan, stage['id'])
        if self.lab.closing.is_set() or run.instance_id != plan['instances'][str(stage['id'])]:
            raise RequestError('Сеанс CHR изменился или служба останавливается', 409)
        current = self.inventory(stage['id'], run.instance_id, reservation=plan['maintenance'])
        if current != stage['before']:
            raise RequestError('Версия или пакеты CHR изменились после предпросмотра', 409)

    def run(self, plan, runs):
        try:
            if plan['expires'] <= time.time():
                raise RequestError('Срок действия плана обслуживания истёк', 409)
            for stage in plan['stages']:
                plan['current'] = stage['id']
                self.verify_before(plan, stage, runs[stage['id']])
            with tempfile.TemporaryDirectory(dir=self.lab.state, prefix='.chr-maintenance-') as name:
                plan.update(phase='downloading', current=None)
                self.save(plan)
                versions = {}
                for stage in plan['stages']:
                    if stage['action'] == 'upgrade':
                        versions.setdefault(stage['version'], set()).update(stage['expected'].keys() - {'routeros'})
                for version, extras in versions.items():
                    directory = Path(name) / version
                    directory.mkdir()
                    self.lab.chr.stage_upgrade_packages(version, sorted(extras), directory)
                for stage in plan['stages']:
                    plan.update(phase='preflight', current=stage['id'])
                    self.verify_before(plan, stage, runs[stage['id']])
                for stage in plan['stages']:
                    plan.update(phase='maintenance', current=stage['id'])
                    self.verify_before(plan, stage, runs[stage['id']])
                    stage['status'] = 'running'
                    self.save(plan)
                    self.run_stage(plan, stage, runs, Path(name))
                    stage['status'] = 'verified'
                    self.save(plan)
            plan['state'] = 'completed'
        except (RequestError, CatalogError, *MCP_TRANSACTION_ERRORS, BadZipFile) as exc:
            failure = {'phase': plan['phase'], 'id': plan.get('current'),
                       'detail': str(exc) if isinstance(exc, (RequestError, CatalogError, RuntimeError)) else
                       'Не удалось завершить обслуживание CHR'}
            plan.update(state='failed', failure=failure)
            for stage in plan['stages']:
                if stage['status'] == 'running':
                    stage['status'] = 'failed'
        finally:
            with self.lab.lock:
                try:
                    if plan['state'] == 'running':
                        plan.update(state='needs_review', interrupted=True)
                    plan.pop('current', None)
                    plan['finishedAt'] = datetime.now(timezone.utc).isoformat()
                    self.save(plan)
                finally:
                    self.release(runs)

    def run_stage(self, plan, stage, runs, directory):
        slot, version = stage['id'], stage['version']
        job = {'status': 'queued', 'version': version, 'expectedVersion': stage['before']['routeros'],
               'names': sorted(stage['expected'].keys() - {'routeros'}), 'operation': stage['action']}
        with self.lab.lock:
            self.lab.package_installs[slot] = job
            node = self.lab.lookup(slot)
        try:
            if stage['action'] == 'upgrade':
                self.lab.install_packages_job(slot, version, job, prepared=directory / version,
                                              expected_inventory=stage['before'])
                if job['status'] != 'ready':
                    raise RequestError(job['error'], 502)
            else:
                self.lab.upload_and_reboot(slot, node, runs[slot], None, (), job)
            plan['phase'] = 'verification'
            self.save(plan)
            installed = self.lab.wait_package_inventory(slot)
            stage['after'] = installed
            stage['results'] = [{'type': 'ssh', 'id': slot, 'passed': installed == stage['expected']}]
            self.save(plan)
            if installed != stage['expected']:
                raise RequestError('SSH подтвердил связь, но версия или пакеты отличаются от плана', 409)
            with self.lab.lock:
                job.update(status='ready', installed=sorted(installed))
            self.lab.check_management(slot, runs[slot])
            for check in stage['checks']:
                if check['type'] == 'ssh':
                    continue
                result = self.checks.run_check(plan['maintenance'], check, runs[check['id']].instance_id)
                stage['results'].append(result)
                self.save(plan)
                if not result['passed']:
                    raise RequestError(f"Контрольная проверка {check['type']} на CHR {check['id']} не прошла", 409)
        finally:
            with self.lab.lock:
                if self.lab.package_busy(slot):
                    job.update(status='failed', error='Перезапуск CHR не подтверждён')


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


def probe_connection(host, port, token, tls_pin=None, requested=MCP_HTTP_VERSIONS[0]):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
               'Authorization': f'Bearer {token}'}

    def request(method, params=None, identifier=None):
        message = {'jsonrpc': '2.0', 'method': method}
        if identifier is not None:
            message['id'] = identifier
        if params is not None:
            message['params'] = params
        if tls_pin:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE  # Authenticate against this server's leaf before sending its token.
            conn = HTTPSConnection(host, port, timeout=4, context=context)
        else:
            conn = HTTPConnection(host, port, timeout=4)
        try:
            if tls_pin:
                conn.connect()
                if not hmac.compare_digest(hashlib.sha256(conn.sock.getpeercert(binary_form=True)).digest(), tls_pin):
                    raise McpError('Сертификат панели изменился.', 502)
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
        ready = request('initialize', {'protocolVersion': requested, 'capabilities': {},
                                       'clientInfo': {'name': 'MikroTik Lab connection check', 'version': '1'}}, 1)
        version = ready.get('protocolVersion')
        if version not in MCP_HTTP_VERSIONS:
            raise McpError('Сервер использует неподдерживаемую версию протокола MCP.', 502)
        headers['MCP-Protocol-Version'] = version
        request('notifications/initialized')
        tools = request('tools/list', identifier=2).get('tools')
        if not isinstance(tools, list) or not all(isinstance(item, dict) and isinstance(item.get('name'), str) for item in tools):
            raise McpError('Сервер не вернул список инструментов MCP.', 502)
        info = ready.get('serverInfo')
        name = info.get('name') if isinstance(info, dict) else None
        return {'protocol': version, 'requested': requested, 'header': headers['MCP-Protocol-Version'],
                'transport': 'http', 'server': name[:100] if isinstance(name, str) else '',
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
        self.capture_exports = {}
        self.capture_slots = threading.BoundedSemaphore(2)
        self.startup_preview_key = secrets.token_bytes(32)
        self.recent = deque(maxlen=20)
        self.negotiations = deque(maxlen=40)
        self.alert_path = lab.state / 'security-events.json'
        self.audit_path = lab.state / 'mcp-audit.json'
        self.settings_path = lab.state / 'mcp-settings-snapshots.json'
        self.transactions = RouterTransactions(lab)
        self.rollouts = RouterRollouts(self.transactions)
        self.maintenance = ChrMaintenance(lab, self.rollouts)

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
                and name not in MCP_MAINTENANCE_TOOLS and name not in MCP_TOPOLOGY_TOOLS and name not in MCP_STARTUP_TOOLS
                or self.tool_read_only(name) or args.get('dryRun') is True):
            return
        failed = (data is None or data.get('state') in ('stale', 'needs_review')
                  or name in ('chr_apply_changes', 'chr_apply_fleet') and data.get('state') == 'rolled_back')
        outcome = ('failed' if failed else 'queued' if (
                   name in MCP_MAINTENANCE_TOOLS and name != 'chr_apply_maintenance'
                   or name == 'chr_apply_maintenance' and data.get('state') == 'running'
                   or name == 'lab_save_archive' and data.get('status') == 'saving')
                   or name in ('chr_apply_rollout', 'chr_rollback_rollout') and data.get('state') in ('applying', 'rolling_back')
                   else 'unchanged' if data.get('changed') is False else 'completed')
        event = {'at': datetime.now(timezone.utc).isoformat(), 'tool': name, 'outcome': outcome}
        if data and 'rollout' in data:
            event['rollout'] = data['rollout']
        if data and 'maintenance' in data:
            event['maintenance'] = data['maintenance']
        if type(args.get('id')) is int:
            event['deviceId'] = args['id']
        if type(args.get('port')) is int:
            event['port'] = args['port']
        if data and name == 'lab_create_node':
            event['deviceId'] = data['node']['id']
        if data and name == 'lab_delete_nodes':
            event['deviceIds'] = data['ids']
        if data and name in ('lab_create_link', 'lab_delete_link'):
            event['linkId'] = data['link']['id']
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
        if self.settings['maintenance']:
            available.update(MCP_MAINTENANCE_TOOLS)
        if self.settings['topologyWrite']:
            available.update(MCP_TOPOLOGY_TOOLS)
        if self.settings['scriptWrite']:
            available.update(MCP_STARTUP_TOOLS)
        return available

    def operation_summaries(self):
        # Read atomic history snapshots without nesting service and lab locks.
        summaries = []
        for service, key in ((self.maintenance, 'maintenance'), (self.rollouts, 'rollout')):
            lock = self.lab.lock if key == 'maintenance' else service.lock
            with lock:
                history = read_mcp_history(service.path)
                active = service.active
            for plan in history:
                state = plan['state']
                if state == 'planned' and plan['expires'] <= time.time():
                    state = 'expired'
                failure = plan.get('failure') or {}
                if state in ('running', 'applying', 'rolling_back') and plan[key] != active:
                    state = 'needs_review'
                    failure = failure or {'phase': plan.get('phase', state), 'id': plan.get('current'),
                                          'detail': 'Операция прервана. Проверьте состояние CHR.'}
                summary = {'operation': plan[key], 'state': state, 'kind': key,
                           'previewAt': plan.get('previewAt'), 'confirmedAt': plan.get('confirmedAt'),
                           'rollbackAt': plan.get('rollbackAt'), 'finishedAt': plan.get('finishedAt'), 'stages': [],
                           'failure': {k: failure[k] for k in ('phase', 'id', 'detail') if k in failure}}
                for stage in plan['stages']:
                    summary['stages'].append({
                        'id': stage['id'], 'action': stage.get('action', 'apply'),
                        'version': stage.get('version'),
                        'status': stage.get('status') or stage.get('apply', {}).get('state', 'pending'),
                        'rollback': stage.get('rollback', {}).get('state'),
                        'plannedChecks': [check['type'] for check in stage.get('checks', [])],
                        'checks': [{'type': result['type'], 'passed': result['passed']}
                                   for result in stage.get('results', [])]})
                summaries.append(summary)
        return sorted(summaries, key=lambda row: row['previewAt'] or '', reverse=True)

    def status(self):
        with self.lock:
            tools = self.tools()
            return {**{key: self.settings[key] for key in MCP_FLAGS},
                    'hasToken': bool(self.settings['token_hash']), 'tools': sorted(tools),
                    'toolDetails': {name: {'description': description, 'readOnly': self.tool_read_only(name)}
                                    for name, (description, _) in tools.items()},
                    'checks': list(self.recent), 'negotiations': [item.copy() for item in self.negotiations]}

    @staticmethod
    def tool_read_only(name):
        return (name in MCP_READ_TOOLS and name != 'chr_capture_settings'
                or name == 'lab_capture_filter'
                or name in ('chr_read_port_comment', 'chr_preview_startup_script', 'chr_plan_maintenance'))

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
            if not (self.settings['enabled'] and self.settings['links']):
                self.capture_exports.clear()
            return self.status()

    def rotate_token(self):
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            write_json(self.path, {**self.settings, 'token_hash': digest})
            self.settings['token_hash'] = digest
            self.sessions.clear()
            self.capture_exports.clear()
        return {'token': token}

    def check(self, panel_address, tls_pin=None, requested=MCP_HTTP_VERSIONS[0]):
        host, port = panel_address[:2]
        try:
            with self.lock:
                if not self.settings['enabled']:
                    raise McpError('Сначала включите встроенный MCP.')
                probe_token = secrets.token_urlsafe(32)
                self.probe_tokens.add(probe_token)
            try:
                ip = '127.0.0.1' if host == '0.0.0.0' else host
                result = probe_connection(ip, port, probe_token, tls_pin, requested)
            finally:
                with self.lock:
                    self.probe_tokens.discard(probe_token)
            check = {'ok': True, **result}
        except McpError as exc:
            check = {'ok': False, 'error': str(exc)}
        check.update(target='builtin', requested=requested, transport='http', at=datetime.now(timezone.utc).isoformat())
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

    def prune_capture_exports(self, now):
        for key in [key for key, entry in self.capture_exports.items() if entry['deadline'] <= now]:
            del self.capture_exports[key]

    def filtered_capture(self, identifier, values, *, export):
        if not isinstance(identifier, str):
            raise RequestError('Укажите идентификатор кабеля')
        try:
            frame_filter = PcapFilter(values)
        except ValueError as exc:
            raise RequestError('Некорректный фильтр PCAP') from exc
        if not self.capture_slots.acquire(blocking=False):
            raise RequestError('Слишком много запросов фильтрации PCAP', 429)
        try:
            with self.lab.lock:
                self.lab.find_link(identifier)
                capture = self.lab.fabric.call(self.lab.fabric.capture_snapshot(identifier))
            if capture is None:
                raise RequestError('На кабеле нет захвата PCAP', 404)
            generation, status, data = capture
            criteria = frame_filter.description()
            if criteria == {'protocol': 'any'}:
                frames, size, selected = status['frames'], len(data), data if export else None
            else:
                frames, size, selected = filter_pcap(data, frame_filter, export=export)
            result = {'id': identifier, 'filter': criteria, 'capture': status,
                      'matchedFrames': frames, 'pcapBytes': size}
            if export:
                with self.lock:
                    now = time.monotonic()
                    self.prune_capture_exports(now)
                    if (len(self.capture_exports) >= 8 or size + sum(len(entry['data']) for entry in
                            self.capture_exports.values()) > 2 * PCAP_LIMIT):
                        raise RequestError('Лимит временных экспортов PCAP исчерпан', 429)
                    key = secrets.token_hex(12)
                    filename = f'cable-{identifier}.pcap'
                    self.capture_exports[key] = {'id': identifier, 'generation': generation, 'data': selected,
                                                 'deadline': now + MCP_CAPTURE_TTL, 'filename': filename}
                result.update(downloadPath=f'/mcp/pcap/{key}', filename=filename, expiresIn=MCP_CAPTURE_TTL)
            return result
        finally:
            self.capture_slots.release()

    def download_capture_export(self, handler, key):
        if self.authorize(handler, legacy=False):
            raise McpError('Доступ к экспорту PCAP запрещён', 403)
        with self.lock:
            if not self.settings['links']:
                raise McpError('Разрешение управления кабелями выключено', 403)
            self.prune_capture_exports(time.monotonic())
            entry = self.capture_exports.get(key)
        if entry is None:
            raise McpError('Экспорт PCAP не найден или истёк', 404)
        with self.lab.lock:
            generation = self.lab.fabric.call(self.lab.fabric.capture_generation(entry['id']))
            if generation != entry['generation']:
                raise McpError('Исходный захват PCAP очищен или заменён', 404)
        handler.connection.settimeout(15)
        data = entry['data']
        handler.send_headers(len(data), 'application/vnd.tcpdump.pcap', attachment=entry['filename'])
        handler.wfile.write(data)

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
            versions = tuple(reversed(MCP_VERSIONS)) if legacy else MCP_HTTP_VERSIONS
            version = params.get('protocolVersion')
            result = {'protocolVersion': version if version in versions else versions[0],
                      'capabilities': {'tools': {}}, 'serverInfo': {'name': 'MikroTik Lab', 'version': '3'}}
        elif method == 'ping':
            result = {}
        elif method == 'tools/list':
            with self.lock:
                tools = self.tools()
            result = {'tools': [
                {'name': name, 'description': description,
                 **({'outputSchema': MCP_OUTPUTS[name]} if name in MCP_OUTPUTS else {}),
                 'inputSchema': {
                    'type': 'object', 'properties': properties,
                    'required': [key for key in properties if key not in MCP_OPTIONAL_ARGUMENTS.get(name, ())],
                    'additionalProperties': False}, 'annotations': {
                    'readOnlyHint': self.tool_read_only(name),
                    'destructiveHint': name in ('chr_static_ipv4', 'chr_change_record', 'chr_apply_changes', 'chr_rollback_changes',
                                               'chr_apply_fleet', 'chr_rollback_fleet', 'chr_apply_rollout',
                                               'chr_rollback_rollout', 'chr_radius_client',
                                               'chr_restore_backup', 'lab_restore_archive', 'chr_install_packages',
                                               'chr_upgrade_routeros', 'chr_apply_maintenance',
                                               'lab_delete_nodes', 'lab_delete_link',
                                               'chr_vpn_client', 'chr_vpn_credential', 'chr_vpn_tunnel',
                                               'chr_service_account', 'chr_service_settings', 'chr_manage_file',
                                               'chr_telemetry', 'chr_app_control',
                                               'chr_save_startup_script')}}
                for name, (description, properties) in tools.items()
            ]}
        elif method == 'tools/call' and not probe:
            name, arguments = params.get('name'), params.get('arguments', {})
            with self.lock:
                spec = self.tools().get(name) if isinstance(name, str) else None
            if (spec is None or not isinstance(arguments, dict)
                    or not (spec[1].keys() - MCP_OPTIONAL_ARGUMENTS.get(name, set()) <= arguments.keys() <= spec[1].keys())):
                return rpc_error(identifier, -32602, 'Unknown tool or invalid arguments')
            try:
                data = self.run_tool(name, arguments)
                self.audit_change(name, arguments, data)
                result = {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False)}]}
                if name in MCP_OUTPUTS:
                    result['structuredContent'] = data
            except RequestError as exc:
                self.audit_change(name, arguments)
                result = {'isError': True, 'content': [{'type': 'text', 'text': str(exc)}]}
            except (OSError, ValueError):
                self.audit_change(name, arguments)
                result = {'isError': True, 'content': [{'type': 'text', 'text': 'Lab operation failed.'}]}
        else:
            return rpc_error(identifier, -32601, 'Method not found')
        return rpc_reply(identifier, result=result)

    def startup_script(self, args, *, save):
        script = validate_script(args['script'])
        try:
            list(statements(script))
        except RscError as exc:
            raise RequestError(str(exc)) from exc
        with self.lab.lock:
            node = self.lab.lookup(args['id'])
            if node.get('kind', 'router') != 'router':
                raise RequestError('Скрипт запуска доступен только для CHR')
            current = node.get('script', '')
            current_mode = node.get('script_mode', 'always')
            mode = startup_script_mode(args.get('mode', current_mode))
            target = {key: node.get(key) for key in ('id', 'name', 'ports', 'routeros_version')}
            payload = json.dumps([target, current, current_mode, script, mode], sort_keys=True).encode()
            preview = hmac.new(self.startup_preview_key, payload, hashlib.sha256).hexdigest()
            changed = current != script or current_mode != mode
            result = {'id': node['id'], 'name': node['name'], 'bytes': len(script.encode()),
                      'lines': len(script.splitlines()), 'mode': mode,
                      'runsOn': 'nextStart' if mode == 'always' else 'oncePerRevisionAndDisk'}
            if not save:
                return {**result, 'script': script, 'preview': preview, 'wouldChange': changed,
                        'replacesExisting': current != script and bool(current.strip())}
            supplied = args['preview']
            if args['confirmed'] is not True:
                raise RequestError('Подтвердите сохранение скрипта запуска')
            if not isinstance(supplied, str) or not re.fullmatch(r'[0-9a-f]{64}', supplied) or not hmac.compare_digest(preview, supplied):
                raise RequestError('Скрипт или параметры CHR изменились. Откройте предпросмотр заново.', 409)
            if changed:
                self.lab.edit_node(node['id'], {'script': script, 'scriptMode': mode})
            return {**result, 'changed': changed}

    def p2_read(self, name, args):
        slot = args['id']
        if name == 'chr_export_rsc':
            if args['scope'] not in P2_EXPORTS:
                raise ValueError('Выберите раздел экспорта')
            return self.lab.router_rest_operation(slot, lambda router, _: router.configuration_rsc(args['scope']))
        if name == 'chr_read_managed_file':
            if not isinstance(args['name'], str) or not P2_FILE_NAME.fullmatch(args['name']):
                raise ValueError('Укажите управляемый текстовый файл')
            return self.lab.router_rest_operation(slot, lambda router, _: router.p2_file_action(args['name'], 'read', '', ''))
        if name == 'chr_passive_audit':
            return self.lab.router_rest_operation(slot, self.p2_audit)
        view, limit, offset = (args[key] for key in ('view', 'limit', 'offset'))
        if (not isinstance(view, str) or type(limit) is not int or not 1 <= limit <= 50
                or type(offset) is not int or not 0 <= offset <= 100000):
            raise ValueError('Выберите представление и страницу')

        def page(router, _):
            if name == 'chr_metrics' and view in P2_METRICS:
                path, fields = P2_METRICS[view]
                rows = router.view_rows(path, fields)
                if view == 'wan-checks':
                    rows = netwatch_wan_rows(rows)
            elif name == 'chr_p2_inventory' and view in ('containers', 'apps', 'capabilities'):
                return router.p2_apps({'containers': 'container', 'apps': 'app', 'capabilities': 'capabilities'}[view],
                                      '', 'list', {}, limit=limit, offset=offset)
            elif name == 'chr_p2_inventory' and view in P2_INVENTORY_TABLES:
                rows = [{'resource': path, **row} for path, fields in P2_INVENTORY_TABLES[view].items()
                        for row in router.view_rows(path, fields, limit=512 * 1024)]
                if view == 'files':
                    rows = [row for row in rows if P2_FILE_NAME.fullmatch(row.get('name', ''))]
            else:
                raise RequestError('Выберите поддерживаемое представление')
            return {'view': view, 'rows': rows[offset:offset + limit], 'total': len(rows), 'offset': offset,
                    'hasMore': offset + limit < len(rows)}

        return self.lab.router_rest_operation(slot, page)

    @staticmethod
    def p2_audit(router, _):
        seen = []
        for row in router.view_rows('ip/service', 'name address disabled'):
            if row.get('disabled') in ('false', False) and row.get('name') in ('telnet', 'ftp'):
                seen.append({'code': f"plain-{row['name']}", 'service': row['name'], 'address': row.get('address', '')})
        if router.view_rows('snmp', 'enabled') in ([{'enabled': True}], [{'enabled': 'true'}]):
            if any(row.get('security') != 'private' or row.get('write-access') in (True, 'true')
                   for row in router.view_rows('snmp/community', 'security write-access')):
                seen.append({'code': 'snmp-not-readonly-authpriv'})
        return {'findings': [{'id': hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest(), **item}
                             for item in seen]}

    def p2_write(self, tool, args):
        if args['confirmed'] is not True:
            raise ValueError('Подтвердите выбранную операцию')
        slot = args['id']
        if tool == 'chr_review_audit':
            finding, decision = args['finding'], args['decision']
            if not isinstance(finding, str) or not re.fullmatch(r'[0-9a-f]{64}', finding) or decision not in ('accepted','dismissed'):
                raise ValueError('Укажите ID вывода аудита и решение')
            current = self.lab.router_rest_operation(slot, self.p2_audit)
            if finding not in {item['id'] for item in current['findings']}:
                raise ValueError('Вывод изменился, запустите аудит повторно')
            entry = {'id': slot, 'finding': finding, 'decision': decision, 'at': datetime.now(timezone.utc).isoformat()}
            path = self.lab.state / 'mcp-audit-reviews.json'
            with self.lock:
                existing = read_mcp_history(path)
                write_json(path, [entry, *[item for item in existing if (item.get('id'), item.get('finding'))
                                            != (slot, finding)][:MCP_AUDIT_LIMIT - 1]])
            return entry
        name, action, kind, options = (args.get(key, '') for key in ('name', 'action', 'kind', 'options'))
        secret = args.get('secret', '')
        if not isinstance(name, str) or not isinstance(action, str) or not isinstance(kind, str):
            raise ValueError('Укажите допустимое имя, тип и действие')
        if tool == 'chr_manage_file':
            content, expected = args['text'], args['expectedSha256']
            if (not P2_FILE_NAME.fullmatch(name) or action not in ('add', 'remove') or not isinstance(content, str)
                    or '\x00' in content or len(content.encode()) > P2_FILE_LIMIT or not isinstance(expected, str)
                    or action == 'add' and expected
                    or action == 'remove' and (content or not re.fullmatch(r'[0-9a-f]{64}', expected))):
                raise ValueError('Укажите допустимый текст или текущий SHA-256 для удаления')
            return self.lab.router_rest_operation(slot, lambda router, _: {
                'resource': 'managed-file', **router.p2_file_action(name, action, content, expected)})
        if not isinstance(options, dict) or not isinstance(secret, str) or len(secret) > 128 or secret and not secret.isprintable():
            raise ValueError('Укажите допустимые параметры и реквизиты')
        options = dict(options)
        if tool != 'chr_service_settings' and not P2_NAME.fullmatch(name):
            raise ValueError('Имя управляемого объекта должно начинаться с mcp-')

        def fields(required=(), optional=()):
            if not options.keys() >= set(required) or options.keys() - set((*required, *optional)):
                raise ValueError('Укажите только поля выбранной операции')

        def label(value):
            if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@-]{0,62}', value):
                raise ValueError('Некорректное имя параметра RouterOS')

        def address(key):
            value = options[key]
            if not isinstance(value, str):
                raise ValueError('Укажите IP-адрес')
            options[key] = str(router_ipv6_address(value) if ':' in value else router_data_address(value))

        def prefix(key, host_only=False):
            value = options[key]
            if not isinstance(value, str):
                raise ValueError('Укажите подсеть назначения')
            network = ipaddress.ip_network(value)
            if (network.prefixlen == 0 or host_only and network.prefixlen != network.max_prefixlen
                    or network.version == 4 and network.overlaps(MANAGEMENT_SUBNET)):
                raise ValueError('Укажите ограниченную подсеть вне сети управления')
            options[key] = str(network)

        def number(key, low, high):
            if type(options[key]) is not int or not low <= options[key] <= high:
                raise ValueError('Числовой параметр вне диапазона')

        def password():
            if len(secret) < 8:
                raise ValueError('Введите пароль длиной от 8 до 128 символов')

        def run(operation, port=None):
            if port is not None:
                return self.lab.router_port_operation(slot, port, operation)
            return self.lab.router_rest_operation(slot, lambda router, mac: {
                'resource': tool.removeprefix('chr_'), **operation(router, mac)}, exclusive=True)

        if tool in ('chr_vpn_client', 'chr_vpn_credential', 'chr_vpn_tunnel'):
            if action not in P2_OBJECT_ACTIONS and (tool, kind, action) != ('chr_vpn_credential', 'wireguard', 'key'):
                raise ValueError('Операция VPN недоступна')
            port = None
            if tool == 'chr_vpn_client' and kind in P2_CLIENTS:
                if action == 'add':
                    password()
                    if kind == 'pppoe':
                        fields(('user', 'port'), ('profile','serviceName'))
                        number('port', 1, MAX_CHR_PORTS)
                        port = options['port']
                    else:
                        fields(('user', 'server'), ('profile','serverPort','protocol','certificate'))
                        address('server')
                        if 'serverPort' in options:
                            number('serverPort', 1, 65535)
                        if options.get('protocol', 'tcp') not in ('tcp','udp'):
                            raise ValueError('Выберите TCP или UDP')
                    for key in options.keys() & {'user','profile','serviceName','certificate'}:
                        label(options[key])
                else:
                    fields()
                    if secret:
                        raise ValueError('Пароль требуется только при создании')
                return run(lambda router, mac: router.vpn_client(kind, name, action, options, secret, mac), port)
            if tool == 'chr_vpn_credential' and kind in ('ppp','ipsec','wireguard'):
                if kind == 'wireguard':
                    fields(('publicKey',))
                    check_wireguard_public_key(options['publicKey'])
                    if action != 'key':
                        raise ValueError('Выберите замену ключа пира')
                    if secret:
                        check_wireguard_public_key(secret)
                elif action == 'add':
                    fields(optional=('profile','service') if kind == 'ppp' else ())
                    if options.get('service', 'pppoe') not in ('pppoe','ovpn','l2tp','sstp'):
                        raise ValueError('Выберите сервис PPP')
                    label(options.get('profile', 'default'))
                    password()
                else:
                    fields()
                    if secret:
                        raise ValueError('Пароль требуется только при создании')
                return run(lambda router, _: router.vpn_credential(kind, name, action, options, secret))
            if tool == 'chr_vpn_tunnel' and kind in P2_TUNNELS:
                if action == 'add':
                    fields(('local', 'remote', 'tunnelId') if kind == 'eoip' else ('local', 'remote'))
                    for key in ('local','remote'):
                        options[key] = str(router_data_address(options[key]))
                    if options['local'] == options['remote']:
                        raise ValueError('Укажите разные адреса туннеля')
                    if kind == 'eoip':
                        number('tunnelId', 1, 65535)
                else:
                    fields()
                return run(lambda router, _: router.vpn_tunnel(kind, name, action, options))
        if tool == 'chr_pki':
            if action == 'csr':
                fields(('commonName',))
                options['commonName'] = router_dns_name(options['commonName'])
                password()
            elif action == 'import':
                fields(('pem',))
                pem = options['pem']
                if secret or not isinstance(pem, str) or len(pem) > P2_FILE_LIMIT or not P2_PEM.fullmatch(pem.strip()):
                    raise ValueError('Загрузите только публичные сертификаты в PEM')
            elif action == 'trust':
                fields(('stores',))
                stores = options['stores']
                if (secret or not isinstance(stores, list) or len(stores) > len(P2_CERT_STORES)
                        or any(store not in P2_CERT_STORES for store in stores) or len(stores) != len(set(stores))):
                    raise ValueError('Укажите разрешённые хранилища доверия')
            elif action == 'bind':
                fields(('requestName',))
                if not isinstance(options['requestName'], str) or not P2_NAME.fullmatch(options['requestName']):
                    raise ValueError('Укажите имя управляемого запроса CSR')
                password()
            else:
                raise ValueError('Действие PKI недоступно')
            return run(lambda router, _: router.p2_certificate(name, action, options, secret))
        if tool == 'chr_service_account':
            if kind not in ('group','user') or action not in (('add','remove') if kind == 'group' else P2_OBJECT_ACTIONS):
                raise ValueError('Некорректное действие для сервисной учётной записи или группы')
            if action == 'add' and kind == 'group':
                fields(('policies',))
                policies = options['policies']
                if (secret or not isinstance(policies, list) or not 1 <= len(policies) <= 5 or 'read' not in policies
                        or any(value not in ('read','ssh','api','rest-api','test') for value in policies)):
                    raise ValueError('Выберите политики чтения и допуска к сервисам')
            elif action == 'add':
                fields(('group','address'))
                if not isinstance(options['group'], str) or not P2_NAME.fullmatch(options['group']):
                    raise ValueError('Укажите управляемую группу')
                prefix('address')
                password()
            else:
                fields()
                if secret:
                    raise ValueError('Пароль требуется только при создании')
            return run(lambda router, _: router.p2_account(kind, name, action, options, secret))
        if tool == 'chr_service_settings':
            fields(optional=('disabled','certificate'))
            expected = args['expected']
            if (name not in P2_SERVICE_NAMES or not options or not isinstance(expected, dict) or set(expected) != set(options)
                    or 'disabled' in options and (type(options['disabled']) is not bool or expected['disabled'] not in ('true','false'))
                    or 'certificate' in options and (name not in ('www-ssl','api-ssl') or not isinstance(options['certificate'], str)
                                                       or not P2_NAME.fullmatch(options['certificate']) or not isinstance(expected['certificate'], str))):
                raise ValueError('Укажите выбранную службу, текущие и новые параметры')
            return run(lambda router, _: router.p2_service(name, expected, options))
        if tool == 'chr_telemetry':
            secrets = args['secrets']
            if not isinstance(secrets, dict):
                raise ValueError('Укажите объект учётных данных')
            actions = {'snmp-user': ('add','remove'), 'snmp-agent': ('enable','disable'),
                       'ipfix-target': ('add','remove'), 'ipfix-agent': ('enable','disable'),
                       'netwatch': P2_OBJECT_ACTIONS, 'syslog': P2_OBJECT_ACTIONS}
            if kind not in actions or action not in actions[kind]:
                raise ValueError('Некорректное действие телеметрии')
            if (kind, action) == ('snmp-user','add'):
                fields(('address',))
                prefix('address', host_only=True)
                if (set(secrets) != {'auth','privacy'} or any(not isinstance(value, str) or not 8 <= len(value) <= 64
                        or not value.isprintable() for value in secrets.values()) or secrets['auth'] == secrets['privacy']):
                    raise ValueError('Введите два разных пароля SNMPv3 длиной 8–64 символа')
            else:
                if secrets:
                    raise ValueError('Для выбранной операции секреты не нужны')
                if kind == 'ipfix-target' or (kind, action) == ('syslog','add'):
                    fields(('host','port','topic') if kind == 'syslog' else ('host','port'))
                    address('host')
                    number('port', 1, 65535)
                    if kind == 'syslog' and options['topic'] not in LOG_NETWORK_TOPICS:
                        raise ValueError('Выберите сетевую тему журнала')
                elif (kind, action) == ('netwatch','add'):
                    fields(('host', 'interval'), ('type', 'sourceAddress', 'vrf', 'port', 'httpCodes', 'dnsServer', 'recordType'))
                else:
                    fields()
            return run(lambda router, _: router.p2_telemetry(kind, name, action, options, secrets))
        if tool == 'chr_app_control':
            if kind not in ('container','app') or action not in (('start','stop') if kind == 'app' else ('add','start','stop','remove')):
                raise ValueError('Операция с приложением недоступна')
            if action == 'add':
                fields(('file','interface','rootDir'))
                for key, pattern in (('file', r'(?:[A-Za-z0-9_-]+/)?mcp-[A-Za-z0-9_-]+\.tar'),
                                     ('rootDir', r'(?:[A-Za-z0-9_-]+/)?mcp-[A-Za-z0-9_-]+')):
                    if not isinstance(options[key], str) or len(options[key]) > 120 or not re.fullmatch(pattern, options[key]):
                        raise ValueError('Укажите локальный TAR и выделенный каталог на диске CHR')
                if not isinstance(options['interface'], str) or not P2_NAME.fullmatch(options['interface']):
                    raise ValueError('Укажите управляемый интерфейс VETH')
            else:
                fields()
            return run(lambda router, _: router.p2_apps(kind, name, action, options))
        raise ValueError('Неизвестная операция P2')

    def run_tool(self, name, args):
        lab = self.lab
        if name in MCP_P2_TOOL_NAMES:
            try:
                return self.p2_read(name, args) if name in MCP_READ_TOOLS else self.p2_write(name, args)
            except (TypeError, ValueError) as exc:
                raise RequestError('Проверьте параметры операции P2') from exc
        if name == 'lab_create_node':
            device = args['device']
            if (not isinstance(device, dict) or set(device) - MCP_DEVICE['properties'].keys()
                    or not set(MCP_DEVICE['required']) <= device.keys()
                    or not isinstance(device['kind'], str) or device['kind'] not in KINDS):
                raise RequestError('Укажите тип, имя, число портов и координаты устройства')
            if device['kind'] != 'router' and device.keys() & {'routeros_version', 'memory_mib', 'vcpus', 'chr_profile'}:
                raise RequestError('Образ RouterOS, RAM и vCPU доступны только для CHR')
            return {'node': lab.add_node(device), 'changed': True}
        if name == 'lab_update_node':
            resources = chr_resources(args)
            if not resources:
                raise RequestError('Укажите RAM или vCPU')
            slot = args['id']
            with lab.lock:
                before = lab.lookup(slot)
                lab.edit_node(slot, resources)
                after = lab.lookup(slot)
                return {'id': slot, 'changed': any(before.get(key) != after.get(key) for key in resources),
                        'memory_mib': after.get('memory_mib', CHR_MEMORY_MIB[0]),
                        'vcpus': after.get('vcpus', CHR_VCPUS[0])}
        if name == 'lab_delete_nodes':
            if args['confirmed'] is not True:
                raise RequestError('Подтвердите удаление устройств и подключённых кабелей')
            return {'ids': lab.delete_nodes(args['ids']), 'changed': True}
        if name == 'lab_create_link':
            return {'link': lab.update_link(args), 'changed': True}
        if name == 'lab_delete_link':
            if args['confirmed'] is not True or not isinstance(args['id'], str):
                raise RequestError('Укажите идентификатор и подтвердите удаление кабеля')
            return {'link': lab.update_link(args['id'], delete=True), 'changed': True}
        if name in MCP_STARTUP_TOOLS:
            return self.startup_script(args, save=name == 'chr_save_startup_script')
        if name == 'chr_package_status':
            return {'id': args['id'], **lab.router_packages(args['id'], inventory=True)}
        if name == 'chr_maintenance_status':
            return self.maintenance.status(args['maintenance'])
        if name == 'chr_plan_maintenance':
            try:
                return self.maintenance.prepare(args['stages'])
            except CatalogError as exc:
                raise RequestError(str(exc), exc.status) from exc
        if name == 'chr_apply_maintenance':
            return self.maintenance.execute(args['maintenance'], args['confirmed'])
        if name == 'chr_package_catalog' or name in MCP_MAINTENANCE_TOOLS:
            try:
                if name == 'chr_package_catalog':
                    return lab.chr.packages(args['version'])
                if name == 'chr_download_packages':
                    if args['confirmed'] is not True:
                        raise RequestError('Подтвердите загрузку пакетов RouterOS')
                    result = lab.chr.enqueue_packages(args['version'], args['packages'])
                    return {'version': args['version'], 'packageQueue': [job for job in result['packageQueue']
                            if job['version'] == args['version'] and job['name'] in args['packages']]}
                if not valid_version(args['expectedVersion']) or name == 'chr_upgrade_routeros' and not valid_version(args['version']):
                    raise RequestError('Укажите ожидаемую и целевую версии RouterOS')
                return {'id': args['id'], **lab.install_packages(args['id'], args['packages'], args['confirmed'],
                        expected_version=args['expectedVersion'], upgrade_version=args.get('version'))}
            except CatalogError as exc:
                raise RequestError(str(exc), exc.status) from exc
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
        if name == 'chr_plan_rollout':
            return self.rollouts.prepare(args['stages'])
        if name == 'chr_rollout_status':
            return self.rollouts.status(args['rollout'])
        if name in ('chr_apply_rollout', 'chr_rollback_rollout'):
            return self.rollouts.execute(args['rollout'], args['confirmed'], rollback=name == 'chr_rollback_rollout')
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
                    image = node.get('routeros_version', DEFAULT_VERSION)
                    version = lab.installed_chr_version(node['id'])
                    major = int((version or image).split('.', 1)[0])
                    devices.append({'id': node['id'], 'name': node['name'], 'imageVersion': image,
                                    'installedVersion': version or None, 'latestStableInCatalog': stable.get(major, (None, None))[1]})
            return {'devices': devices, 'catalogUpdated': catalog['updated'], 'defaultVersion': catalog['defaultVersion']}
        if name == 'chr_version_changelog':
            try:
                notes = lab.chr.changelog(args['version'])
            except CatalogError as exc:
                raise RequestError(str(exc), exc.status) from exc
            text = notes['text']
            return {**notes, 'text': text[:24000], 'truncated': len(text) > 24000}
        if name in ('lab_capture_filter', 'lab_capture_export'):
            return self.filtered_capture(args['id'], args['filter'], export=name == 'lab_capture_export')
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
            fields = ('name', 'kind', 'x', 'y', 'ports', 'role', 'comment', 'chr_profile')
            return {'title': {'saved': saved['title'], 'current': current['title']},
                    'devices': self.compare_records(saved['nodes'], current['nodes'], fields),
                    'links': self.compare_records(saved['links'], current['links'], ('a', 'b', 'enabled'))}
        if name == 'lab_save_archive':
            if 'requestId' in args:
                job, _ = lab.queue_configuration_save(args['name'], args['folder'], args['requestId'])
                if job['status'] == 'failed':
                    raise RequestError(job['error'])
                return job
            try:
                return lab.save_configuration(args['name'], args['folder'])
            except ArchiveError as exc:
                raise RequestError(str(exc)) from exc
        if name == 'lab_restore_archive':
            if args['confirmed'] is not True:
                raise RequestError('Подтвердите восстановление выбранной конфигурации')
            stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d_%H-%M-%S')
            backup = lab.load_configuration(args['id'], args['folder'], f'MCP backup {stamp}')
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
                events = read_mcp_history(self.audit_path)
            for summary in self.operation_summaries():
                if summary['finishedAt']:
                    key = summary['kind']
                    tool = 'chr_apply_maintenance' if key == 'maintenance' else 'chr_apply_rollout'
                    if summary['rollbackAt']:
                        tool = 'chr_rollback_rollout'
                    events.append({'at': summary['finishedAt'], 'tool': tool, key: summary['operation'],
                                   'outcome': summary['state'], 'phase': 'finished'})
            events.sort(key=lambda event: event['at'], reverse=True)
            return {'events': events[:MCP_AUDIT_LIMIT]}
        if name == 'chr_catalog':
            return {'views': {view: projection.split() for view, (_, projection) in ROUTER_VIEWS.items()},
                    'diagnostics': {'print': list(DIAGNOSTIC_COMMANDS), 'monitor': list(MCP_MONITORS),
                                    'export': list(P2_EXPORTS)},
                    'chrProfiles': CHR_PROFILES,
                    'administration': {'inventory': [*P2_INVENTORY_TABLES, 'containers', 'apps', 'capabilities'],
                                       'configurationExportScopes': list(P2_EXPORTS),
                                       'metrics': list(P2_METRICS), 'managedObjectPattern': P2_NAME.pattern},
                    'policyTables': {resource: {'fields': table.fields.split(), 'requiredForAdd': table.required.split(),
                                                'ordered': table.ordered, 'actions': table.actions.split(),
                                                'operations': table.operations}
                                     for resource, table in POLICY_TABLES.items()},
                    'records': {item: list(keys + fields) for item, (_, keys, fields) in ROUTER_RECORDS.items()
                                if item not in L2_SETTINGS},
                    'snapshotSections': {name: fields.split() for name, fields in ROUTER_CONFIG_VIEWS.items()},
                    'transactionUpdates': {'port-comment': ['port', 'expected', 'comment']},
                    'stagedRollout': {
                        'preview': 'Prepare one transaction per CHR with chr_plan_changes, then use chr_plan_rollout.',
                        'checks': 'Every stage verifies REST. Add up to three explicit ping or exact active route checks.',
                        'apply': 'Confirm with chr_apply_rollout and poll chr_rollout_status for each result.',
                        'rollback': 'Use chr_rollback_rollout to reverse applied stages in order from last to first.',
                    },
                    'stagedMaintenance': {
                        'preview': 'Use chr_plan_maintenance with one ordered stage per running CHR.',
                        'upgrade': 'Include version and packages. An empty array keeps the existing packages.',
                        'reboot': 'Use action=reboot for an in-guest restart with the same version and packages.',
                        'checks': 'Verify version and packages over SSH and check REST after each stage. '
                                  'Optionally add ping or exact active route checks.',
                        'apply': 'Confirm with chr_apply_maintenance and poll chr_maintenance_status.',
                    },
                    'networkServiceReferences': {
                        'settings': 'Use recordId=settings for DNS and the NTP client and server settings.',
                        'interface-port': 'Data port number resolved by original MAC.',
                        'add-default-route': 'Boolean for DHCP and DHCPv6 clients.',
                        'servers': 'Comma-separated IPv4 or IPv6 addresses. Use an empty string to clear DNS servers.',
                        'dhcp-server': 'Comma-separated DHCP server addresses matching the relay address family.',
                        'request': 'DHCPv6 client request: address, prefix, or address,prefix.',
                        'dns-static': 'Use chr_change_record or chr_plan_changes with dns-a, dns-aaaa, or dns-cname.',
                    },
                    'wifiReferences': {
                        'wifi-capsman': 'Use recordId=settings. To enable the manager, bind it to CHR data ports with listen-ports.',
                        'listen-ports': 'Array of distinct data port numbers, resolved by original MAC.',
                        'wifi-cap-client': 'Use recordId=settings. Set enabled, comma-separated manager IP addresses, '
                                           'discovery-ports, or the name of a slaves-datapath profile. '
                                           'Supply an address or discovery ports before enabling the client.',
                        'discovery-ports': 'Array of distinct data port numbers. An empty array clears configured Layer 2 discovery interfaces.',
                        'monitoring': 'Use chr_read with wifi-remote-caps for connected APs and wifi-registrations for associated clients.',
                        'wifi-configurations': 'Reference the security, channel, and datapath profiles by name.',
                        'wifi-provisioning': 'Ordered rules. Reference a master profile and optional comma-separated slave profiles.',
                        'wifi-security': 'Use this table for non-secret profile settings. Set Wi-Fi passphrases in RouterOS.',
                    },
                    'mplsReferences': {
                        'vrf-ports': 'Array of distinct data port numbers, resolved by original MAC.',
                        'interface-port': 'Data port number, resolved by original MAC.',
                        'routeTargets': 'One or more AS:number or IPv4:number values, separated by commas.',
                        'bgp-vpn': 'Use a non-main VRF and a BGP connection with the vpnv4 address family.',
                        'bgp-vpls': 'Use a bridge and a BGP connection with the l2vpn address family.',
                    },
                    'routeFilterRule': {'action': ['accept', 'reject'],
                                        'prefix': 'Optional IPv4 or IPv6 CIDR. Matches exactly without lengths.',
                                        'minLength': 'Optional minimum prefix length. Requires maxLength.',
                                        'maxLength': 'Optional maximum prefix length. Requires minLength.'},
                    'transactionSettings': {item: list(keys + fields) for item, (_, keys, fields) in ROUTER_RECORDS.items()
                                            if item in L2_SETTINGS},
                    'l2References': {'interface-list': {'include': 'list names[]', 'exclude': 'list names[]'},
                                     'interface-list-member': {'interface': 'data port number or logical interface name'},
                                     'bridge-vlan': {'vlan-ids': '1–4094, comma-separated IDs or ranges',
                                                     'tagged': 'data port numbers or logical interface names[]',
                                                     'untagged': 'data port numbers or logical interface names[]'},
                                     'bonding': {'slaves': 'data port numbers[]'}},
                    'transactionUpdateRecords': sorted(ROUTER_UPDATE_RECORDS),
                    'transactionRemoveRecords': sorted(ROUTER_RECREATE_FIELDS)}
        if name in ('chr_read', 'chr_read_fleet'):
            return self.read_router_views(args, fleet=name == 'chr_read_fleet')
        if name == 'chr_policy_table':
            resource, limit, offset = (args[key] for key in ('resource', 'limit', 'offset'))
            if (not isinstance(resource, str) or resource not in POLICY_TABLES or type(limit) is not int
                    or not 1 <= limit <= 50 or type(offset) is not int or not 0 <= offset <= 100000):
                raise RequestError('Выберите таблицу политики и корректную страницу')
            return lab.router_rest_operation(args['id'], lambda router, _: RouterPolicy(router).read(resource, limit, offset))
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
        if name == 'chr_dns_probe':
            if 'vrf' in args and not isinstance(args['vrf'], str):
                raise RequestError('Укажите имя отдельной VRF')

            def resolve(router, _):
                try:
                    return router.dns_probe(args['name'], args['server'], args['type'], args.get('vrf'))
                except ValueError as exc:
                    raise RequestError(str(exc)) from exc
            return lab.router_rest_operation(args['id'], resolve)
        if name == 'chr_bridge_port_vlan':
            vlan = args['vlan']
            if vlan is not None and (type(vlan) is not int or not 1 <= vlan <= 4094):
                raise RequestError('Укажите VLAN от 1 до 4094 или null для сводки порта')
            return lab.router_port_operation(args['id'], args['port'],
                                             lambda router, mac: router.bridge_port_vlan(mac, vlan))
        if name == 'chr_diagnostic':
            slot, operation, target = args['id'], args['operation'], args['target']
            if not isinstance(target, str):
                raise RequestError('Выберите операцию и цель диагностики из chr_catalog')
            if operation == 'print' and target in DIAGNOSTIC_COMMANDS and 'port' not in args:
                result = lab.router_diagnostics(slot, target)
            elif operation == 'export' and target in P2_EXPORTS and 'port' not in args:
                result = lab.router_rest_operation(slot, lambda router, _: router.configuration_rsc(target, time_limit=12))
            elif operation == 'monitor' and target in MCP_MONITORS:
                result = lab.router_port_operation(slot, args.get('port'), lambda router, mac:
                                                   router.port_traffic(mac) if target == 'port-traffic' else
                                                   router.ethernet_status(mac))
            else:
                raise RequestError('Выберите операцию и цель диагностики из chr_catalog')
            return {'id': slot, 'operation': operation, 'target': target, **result}
        if name in ('chr_torch', 'chr_log_watch'):
            seconds, limit = args['seconds'], args['limit']
            if (type(seconds) is not int or not 1 <= seconds <= DIAGNOSTIC_WINDOW_LIMIT
                    or type(limit) is not int or not 1 <= limit <= DIAGNOSTIC_WINDOW_ROWS):
                raise RequestError(f'Укажите от 1 до {DIAGNOSTIC_WINDOW_LIMIT} секунд и от 1 до {DIAGNOSTIC_WINDOW_ROWS} строк')
            if name == 'chr_torch':
                protocol = args['protocol']
                if protocol not in TORCH_PROTOCOLS:
                    raise RequestError('Выберите протокол Torch')
                return lab.router_port_operation(args['id'], args['port'],
                                                 lambda router, mac: router.torch(mac, seconds, protocol, limit))
            topic = args['topic']
            if topic not in ('', *LOG_TOPICS):
                raise RequestError('Выберите тему журнала RouterOS')
            return lab.router_rest_operation(args['id'], lambda router, _: router.log_watch(seconds, topic, limit))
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
            if (topic not in ('', *LOG_TOPICS) or type(limit) is not int or not 1 <= limit <= 50
                    or type(offset) is not int or not 0 <= offset <= 100000):
                raise RequestError('Выберите тему и страницу журнала RouterOS')

            def read_log(router, _):
                fields = 'time topics message' if topic in LOG_NETWORK_TOPICS else 'time topics'
                entries = []
                for row in reversed(router.view_rows('log', fields)):
                    topics = set(row.get('topics', '').split(','))
                    if topic and topic not in topics:
                        continue
                    if topics - set(LOG_TOPICS):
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
            if resource in L2_SETTINGS:
                raise RequestError('Для параметров интерфейса используйте транзакцию update')
            macs = lab.router_data_macs(args['id'], set(l2_record_ports(resource, values))) if resource in L2_RECORDS else {}
            result = lab.router_rest_operation(args['id'],
                                               lambda router, mac: router.change_record(
                                                   resource, action, router.resolve_l2(resource, values, macs), dry_run, mac),
                                               values.get('port'))
            if result.get('conflict'):
                message = ('Состояние записи или её зависимости не допускают это изменение'
                           if resource in L2_RECORDS else 'Совпадает ключ, но отличаются параметры записи RouterOS')
                raise RequestError(message, 409)
            return result
        if name == 'chr_inspect':
            return lab.router_diagnostics(args['id'], args['view'])
        if name == 'chr_inventory':
            nodes = lab.snapshot()['nodes']
            return {'devices': [
                {'id': node['id'], 'name': node['name'], 'status': node['status'], 'ports': node['ports'],
                 'chr_profile': node.get('chr_profile', 'chr'),
                 'imageVersion': node['routeros_version'], 'installedVersion': node.get('installed_routeros_version'),
                 'sshReady': 'ssh' in node.get('ready', ()),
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
            if 'wave' in args or args['action'] == 'resume-wave':
                config = args.get('wave')
                if not isinstance(config, dict) or set(config) != {'delaySeconds', 'minimumMiB'} or args['action'] == 'stop':
                    raise RequestError('Укажите параметры очереди запуска')
                return lab.start_wave(args['ids'], config['delaySeconds'], config['minimumMiB'], resume=args['action'] == 'resume-wave')
            lab.power_selected(args['ids'], args['action'])
        if name == 'lab_resources':
            return lab.resources()
        if name == 'lab_wave_status':
            return {'wave': lab.wave_status()}
        if name == 'lab_vlan_path':
            return lab.vlan_path(args['source'], args['destination'], args['vlan'])
        if name == 'lab_link_state':
            if not isinstance(args['id'], str):
                raise RequestError('Укажите идентификатор кабеля.')
            lab.set_link_state(args['id'], args['enabled'])
        snapshot = lab.snapshot()
        safe_node_fields = ('id', 'name', 'kind', 'role', 'status', 'ports', 'routeros_version', 'network', 'subnet',
                            'scriptReport', 'chr_profile')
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
            self.sessions[identifier] = {'messages': messages, 'negotiation': None}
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
        supported = MCP_VERSIONS if legacy else MCP_HTTP_VERSIONS
        if version is not None and version not in supported:
            raise McpError('Неподдерживаемая версия протокола MCP.')
        session = None
        if legacy:
            identifier = parse_qs(query).get('sessionId', [''])[0]
            with self.lock:
                session = self.sessions.get(identifier)
            if session is None:
                raise McpError('Сеанс SSE не найден.', 404)
        try:
            limit = 6 * MAX_RSC + 32768 if self.settings['scriptWrite'] and not probe else 32768
            message = handler.read_json(limit)
        except RequestError as exc:
            if exc.status != 400:
                raise
            handler.json_reply(rpc_error(None, -32700, 'Parse error'), 400)
            return
        initializing = message.get('method') == 'initialize'
        if session is not None and not initializing:
            with self.lock:
                negotiation = session['negotiation']
                if negotiation is not None:
                    if version is not None and version != negotiation['protocol']:
                        raise McpError('Заголовок MCP не совпадает с версией сеанса SSE.')
                    negotiation['header'] = version
        response = self.rpc(message, legacy, probe)
        if initializing and response is not None and 'result' in response and not probe:
            requested = message['params'].get('protocolVersion') if 'params' in message else None
            negotiation = {'at': datetime.now(timezone.utc).isoformat(), 'transport': 'sse' if legacy else 'http',
                           'requested': requested if isinstance(requested, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', requested) else None,
                           'protocol': response['result']['protocolVersion']}
            with self.lock:
                if session is not None:
                    session['negotiation'] = negotiation
                self.negotiations.appendleft(negotiation)
        if session is not None and response is not None:
            try:
                session['messages'].put_nowait(event_bytes('message', json.dumps(response, ensure_ascii=False)))
            except Full as exc:
                raise McpError('Клиент SSE не успевает читать ответы.', 429) from exc
        if session is not None or response is None:
            handler.send_headers(0, 'application/json', 202)
        else:
            handler.json_reply(response)


WIFI_REPORTS = ('wifi-remote-caps', 'wifi-registrations')


def wifi_panel_read(lab, slot, resource, offset):
    if resource not in (*WIFI_POLICY_TABLES, *WIFI_REPORTS) or not re.fullmatch(r'[0-9]{1,5}', offset):
        raise RequestError('Выберите раздел Wi-Fi/CAPsMAN и корректную страницу')
    if resource in WIFI_REPORTS:
        return lab.router_rest_operation(slot, lambda router, _: router.view(resource, 25, int(offset)))
    with lab.lock:
        ports = set(lab.lookup(slot)['ports'])
    macs = lab.router_data_macs(slot, ports)

    def read(router, _):
        policy = RouterPolicy(router, macs)
        data = policy.read(resource, 25, int(offset))
        data['choices'] = {key: items for key, items in (WIFI_ENUMS | WIFI_LIST_FIELDS).items()
                           if key in WIFI_POLICY_TABLES[resource].fields.split()}
        data['requiredForAdd'] = WIFI_POLICY_TABLES[resource].required.split()
        if WIFI_POLICY_TABLES[resource].singleton:
            data['ports'] = policy.data_ports()
        data['references'] = {field: [row['name'] for row in router.view_rows(WIFI_POLICY_TABLES[parent].path, 'name')
                                      if row.get('name')]
                              for parent, field in POLICY_PARENTS.get(resource, ())}
        return data

    return lab.router_rest_operation(slot, read)


def wifi_panel_change(lab, slot, data):
    action = data.get('action')
    transactions = lab.mcp.transactions
    if action == 'preview':
        steps = data.get('steps')
        if (not isinstance(steps, list) or not 1 <= len(steps) <= 8 or any(
                not isinstance(step, dict) or not isinstance(step.get('resource'), str)
                or step['resource'] not in WIFI_POLICY_TABLES for step in steps)):
            raise RequestError('Укажите от одного до восьми изменений Wi-Fi/CAPsMAN')
        return transactions.prepare(slot, steps)
    identifier = data.get('transaction')
    if action not in ('apply', 'rollback', 'status') or not isinstance(identifier, str):
        raise RequestError('Выберите операцию и транзакцию Wi-Fi/CAPsMAN')
    plan = transactions.get(identifier)
    if plan['id'] != slot or any(step['resource'] not in WIFI_POLICY_TABLES for step in plan['steps']):
        raise RequestError('Транзакция Wi-Fi/CAPsMAN не найдена', 404)
    if action == 'status':
        return transactions.status(identifier)
    result = transactions.execute(identifier, data.get('confirmed'), rollback=action == 'rollback')
    lab.mcp.audit_change(f'chr_{action}_changes', {}, result)
    return result


def panel_api_access(path, method):
    if path.startswith('/api/system/') or path in ('/api/mcp', '/api/mcp/token') and method != 'GET':
        return 'browser'
    if path in ('/api/auth/start', '/api/auth/login', '/api/auth/logout') and method == 'POST':
        return 'origin'
    sensitive = (path in ('/api/lab/archive', '/api/configurations/save-plan')
                 or path.startswith('/api/configurations/jobs/')
                 or path.startswith('/api/nodes/') and path.endswith('/startup-script'))
    return 'write' if method != 'GET' or sensitive else 'read'


def describe_rest_api():
    string, integer, boolean = ({'type': kind} for kind in ('string', 'integer', 'boolean'))
    binary = {'type': 'string', 'format': 'binary'}
    obj = {'type': 'object'}
    null_string = {'type': ['string', 'null']}
    paths = {}
    scopes = {
        'public': [], 'origin': [],
        'read': [{'RestRead': []}, {'RestWrite': []}, {'BrowserSession': []}],
        'write': [{'RestWrite': []}, {'BrowserSession': []}],
        'browser': [{'BrowserSession': []}], 'alerts': [{'AlertToken': []}],
    }

    def array(items):
        return {'type': 'array', 'items': items}

    def shape(fields, required=()):
        return {**obj, 'properties': fields, **({'required': list(required)} if required else {})}

    def query(name, data=string, required=False):
        return {'in': 'query', 'name': name, 'schema': data, 'required': required}

    def content(schema, media='application/json'):
        return {media: {'schema': schema}}

    def add(path, method, summary, *, body=None, codes=(200,), response=obj, media='application/json',
            upload=(), params=(), description='', access=None):
        scope = access or panel_api_access(path, method)
        path_params = [{'in': 'path', 'name': key, 'required': True,
                        'schema': integer if key in ('node', 'remote') else string}
                       for key in re.findall(r'\{(\w+)\}', path)]
        replies = {str(code): {'description': {200: 'Completed', 201: 'Created', 202: 'Accepted for processing'}[code],
                               'content': content(response, media)} for code in codes}
        if scope != 'public':
            replies['default'] = {'$ref': '#/components/responses/Error'}
            if scope != 'origin':
                replies['401'] = {'$ref': '#/components/responses/Error'}
            replies['403'] = {'$ref': '#/components/responses/Error'}
        operation = {'summary': summary, 'tags': [path.split('/')[2] if path.startswith('/api/') else 'health'],
                     'security': scopes[scope], 'responses': replies, 'x-access': scope}
        if path_params or params:
            operation['parameters'] = [*path_params, *params]
        if description:
            operation['description'] = description
        if body is not None or upload:
            operation['requestBody'] = {'required': True, 'content':
                                        ({kind: {'schema': binary} for kind in upload} if upload else content(body))}
        paths.setdefault(path, {})[method.lower()] = operation

    node_base = '/api/nodes/{node}'
    ids = {'ids': array(integer)}
    xy = {'x': integer, 'y': integer}
    resources = {'memory_mib': {'type': 'integer', 'enum': list(CHR_MEMORY_MIB)},
                 'vcpus': {'type': 'integer', 'enum': list(CHR_VCPUS)}}
    confirm = {'confirmed': boolean}
    folder = query('folder')
    checkpoint = shape({'checkpoint': null_string})
    account = {'username': string, 'password': {'type': 'string', 'writeOnly': True}}
    config = '/api/configurations'
    lab = '/api/lab'
    chr_version = '/api/chr/{version}'

    add('/healthz', 'GET', 'Проверить состояние веб-панели', access='public',
        response=shape({'status': {'const': 'ok'}}, ('status',)))
    for action, summary in (('start', 'Начать сеанс панели'), ('login', 'Войти в панель'), ('logout', 'Завершить сеанс панели')):
        add(f'/api/auth/{action}', 'POST', summary, body=shape(account, account) if action == 'login' else obj,
            description='Одноимённый Origin панели обязателен. Сеанс передаётся в cookie.')
    add('/api/system/readiness', 'GET', 'Проверить компоненты стенда',
        response=response_fields(checkedAt=string, checks=array(response_fields(component=string,
                                                                                status=string, detail=string))))
    add('/api/system/access', 'GET', 'Прочитать настройки доступа панели')
    add('/api/system/access', 'PATCH', 'Настроить вход в панель', body=shape({**account, 'enabled': boolean}, ('enabled',)))
    add('/api/system/rest-key', 'POST', 'Выпустить или отозвать токен REST',
        body=shape({'scope': {'enum': list(PANEL_CREDENTIALS)}, 'action': {'enum': ['issue', 'revoke']}}, ('scope', 'action')))
    add('/api/system/physical-monitor', 'GET', 'Получить ручной список и результаты SNMPv3')
    add('/api/system/physical-monitor', 'POST', 'Добавить, переименовать или опросить физическое устройство и прочитать LLDP или MNDP',
        body=shape({'action': {'enum': ['save', 'poll', 'lldp', 'mndp']}, 'address': string, 'name': string}, ('action', 'address')))
    add('/api/system/physical-monitor', 'DELETE', 'Удалить физическое устройство из списка',
        body=shape({'address': string}, ('address',)))
    add('/api/system/operations', 'GET', 'Показать сводки операций MCP',
        response=response_fields(operations=array(obj)))
    add('/api/mcp', 'GET', 'Прочитать состояние, инструменты и журнал MCP')
    add('/api/mcp', 'PATCH', 'Изменить настройки MCP', body=shape(dict.fromkeys(MCP_FLAGS, boolean)))
    add('/api/mcp/token', 'POST', 'Выпустить токен MCP', body=obj)
    add('/api/mcp/check', 'POST', 'Запустить самопроверку MCP',
        body=shape({'target': {'const': 'builtin'}, 'protocolVersion': {'enum': list(MCP_HTTP_VERSIONS)}}))
    add('/api/ingest/alerts', 'POST', 'Принять внешние события', access='alerts', codes=(202,),
        body={'oneOf': [obj, array(obj)]}, description='Работает при заданном LAB_ALERTS_TOKEN. Принимает до 256 КиБ JSON.')
    add(lab, 'GET', 'Прочитать текущую топологию и состояние узлов',
        response={**TOPOLOGY_RESPONSE, 'properties': {**TOPOLOGY_RESPONSE['properties'],
                                                       'chrProfiles': obj, 'projectInstance': string}})
    add(lab + '/title', 'PATCH', 'Изменить название топологии', body=shape({'title': string}, ('title',)))
    for action, text in (('start', 'Запустить'), ('stop', 'Остановить')):
        add(lab + '/' + action, 'POST', f'{text} все устройства', body=obj)
        add(node_base + '/' + action, 'POST', f'{text} устройство', body=obj,
            description='Панель инициирует операцию. Текущий статус узла доступен через GET /api/lab.')
    add(lab + '/new-project', 'GET', 'Показать состав проекта перед очисткой')
    add(lab + '/new-project', 'POST', 'Очистить проект после подтверждения',
        body=shape({**confirm, 'version': string}, ('confirmed', 'version')))
    add(lab + '/resources', 'GET', 'Показать RAM и CPU сервера и устройств', response=RESOURCE_RESPONSE)
    add(lab + '/wave', 'GET', 'Показать очередь запуска', response=WAVE_RESPONSE)
    add(lab + '/wave', 'POST', 'Запустить или продолжить очередь', codes=(202,),
        body=shape({**ids, 'delaySeconds': integer, 'minimumMiB': integer, 'resume': boolean},
                   ('delaySeconds', 'minimumMiB')))
    add(lab + '/vlan-path', 'POST', 'Проверить путь VLAN',
        body=shape(VLAN_FIELDS, tuple(VLAN_FIELDS)), response=VLAN_RESPONSE)
    add(lab + '/chr-comparison', 'POST', 'Сверить VLAN и IP с CHR', body=shape(ids, ('ids',)))
    add(lab + '/chr-comparison', 'PATCH', 'Импортировать выбранные расхождения в схему',
        body=shape({**ids, 'revision': string, 'changes': array(string)}, ('ids', 'revision', 'changes')))
    roles = shape({'name': string, 'color': string}, ('name', 'color'))
    add(lab + '/roles', 'POST', 'Создать роль топологии', body=roles)
    add(lab + '/roles/{role}', 'PATCH', 'Изменить роль', body=roles)
    add(lab + '/roles/{role}', 'DELETE', 'Удалить роль после сверки назначений',
        body=shape({'expectedRole': obj, 'expectedDevices': array(obj)}, ('expectedRole', 'expectedDevices')))
    site = {'name': string, 'parent': null_string, 'collapsed': boolean, **ids}
    add(lab + '/sites', 'POST', 'Создать площадку', body=shape(site, ('name',)))
    add(lab + '/sites/{site}', 'PATCH', 'Изменить площадку', body=shape(site))
    add(lab + '/sites/{site}', 'DELETE', 'Удалить площадку', body=obj)
    add(lab + '/sites/{site}/position', 'PATCH', 'Сместить площадку', body=shape(xy, xy))
    add(lab + '/sites/{site}/portals/{remote}', 'PATCH', 'Переместить внешний переход', body=shape(xy, xy))
    add(lab + '/topology-import', 'POST', 'Предпросмотр импорта черновой топологии',
        body=shape({'manifest': obj, 'scripts': obj, 'mappings': obj}, ('manifest',)),
        description='Содержимое файлов передаётся текстом по имени файла. Предпросмотр не меняет проект.')
    add(lab + '/topology-import', 'PATCH', 'Добавить выбранные устройства и связи из предпросмотра',
        body=shape({'draft': string, 'devices': array(string), 'links': array(integer)}, ('draft', 'devices', 'links')))
    add('/api/nodes', 'POST', 'Добавить устройство',
        body={**shape(MCP_DEVICE['properties'] | {'site': null_string, 'nat': obj}, ('name', 'x', 'y')),
              'anyOf': [{'required': ['ports']}, {'required': ['chr_profile']}]},
        description='Профиль CHR задаёт параметры по умолчанию. Явно переданные порты, RAM и vCPU имеют приоритет.')
    add('/api/nodes', 'DELETE', 'Удалить группу устройств', body=shape(ids, ('ids',)))
    add('/api/nodes/power', 'POST', 'Запустить или остановить выбранные устройства',
        body=shape({**ids, 'action': {'enum': ['start', 'stop']}}, ('ids', 'action')))
    add('/api/nodes/role', 'PATCH', 'Назначить роль устройствам', body=shape({**ids, 'role': string}, ('ids', 'role')))
    add('/api/nodes/positions', 'PATCH', 'Переместить группу устройств',
        body=shape({'positions': array(shape({'id': integer, **xy, 'from': shape(xy, xy)}, ('id', 'x', 'y')))}, ('positions',)))
    add(node_base, 'PATCH', 'Переместить устройство', body=shape(xy, xy))
    add(node_base, 'DELETE', 'Удалить устройство', body=obj)
    add(node_base + '/settings', 'PATCH', 'Изменить параметры устройства',
        body=shape({**resources, 'name': string, 'comment': string, 'role': string, 'ports': array(integer),
                    'script': {'type': 'string', 'maxLength': MAX_RSC}, 'scriptRevision': string,
                    'scriptMode': {'enum': ['always', 'once']}, 'expectedScriptMode': {'enum': ['always', 'once']},
                    'network': obj, 'nat': obj}), description='Порты, RAM и vCPU меняются на остановленном CHR.')
    add(node_base + '/wifi', 'GET', 'Открыть раздел Wi-Fi/CAPsMAN на CHR',
        params=(query('resource', {'enum': [*WIFI_POLICY_TABLES, *WIFI_REPORTS]}, True), query('offset', integer)))
    add(node_base + '/wifi/changes', 'POST', 'Предпросмотр, применение и откат настроек Wi-Fi/CAPsMAN',
        body=shape({'action': {'enum': ['preview', 'apply', 'rollback', 'status']}, 'steps': array(obj),
                    'transaction': string, **confirm}, ('action',)))
    add(node_base + '/credentials', 'POST', 'Получить реквизиты доступа к CHR', body=obj)
    add(node_base + '/console', 'POST', 'Открыть консоль или обменяться данными',
        body=shape({'token': string, 'input': {'type': 'string', 'contentEncoding': 'base64'}}))
    add(node_base + '/console', 'DELETE', 'Закрыть консоль', body=shape({'token': string}, ('token',)))
    add(node_base + '/terminal', 'POST', 'Выполнить команду тестового ПК', body=shape({'command': string}, ('command',)))
    add(node_base + '/diagnostics', 'POST', 'Выполнить разрешённую SSH-диагностику',
        body=shape({'command': {'enum': list(DIAGNOSTIC_COMMANDS)}}, ('command',)), response=DIAGNOSTIC_RESPONSE)
    add(node_base + '/packages', 'GET', 'Проверить состояние пакетов и установки',
        params=(query('inventory', {'type': 'string', 'enum': ['1']}),))
    add(node_base + '/packages', 'POST', 'Поставить установку пакетов в очередь', codes=(202,),
        body=shape({'packages': array(string), 'reboot': boolean, 'expectedVersion': string}, ('packages', 'reboot')))
    add(node_base + '/image', 'POST', 'Заменить образ остановленного CHR',
        body=shape({'version': string, **confirm}, ('version', 'confirmed')))
    add(node_base + '/startup-script', 'GET', 'Получить текст, ревизию и режим скрипта',
        response=shape({'script': string, 'revision': string, 'mode': {'enum': ['always', 'once']}}, ('script', 'revision', 'mode')))
    add(node_base + '/rsc', 'POST', 'Показать адаптацию экспорта RSC',
        body=shape({'source': string, 'template': string, 'mapping': obj,
                    'excludeHardware': boolean, 'edited': string, 'diff': boolean}, ('source',)))
    add('/api/links', 'POST', 'Соединить два порта',
        body=shape({'a': MCP_LINK_ENDPOINT, 'b': MCP_LINK_ENDPOINT}, ('a', 'b')))
    add('/api/links/{link}', 'PATCH', 'Изменить состояние или профиль кабеля',
        body=shape({'enabled': boolean, 'profile': obj}))
    add('/api/links/{link}', 'DELETE', 'Удалить кабель', body=obj)
    add('/api/links/{link}/capture', 'POST', 'Управлять захватом PCAP',
        body=shape({'action': {'enum': ['start', 'stop', 'clear']}}, ('action',)))
    add('/api/links/{link}/capture', 'GET', 'Скачать PCAP', media='application/vnd.tcpdump.pcap', response=binary)
    add('/api/nat/interfaces', 'GET', 'Перечислить исходящие интерфейсы NAT')
    add('/api/chr', 'GET', 'Прочитать каталог RouterOS и очередь')
    add('/api/chr/refresh', 'POST', 'Обновить список выпусков', body=obj)
    add('/api/chr/downloads', 'POST', 'Поставить образы в очередь', codes=(202,),
        body=shape({'versions': array(string)}, ('versions',)))
    add('/api/chr/default', 'POST', 'Выбрать образ по умолчанию', body=shape({'version': string}, ('version',)))
    add('/api/chr/upload', 'POST', 'Импортировать образ IMG или ZIP', codes=(201,), upload=('application/octet-stream',),
        params=(query('version', required=True), query('format', {'enum': ['img', 'zip']}, True), query('sha256')))
    add(chr_version + '/downloads/pause', 'POST', 'Приостановить загрузку образа', body=obj)
    add(chr_version + '/downloads', 'DELETE', 'Убрать загрузку из очереди', body=obj)
    add(chr_version + '/image', 'GET', 'Получить контрольную сумму образа')
    add(chr_version + '/image', 'DELETE', 'Удалить локальный образ и пакеты', body=obj)
    add(chr_version + '/packages', 'GET', 'Перечислить пакеты выпуска')
    add(chr_version + '/packages', 'POST', 'Поставить загрузку пакетов в очередь', codes=(202,),
        body=shape({'packages': array(string)}, ('packages',)))
    add(chr_version + '/packages/{package}', 'DELETE', 'Удалить локальный пакет', body=obj)
    add(chr_version + '/changelog', 'GET', 'Прочитать changelog выпуска')
    add(chr_version + '/changelog/translation', 'POST', 'Перевести changelog',
        body=shape({'language': string}, ('language',)))
    zip_hint = (f'ZIP содержит manifest.json, topology.json и данные дисков из run/. '
                f'Максимальный размер архива {MAX_ARCHIVE // 1024**3} ГиБ. CHR и ПК должны быть остановлены.')
    add(lab + '/archive', 'GET', 'Скачать ZIP стенда', media='application/zip', response=binary, description=zip_hint)
    add(lab + '/archive', 'POST', 'Восстановить стенд из ZIP', upload=('application/zip', 'application/octet-stream'),
        params=(query('checkpoint'),), description=zip_hint + ' Параметр checkpoint именует копию текущего проекта.')
    add(config, 'GET', 'Перечислить сохранённые конфигурации и папки', response=ARCHIVE_LIST)
    add(config, 'POST', 'Сохранить ZIP в каталог', codes=(200, 201, 202), response=ARCHIVE_SAVE,
        body=shape({'name': string, 'folder': string, 'requestId': {'type': 'string', 'pattern': '^[0-9a-f]{24}$'},
                    'stopPlan': string}, ('name',)),
        description='С requestId опрашивайте /api/configurations/jobs/{job}. Для работающих устройств передайте stopPlan '
                    'только после подтверждения списка с /api/configurations/save-plan. Без requestId запись синхронная.')
    add(config + '/estimate', 'GET', 'Оценить размер перед ZIP-сжатием',
        response=shape({'estimatedBytes': {'type': ['integer', 'null']}}, ('estimatedBytes',)))
    add(config + '/save-plan', 'GET', 'Получить список устройств и план остановки',
        response=shape({'nodes': array(obj), 'plan': string}, ('nodes', 'plan')))
    add(config + '/jobs/{job}', 'GET', 'Получить прогресс сохранения и итоги запуска',
        response=shape({'id': string, 'status': {'enum': ['saving', 'saved', 'failed']},
                        'phase': {'enum': ['stopping', 'archiving', 'restarting', 'done']},
                        'nodes': array(obj), 'entry': obj, 'error': string}, ('id', 'status')))
    add(config + '/folders', 'POST', 'Создать папку', codes=(201,),
        body=shape({'parent': string, 'name': string}, ('name',)))
    add(config + '/folders', 'PATCH', 'Переименовать папку', body=shape({'folder': string, 'name': string}, ('folder', 'name')))
    add(config + '/folders', 'DELETE', 'Удалить пустую папку', body=shape({'folder': string}, ('folder',)))
    add(config + '/{archive}', 'GET', 'Показать состав сохранённой конфигурации', params=(folder,), response=ARCHIVE_PREVIEW)
    add(config + '/{archive}', 'PATCH', 'Переименовать или переместить ZIP', params=(folder,),
        body=shape({'name': string, 'folder': string}))
    add(config + '/{archive}', 'DELETE', 'Удалить сохранённый ZIP', params=(folder,))
    add(config + '/{archive}/load', 'POST', 'Восстановить ZIP из каталога', params=(folder,),
        body=checkpoint, description=zip_hint)

    return {'openapi': '3.1.1', 'info': {'title': 'MikroTik Lab REST API', 'version': '3',
             'description': 'REST API панели. Ошибки возвращают JSON с полем error. '
                            '400 — неверные параметры, 401 — требуется вход или токен, 403 — нет права или неверный Origin, '
                            '404 — ресурс не найден, 409 — конфликт состояния, 413 — превышен размер, '
                            '415 — неверный формат тела, 429 — превышен лимит запросов, 502/504 — ошибка или тайм-аут устройства. '
                            'Для изменений из браузера передавайте Origin панели. Доступ через HTTPS или loopback.'},
            'paths': paths, 'components': {
                'securitySchemes': {
                    'RestRead': {'type': 'http', 'scheme': 'bearer', 'description': 'Токен чтения REST'},
                    'RestWrite': {'type': 'http', 'scheme': 'bearer', 'description': 'Токен чтения и записи REST'},
                    'BrowserSession': {'type': 'apiKey', 'in': 'cookie', 'name': PANEL_COOKIE},
                    'AlertToken': {'type': 'http', 'scheme': 'bearer', 'description': 'Отдельный токен приёма событий'}},
                'responses': {'Error': {'description': 'Ошибка доступа, параметров, состояния или операции',
                                        'content': content(shape({'error': string}, ('error',)))}}}}


def rest_docs_page(schema):
    from html import escape

    names = {'read': 'Чтение REST, запись REST или сеанс панели', 'write': 'Запись REST или сеанс панели',
             'public': 'Публичный маршрут', 'origin': 'Origin панели', 'browser': 'Сеанс панели', 'alerts': 'Токен приёма событий'}
    sections = []
    for path, methods in schema['paths'].items():
        for method, operation in methods.items():
            description = operation.get('description', '')
            example = {key: value for key, value in operation.items() if key in ('parameters', 'requestBody', 'responses')}
            sections.append(f'<details><summary><code>{method.upper()} {escape(path)}</code> '
                            f'{escape(operation["summary"])}</summary><p>{names[operation["x-access"]]}</p>'
                            f'<p>{escape(description)}</p><pre>{escape(json.dumps(example, ensure_ascii=False, indent=2))}</pre></details>')
    return ('<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>MikroTik Lab REST API</title><style>body{margin:2rem auto;max-width:70rem;padding:0 1rem;'
            'font:16px/1.5 system-ui;color:#172a3c;background:#f3f6f7}h1{line-height:1.15}a{color:#075d56}'
            'details{margin:.5rem 0;padding:.6rem 1rem;background:#fff;border:1px solid #dce5e9;border-radius:.5rem}'
            'summary{cursor:pointer;overflow-wrap:anywhere}code{color:#075d56}pre{overflow:auto;background:#edf3f5;padding:1rem}'
            '</style></head><body><main><h1>MikroTik Lab REST API</h1>'
            '<p><a href="/">Панель</a> · <a href="/openapi.json">Схема OpenAPI 3.1</a></p>'
            f'<p>{escape(schema["info"]["description"])}</p>{"".join(sections)}</main></body></html>').encode()


class Handler(BaseHTTPRequestHandler):
    def send_headers(self, size, content_type, status=200, attachment=None, extra=()):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(size))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        path = urlsplit(self.path).path
        if status == 401 and (path in MCP_PATHS or MCP_CAPTURE_DOWNLOAD.fullmatch(path)):
            self.send_header('WWW-Authenticate', 'Bearer realm="MikroTik Lab MCP"')
        elif status == 401 and path.startswith('/api/') and not path.startswith('/api/auth/'):
            self.send_header('WWW-Authenticate', 'Bearer realm="MikroTik Lab REST"')
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        for key, value in extra:
            self.send_header(key, value)
        self.end_headers()

    def reply(self, body, content_type, status=200, extra=()):
        self.send_headers(len(body), content_type, status, extra=extra)
        self.wfile.write(body)

    def json_reply(self, data, status=200, extra=()):
        self.reply(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status, extra)

    def is_panel_tls(self):
        return isinstance(self.connection, ssl.SSLSocket)

    def browser_session(self):
        try:
            cookies = SimpleCookie(self.headers.get('Cookie', ''))
            return cookies[PANEL_COOKIE].value if PANEL_COOKIE in cookies else None
        except CookieError:
            return None

    def protect_panel(self, path, method):
        if not same_origin(self):
            raise RequestError('Запрос с другого сайта отклонён', 403)
        if not self.is_panel_tls():
            try:
                host = urlsplit('//' + self.headers.get('Host', '')).hostname
            except ValueError:
                host = None
            if host not in ('127.0.0.1', 'localhost', '::1') or not ipaddress.ip_address(self.client_address[0]).is_loopback:
                raise RequestError('Для доступа к панели используйте HTTPS или локальный SSH-туннель.', 403)
        required = panel_api_access(path, method)
        if required == 'origin':
            self.require_panel_origin()
            return
        scope = self.server.access.scope(self.headers.get('Authorization'), self.browser_session())
        if not scope:
            raise RequestError('Требуется вход в панель', 401)
        if path.startswith('/api/system/') and scope != 'browser':
            raise RequestError('Системные настройки доступны только из панели', 403)
        if scope == 'read' and required in ('write', 'browser'):
            raise RequestError('Для операции требуется право записи', 403)
        if required == 'browser' and scope != 'browser':
            raise RequestError('Настройки доступа MCP доступны только из панели', 403)
        if scope == 'browser' and method != 'GET':
            self.require_panel_origin()

    def require_panel_origin(self):
        scheme = 'https' if self.is_panel_tls() else 'http'
        if not self.headers.get('Origin', '').startswith(scheme + '://'):
            raise RequestError('Запрос с другого сайта отклонён', 403)

    def discard_panel_body(self):
        # A small request body already in flight must not reset the TLS connection before a denial is read.
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if 0 < length <= 32768:
                timeout = self.connection.gettimeout()
                try:
                    self.connection.settimeout(1)
                    self.rfile.read(length)
                finally:
                    self.connection.settimeout(timeout)
        except (OSError, ValueError):
            pass

    def panel_session_reply(self, value, max_age, data=None):
        secure = '; Secure' if self.is_panel_tls() else ''
        cookie = f'{PANEL_COOKIE}={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}{secure}'
        self.json_reply(data if data is not None else {'ok': True}, extra=(('Set-Cookie', cookie),))

    def read_json(self, limit=32768, types=(dict,)):
        if self.headers.get_content_type() != 'application/json':
            raise RequestError('Ожидается application/json', 415)
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise RequestError('Запрос с другого сайта отклонён', 403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= limit:
                raise ValueError()
            payload = self.rfile.read(size)
            if len(payload) != size:
                raise RequestError('Передача запроса прервана')
            data = json.loads(payload)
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
                    checkpoint = parse_qs(urlsplit(self.path).query, keep_blank_values=True).get('checkpoint', [None])[0]
                    saved = lab.restore(file, checkpoint=checkpoint)
                self.json_reply({**lab.snapshot(), **({'checkpoint': saved} if saved else {})})
                return
        if path == '/api/configurations':
            if method == 'GET':
                self.json_reply(lab.list_configurations())
                return
            if method == 'POST':
                data = self.read_json()
                if 'requestId' in data:
                    job, _ = lab.queue_configuration_save(data.get('name'), data.get('folder', ''), data['requestId'],
                                                          stop_plan=data.get('stopPlan'))
                    self.json_reply(job, 202 if job['status'] == 'saving' else 200)
                    return
                self.json_reply(lab.save_configuration(data.get('name'), data.get('folder', '')), 201)
                return
        if method == 'GET' and path == '/api/configurations/estimate':
            self.json_reply(lab.configuration_estimate())
            return
        if method == 'GET' and path == '/api/configurations/save-plan':
            self.json_reply(lab.configuration_save_plan())
            return
        job = re.fullmatch(r'/api/configurations/jobs/([0-9a-f]{24})', path)
        if method == 'GET' and job:
            self.json_reply(lab.configuration_save_status(job[1]))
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
                data = self.read_json()
                saved = lab.load_configuration(identifier, folder, data.get('checkpoint'))
                self.json_reply({**lab.snapshot(), **({'checkpoint': saved} if saved else {})})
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
            if path in ('/openapi.json', '/docs') and method == 'GET':
                schema = describe_rest_api()
                if path == '/openapi.json':
                    self.json_reply(schema)
                else:
                    self.reply(rest_docs_page(schema), 'text/html; charset=utf-8')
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
            capture_export = MCP_CAPTURE_DOWNLOAD.fullmatch(path)
            if method == 'GET' and capture_export:
                lab.mcp.download_capture_export(self, capture_export[1])
                return
            if path.startswith('/api/'):
                try:
                    self.protect_panel(path, method)
                except RequestError:
                    if method != 'GET':
                        self.discard_panel_body()
                    raise
            if method == 'POST' and path == '/api/auth/login':
                data = self.read_json(4096)
                session = self.server.access.login(data.get('username'), data.get('password'), self.client_address[0])
                self.panel_session_reply(session, PANEL_SESSION_SECONDS)
                return
            if method == 'POST' and path == '/api/auth/start':
                self.read_json(2048)
                enabled, session = self.server.access.start_browser(self.browser_session())
                data = {'enabled': enabled}
                if session:
                    self.panel_session_reply(session, PANEL_SESSION_SECONDS, data)
                else:
                    self.json_reply(data)
                return
            if method == 'POST' and path == '/api/auth/logout':
                self.read_json(2048)
                self.server.access.logout(self.browser_session())
                self.panel_session_reply('', 0)
                return
            if method == 'GET' and path == '/api/system/operations':
                self.json_reply({'operations': lab.mcp.operation_summaries()})
                return
            if method == 'GET' and path == '/api/system/readiness':
                self.json_reply(lab.readiness())
                return
            if method == 'GET' and path == '/api/system/access':
                self.json_reply(self.server.access.settings())
                return
            if path == '/api/system/physical-monitor' and method in ('GET', 'POST', 'DELETE'):
                self.json_reply(lab.physical_inventory(method, self.read_json(2048) if method != 'GET' else None))
                return
            external = re.fullmatch(r'/api/nodes/(\d+)/external', path)
            if external and method in ('GET', 'PATCH', 'POST'):
                self.json_reply(lab.external_settings(int(external[1]), method,
                                                      self.read_json(8192) if method != 'GET' else None))
                return
            if method == 'PATCH' and path == '/api/system/access':
                data = self.read_json(4096)
                access = self.server.access
                session = access.save_account(data.get('enabled'), data.get('username'), data.get('password'))
                self.panel_session_reply(session, PANEL_SESSION_SECONDS, access.settings())
                return
            if method == 'POST' and path == '/api/system/rest-key':
                data = self.read_json(2048)
                scope, action = data.get('scope'), data.get('action')
                if scope not in PANEL_CREDENTIALS or action not in ('issue', 'revoke'):
                    raise RequestError('Некорректная операция с токеном REST API')
                access = self.server.access
                token = access.rotate(scope, revoke=action == 'revoke')
                self.json_reply({'token': token, 'keys': access.settings()['keys']})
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
                    requested = data.get('protocolVersion', MCP_HTTP_VERSIONS[0])
                    if requested not in MCP_HTTP_VERSIONS:
                        raise McpError('Неподдерживаемая версия протокола MCP.')
                    self.json_reply(lab.mcp.check(self.server.server_address, self.server.tls_pin, requested))
                    return
                if method == 'POST' and path == '/api/mcp/token':
                    self.read_json()
                    self.json_reply(lab.mcp.rotate_token())
                    return
                raise RequestError('Операция не найдена', 404)
            wifi = re.fullmatch(r'/api/nodes/(\d+)/wifi(/changes)?', path)
            if wifi and method == 'GET' and not wifi[2]:
                query = parse_qs(url.query)
                self.json_reply(wifi_panel_read(lab, int(wifi[1]), query.get('resource', [''])[0],
                                                query.get('offset', ['0'])[0]))
                return
            if wifi and method == 'POST' and wifi[2]:
                self.json_reply(wifi_panel_change(lab, int(wifi[1]), self.read_json()))
                return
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
            if path == '/api/lab/resources' and method == 'GET':
                self.json_reply(lab.resources())
                return
            if path == '/api/lab/wave':
                if method == 'GET':
                    self.json_reply({'wave': lab.wave_status()})
                    return
                if method == 'POST':
                    data = self.read_json()
                    self.json_reply({'wave': lab.start_wave(data.get('ids'), data.get('delaySeconds'), data.get('minimumMiB'),
                                                          resume=data.get('resume') is True)}, 202)
                    return
            if path == '/api/lab/vlan-path' and method == 'POST':
                data = self.read_json()
                self.json_reply(lab.vlan_path(data.get('source'), data.get('destination'), data.get('vlan')))
                return
            if path == '/api/lab/chr-comparison' and method in ('POST', 'PATCH'):
                self.json_reply(lab.compare_chr_network(self.read_json(), importing=method == 'PATCH'))
                return
            if path == '/api/lab/topology-import' and method in ('POST', 'PATCH'):
                data = self.read_json(DRAFT_IMPORT_LIMIT if method == 'POST' else 32768)
                self.json_reply(lab.preview_topology_import(data) if method == 'POST' else lab.apply_topology_import(data))
                return
            if path == '/api/lab/new-project':
                if not same_origin(self):
                    raise RequestError('Запрос с другого сайта отклонён', 403)
                if method == 'GET':
                    self.json_reply(lab.project_reset_preview())
                    return
                if method == 'POST':
                    self.json_reply(lab.reset_project(self.read_json()))
                    return
                raise RequestError('Операция не найдена', 404)
            if method == 'GET' and path == '/api/chr':
                self.json_reply(lab.chr.snapshot())
                return
            if method == 'GET' and path == '/api/nat/interfaces':
                try:
                    interfaces = nat_interfaces()
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    raise RequestError('Не удалось получить список интерфейсов NAT', 503) from exc
                self.json_reply({'interfaces': interfaces})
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
                startup = re.fullmatch(r'/api/nodes/(\d+)/startup-script', path)
                if startup:
                    with lab.lock:
                        node = lab.lookup(int(startup[1]))
                        if node.get('kind', 'router') != 'router':
                            raise RequestError('Скрипт запуска доступен только для CHR', 404)
                        script = node.get('script', '')
                        mode = node.get('script_mode', 'always')
                    self.json_reply({'script': script, 'revision': script_revision(script), 'mode': mode})
                    return
                files = {'/': 'index.html', '/services': 'index.html', '/style.css': 'style.css', '/app.js': 'app.js', '/favicon.svg': 'favicon.svg', '/vendor/xterm.js': 'vendor/xterm.js',
                         '/vendor/xterm.css': 'vendor/xterm.css'}
                if path not in files:
                    raise RequestError('Страница не найдена', 404)
                file = ASSET / 'ui' / files[path]
                content = file.read_bytes()
                if file.name == 'index.html' and DEVELOPMENT_SOURCE.is_mount():
                    content = re.sub(rb'(<span id="lab-version"[^>]*>)[^<]+(</span>)',
                                     rb'\g<1>' + DEVELOPMENT_VERSION + rb'\2', content, count=1)
                self.reply(content, mimetypes.guess_type(file)[0])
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
            site = re.fullmatch(r'/api/lab/sites/([0-9a-f]{12})', path)
            site_position = re.fullmatch(r'/api/lab/sites/([0-9a-f]{12})/position', path)
            site_portal = re.fullmatch(r'/api/lab/sites/([0-9a-f]{12})/portals/([0-9]{1,3})', path)
            action = re.fullmatch(r'/api/lab/(start|stop)', path)
            if method == 'POST' and path == '/api/nodes':
                lab.add_node(data)
            elif method == 'PATCH' and path == '/api/lab/title':
                lab.rename_topology(data.get('title'))
            elif method == 'POST' and path == '/api/lab/roles':
                lab.save_role(None, data)
            elif method == 'PATCH' and role:
                lab.save_role(role[1], data)
            elif method == 'DELETE' and role:
                lab.delete_role(role[1], data)
            elif method == 'POST' and path == '/api/lab/sites':
                lab.save_site(None, data)
            elif site and method in ('PATCH', 'DELETE'):
                lab.save_site(site[1], data, delete=method == 'DELETE')
            elif method == 'PATCH' and site_position:
                lab.move_site(site_position[1], data)
            elif method == 'PATCH' and site_portal:
                lab.move_site_portal(site_portal[1], int(site_portal[2]), data)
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
                if 'profile' in data:
                    lab.set_link_profile(link[1], data['profile'])
                else:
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
                    self.json_reply(lab.install_packages(slot, data.get('packages'), data.get('reboot'),
                                                         expected_version=data.get('expectedVersion')), 202)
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


class PanelServer(ThreadingHTTPServer):
    def finish_request(self, request, address):
        if self.tls_context is None:
            super().finish_request(request, address)
            return
        request.settimeout(10)
        try:
            connection = self.tls_context.wrap_socket(request, server_side=True)
        except OSError:
            return
        with connection:
            connection.settimeout(None)
            super().finish_request(connection, address)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind', default='127.0.0.1', help='IPv4 address for the UI and WebFig forwarding')
    parser.add_argument('--port', type=int, default=8088)
    parser.add_argument('--state', type=Path, default=Path.home() / '.local/share/mikrotik-lab-web')
    parser.add_argument('--image', type=Path, help='Official CHR 7.25.2 raw disk or ZIP')
    parser.add_argument('--tls-cert', type=Path, default=os.environ.get('LAB_WEB_TLS_CERT'),
                        help='PEM server certificate or certificate chain')
    parser.add_argument('--tls-key', type=Path, default=os.environ.get('LAB_WEB_TLS_KEY'),
                        help='PEM server private key')
    credentials = parser.add_mutually_exclusive_group()
    credentials.add_argument('--issue-panel-key', choices=PANEL_CREDENTIALS, help='Rotate a credential in --state')
    credentials.add_argument('--revoke-panel-key', choices=PANEL_CREDENTIALS, help='Disable a credential in --state')
    credentials.add_argument('--reset-panel-login', action='store_true', help='Turn off password sign-in in --state')
    args = parser.parse_args()
    os.umask(0o077)
    access = PanelAccess(args.state.resolve())
    if args.reset_panel_login:
        access.save_account(False)
        return
    if scope := args.issue_panel_key or args.revoke_panel_key:
        token = access.rotate(scope, revoke=bool(args.revoke_panel_key))
        if token:
            print(token)
        return
    if bool(args.tls_cert) != bool(args.tls_key):
        parser.error('--tls-cert and --tls-key must be supplied together')
    tls_context = tls_pin = None
    if args.tls_cert:
        tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls_context.load_cert_chain(args.tls_cert, args.tls_key)
        certificate = args.tls_cert.read_text(encoding='ascii').split('-----END CERTIFICATE-----', 1)[0].strip()
        tls_pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(certificate + '\n-----END CERTIFICATE-----')).digest()
    server = PanelServer((args.bind, args.port), Handler)
    server.access, server.tls_context, server.tls_pin = access, tls_context, tls_pin
    try:
        server.lab = Lab(args.state.resolve(), args.bind, args.image.resolve() if args.image else None)
    except RUNTIME_ERRORS as exc:
        parser.exit(1, f'{exc}\n')

    def terminate(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, terminate)
    scheme = 'https' if tls_context else 'http'
    print(f'MikroTik Lab Web: {scheme}://{args.bind}:{server.server_port}/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        server.lab.close()


if __name__ == '__main__':
    main()
