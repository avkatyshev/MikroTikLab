from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
import hashlib
import io
from ipaddress import ip_address
from html.parser import HTMLParser
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import selectors
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile


DEFAULT_VERSION = '7.25.2'
IMAGE_FILE = f'chr-{DEFAULT_VERSION}.img'
RELEASE_PAGE = 'https://mikrotik.com/download/chr'
DOWNLOAD_ROOT = 'https://download.mikrotik.com/routeros'
GOOGLE_TRANSLATE_URL = 'https://translate.googleapis.com/translate_a/single'
IMAGE_URL = f'{DOWNLOAD_ROOT}/{DEFAULT_VERSION}/{IMAGE_FILE}.zip'
IMAGE_ZIP_HASH = 'b0df0acb3f2070fb94d9e30bd8a8566bb622034786bb4f759f837cf2aa05bacb'
IMAGE_RAW_HASH = '18ccb9a61c92a220a1f55f6077f7da3601f02b45eadf9c255b6038ac0e6b322b'
ANSI = re.compile(rb'\x1b\[[0-?]*[ -/]*[@-~]|\x1b[()][A-Z0-9]|\x1bc')
PROMPT = re.compile(rb'\[[^@\r\n\]]+@[^\r\n\]]+\] [^\r\n]*> *$')
VERSION = re.compile(r'[67]\.\d{1,3}(?:\.\d{1,3})?(?:(?:beta|rc)\d{1,3})?', re.ASCII)
CHANNELS = {'longTerm': 'Long-term', 'stable': 'Stable', 'testing': 'Testing', 'development': 'Development'}
V6_LONG_TERM = {'version': '6.49.19', 'published': '2026-01-13T12:15:00+00:00', 'channels': ['Long-term']}
DIAGNOSTIC_USER = 'lab-diagnostics'
DIAGNOSTIC_COMMANDS = {
    'system': '/system/resource/print',
    'interfaces': '/interface/print without-paging',
    'addresses': '/ip/address/print without-paging',
    'routes': '/ip/route/print without-paging',
    'ospf': '/routing/ospf/neighbor/print without-paging',
    'bgp': '/routing/bgp/session/print without-paging',
    'ldp': '/mpls/ldp/neighbor/print without-paging',
    'packages': '/system/package/print terse without-paging',
}
DIAGNOSTIC_OUTPUT_LIMIT = 64 * 1024
CHUNK_SIZE = 256 * 1024
MAX_IMAGE = 256 * 1024**2
MAX_ZIP = 160 * 1024**2
MAX_NPK = 64 * 1024**2
PACKAGE_DIRECTORY_BYTES = 128 * 1024
PACKAGE_NAME = re.compile(r'[a-z][a-z0-9-]{0,39}', re.ASCII)
CHECKSUM = re.compile(r'[0-9a-f]{64}', re.ASCII)
FETCH_ERRORS = (OSError, HTTPException, ValueError, RuntimeError, zipfile.BadZipFile)


MAX_RSC = 128 * 1024
MAX_CHR_PORTS = 54
IMPORT_PART_SIZE = 4096
TEMPLATES = {
    'empty': '',
    'l3': '/ip settings\nset ip-forward=yes\n',
    'bridge': '/interface bridge\nadd name=bridge-lan protocol-mode=rstp\n',
}
HARDWARE_MENUS = (
    '/system routerboard', '/system leds', '/system health', '/system fan',
    '/interface ethernet switch', '/interface wifi radio', '/interface wireless',
    '/interface lte', '/interface wifiwave2 radio', '/port', '/ip neighbor discovery-settings switch',
)
VERBS = frozenset('add set remove enable disable reset reset-configuration print find edit get move '
                  'comment import export monitor run scan connect disconnect make-static'.split())
INTERFACE_KEYS = frozenset(('interface', 'interfaces', 'in-interface', 'out-interface', 'master-interface',
                           'tagged', 'untagged', 'parent', 'gateway'))
RESERVED = frozenset(('all', 'none', 'dynamic', 'static', 'global', 'total', 'unknown', 'lo'))
NAME = re.compile(r'[\w. -]{1,63}')
ATTRIBUTE = re.compile(r'''
    "(?:\\.|[^"\\])*" | \#[^\n]* |
    (?<![\w-])(?P<key>[\w-]+)=(?P<value>"(?:\\.|[^"\\])*"|[^\s;\[\]{}()]+)
''', re.VERBOSE | re.ASCII)


class RscError(ValueError):
    pass


def normalize_rsc(source, limit=MAX_RSC):
    if not isinstance(source, str):
        raise RscError('Выберите текстовый файл RouterOS .rsc')
    source = source.removeprefix('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    try:
        sized = len(source.encode('utf-8')) <= limit
    except UnicodeError:
        sized = False
    if not sized or any(ord(char) < 32 and char not in '\n\t' for char in source):
        raise RscError('Файл RouterOS должен содержать не более 128 КиБ текста UTF-8')
    return source


@dataclass(frozen=True)
class Statement:
    line: int
    text: str
    menu: str
    context: str
    verb: str


def command_path(text, context):
    if text == '/':
        return '/', '', '/'
    words = re.findall(r'[A-Za-z][A-Za-z0-9_-]*', re.match(r'[A-Za-z0-9_ /-]*', text).group())
    if not words:
        return context, '', context
    if not text.startswith('/'):
        return context, words[0].lower(), context
    offset = next((index for index, word in enumerate(words) if word in VERBS), len(words))
    menu = '/' + ' '.join(words[:offset])
    return menu, words[offset] if offset < len(words) else '', menu if offset == len(words) else context


def statements(source):
    """Split only at separators outside quotes, comments, and compound commands."""
    start = 0
    line = first_line = 1
    context = '/'
    quoted = escaped = comment = False
    stack = []
    pairs = {')': '(', ']': '[', '}': '{'}
    for index, char in enumerate(source):
        boundary = False
        if comment:
            if char == '\n':
                comment = False
                boundary = not stack
        elif escaped:
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted:
            if char == '#' and (index == start or source[index - 1].isspace()):
                comment = True
            elif char in '([{':
                stack.append(char)
            elif char in ')]}':
                if not stack or stack.pop() != pairs[char]:
                    raise RscError(f'Несогласованные скобки в строке {line}')
            elif char in '\n;' and not stack:
                boundary = True
        if boundary:
            text = source[start:index + 1]
            menu, verb, following = command_path(text.lstrip().removesuffix(';').strip(), context)
            yield Statement(first_line, text, menu, context, verb)
            start = index + 1
            first_line = line + (char == '\n')
            context = following
        if char == '\n':
            line += 1
    if stack or quoted or escaped:
        raise RscError(f'Незавершённая команда в строке {first_line}')
    if start < len(source):
        text = source[start:]
        menu, verb, _ = command_path(text.lstrip(), context)
        yield Statement(first_line, text, menu, context, verb)


def script_parts(source):
    source = normalize_rsc(source).rstrip()
    if len(source.encode('utf-8')) <= IMPORT_PART_SIZE:
        return [(1, source + '\n')]
    source += '\n'
    parts = []
    buffer = ''
    length = 0
    first_line = 1
    for item in statements(source):
        command = item.text.lstrip()
        if re.match(r'(?:\.\.(?:\s|$)|:(?:local|global)\b)', command):
            raise RscError(f'Строка {item.line} требует общего контекста. Скачайте экспорт целиком')
        size = len(item.text.encode('utf-8'))
        if length + size >= IMPORT_PART_SIZE:
            if buffer.strip():
                parts.append((first_line, buffer.rstrip() + '\n'))
            prefix = item.context + '\n' if item.context != '/' else ''
            buffer, length, first_line = prefix, len(prefix.encode('utf-8')), item.line
        if length + size >= IMPORT_PART_SIZE:
            raise RscError(f'Команда в строке {item.line} слишком велика для импорта по частям')
        buffer += item.text
        length += size
    if buffer.strip():
        parts.append((first_line, buffer.rstrip() + '\n'))
    return parts


def attributes(text):
    return [match for match in ATTRIBUTE.finditer(text) if match['key'] is not None]


def value_of(match):
    return match['value'].strip('"')


def item_reference(value, key):
    if value.startswith('!'):
        return value[1:], '!', ''
    if '%' in value:
        address, device = value.rsplit('%', 1)
        return device, address + '%', ''
    if '@' in value:
        device, table = value.split('@', 1)
        suffix = '@' + table
    else:
        device, suffix = value, ''
    if key == 'gateway':
        try:
            ip_address(device)
        except ValueError:
            pass
        else:
            return '', '', ''
    return device, '', suffix


def belongs(menu, paths):
    return any(menu == path or menu.startswith(path + ' ') for path in paths)


def adapt_rsc(source, ports, mapping, template, exclude, *, edited=None, diff=False):
    source = normalize_rsc(source)
    if not isinstance(template, str) or template not in TEMPLATES or type(exclude) is not bool or not isinstance(mapping, dict):
        raise RscError('Выберите параметры адаптации')
    available = {f'ether{port}' for port in ports}
    if any(not NAME.fullmatch(name) or not isinstance(port, str) or port not in available | {'', 'keep'}
           for name, port in mapping.items()):
        raise RscError('Сопоставьте интерфейсы с портами выбранного CHR')
    entries = [(item, attributes(item.text)) for item in statements(source)]
    aliases = {}
    virtual = set()
    for item, attrs in entries:
        if not item.menu.startswith('/interface ') or belongs(item.menu, HARDWARE_MENUS):
            continue
        labels = {attr['key']: value_of(attr) for attr in attrs}
        if item.verb == 'add' and 'name' in labels and item.menu != '/interface list':
            virtual.add(labels['name'])
        if item.menu == '/interface ethernet' and item.verb == 'set' and 'default-name' in labels:
            original = labels['default-name']
            aliases[original] = labels.get('name', original)
    if template == 'bridge':
        virtual.add('bridge-lan')

    interfaces = {}
    issues = []
    output = [TEMPLATES[template]] if TEMPLATES[template] else []

    def reference(name, line, *, physical=False):
        canonical = aliases.get(name, name)
        if not NAME.fullmatch(canonical) or not physical and (canonical in virtual or canonical in RESERVED):
            return None
        if canonical == 'lab-mgmt':
            issues.append({'line': line, 'kind': 'management', 'name': canonical})
            return None
        suggested = name if name in available else canonical if canonical in available else ''
        interface = interfaces.setdefault(canonical, {'name': canonical, 'line': line, 'suggested': suggested})
        choice = mapping.get(canonical, interface['suggested'])
        return '' if choice == 'keep' else choice

    for item, attrs in entries:
        command = item.text.lstrip()
        if belongs(item.menu, HARDWARE_MENUS) and (command.startswith('/') or item.verb):
            issues.append({'line': item.line, 'kind': 'hardware', 'name': item.menu, 'excluded': exclude})
            if exclude:
                continue
        if command.startswith((':', '{', '[')):
            issues.append({'line': item.line, 'kind': 'script'})
            output.append(item.text)
            continue
        if any(attr['key'] in ('source', 'on-event', 'on-up', 'on-down', 'lease-script') for attr in attrs):
            issues.append({'line': item.line, 'kind': 'script'})
        edits = []
        ethernet = item.menu == '/interface ethernet' and item.verb == 'set'
        selectors = [attr for attr in attrs if attr['key'] == 'default-name']
        mapped = None
        if ethernet and selectors:
            selector = selectors[0]
            mapped = reference(value_of(selector), item.line, physical=True)
            if mapped:
                edits.append((selector.start(), selector.end(), f'name={mapped}'))
                rename = next((attr for attr in attrs if attr['key'] == 'name' and attr.start() > selector.end()), None)
                if rename:
                    edits.append((rename.start(), rename.end(), ''))
                    issues.append({'line': item.line, 'kind': 'rename', 'name': value_of(rename)})
                    if len(attrs) == 2:
                        continue
        for attr in attrs:
            if attr['key'] not in INTERFACE_KEYS:
                continue
            raw = value_of(attr)
            if any(char in raw for char in '\\$'):
                continue
            values = []
            for value in raw.split(','):
                name, prefix, suffix = item_reference(value, attr['key'])
                mapped_value = reference(name, item.line)
                values.append(prefix + mapped_value + suffix if mapped_value else value)
            converted = ','.join(values)
            if converted != raw:
                encoded = f'"{converted}"' if attr['value'].startswith('"') else converted
                edits.append((attr.start('value'), attr.end('value'), encoded))
        converted = item.text
        for start, end, value in sorted(edits, reverse=True):
            converted = converted[:start] + value + converted[end:]
        if not converted.endswith(('\n', ';')):
            converted += '\n'
        output.append(converted)
    script = normalize_rsc(edited) if edited is not None else ''.join(output)
    missing = [item['name'] for item in interfaces.values() if not mapping.get(item['name'], item['suggested'])]
    import_error = ''
    parts = []
    try:
        if script.strip():
            if edited is not None:
                list(statements(script))
            parts = [{'line': line, 'bytes': len(part.encode('utf-8'))} for line, part in script_parts(script)]
    except RscError as exc:
        import_error = str(exc)
    result = {'script': script, 'interfaces': list(interfaces.values()), 'issues': issues,
              'missing': missing, 'parts': parts, 'importError': import_error}
    if diff:
        matcher = SequenceMatcher(None, source.split('\n'), script.split('\n'))
        result['diff'] = matcher.get_opcodes()
    return result


def valid_version(value):
    return isinstance(value, str) and VERSION.fullmatch(value) is not None


def sha256(path):
    checksum = hashlib.sha256()
    with path.open('rb') as current:
        for chunk in iter(lambda: current.read(CHUNK_SIZE), b''):
            checksum.update(chunk)
    return checksum.hexdigest()


class CatalogError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


class ReleasePage(HTMLParser):
    """Read the release metadata rendered by the vendor's CHR download page."""

    def __init__(self):
        super().__init__()
        self.releases = {}

    def handle_starttag(self, tag, attrs):
        snapshot = dict(attrs).get('wire:snapshot')
        if tag != 'div' or not snapshot or 'components.software.cloud-hosted-router' not in snapshot:
            return
        data = json.loads(snapshot)
        if data['memo']['name'] != 'components.software.cloud-hosted-router':
            return
        for release, _ in data['data']['releases'][0]:
            version = release.get('version')
            if not valid_version(version) or release.get('archived'):
                continue
            published = datetime.fromisoformat(release['publishedAt'].replace('Z', '+00:00'))
            channels = [label for key, label in CHANNELS.items() if release['channels'][0].get(key) is True]
            if channels:
                self.releases[version] = {'version': version, 'published': published.isoformat(), 'channels': channels}


def read_vendor(url, limit):
    with urlopen(url, timeout=12) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Ответ MikroTik превышает допустимый размер')
    return data.decode('utf-8-sig')


def translate_changelog(text, language):
    # Translate batches of complete lines to keep requests short and preserve their order.
    limit = 3000
    deadline = time.monotonic() + 45
    translated = []
    start = 0
    while start < len(text):
        end = min(start + limit, len(text))
        if end < len(text):
            line_end = text.rfind('\n', start + 1, end)
            if line_end > start:
                end = line_end + 1
            else:
                space = text.rfind(' ', start + 1, end)
                if space > start:
                    end = space + 1
        chunk = text[start:end]
        start = end
        content = chunk.rstrip()
        if not content:
            translated.append(chunk)
            continue
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Translation timed out')
        params = urlencode({'client': 'gtx', 'sl': 'en', 'tl': language, 'dt': 't', 'q': content})
        with urlopen(f'{GOOGLE_TRANSLATE_URL}?{params}', timeout=min(8, remaining)) as response:
            data = response.read(256 * 1024 + 1)
        if len(data) > 256 * 1024:
            raise ValueError('Translation response is too large')
        sentences = json.loads(data)[0]
        result = ''.join(sentence[0] for sentence in sentences)
        if not result.strip():
            raise ValueError('Translation is empty')
        translated.append(result.rstrip() + chunk[len(content):])
    return ''.join(translated)


class ChrCatalog:
    def __init__(self, state, default_paths):
        self.root = state / 'chr-images'
        self.root.mkdir(mode=0o700, exist_ok=True)
        self.index = self.root / 'releases.json'
        self.preference_path = self.root / 'default-version'
        self.partials = self.root / '.downloads'
        self.partials.mkdir(mode=0o700, exist_ok=True)
        self.default_paths = default_paths
        self.lock = threading.RLock()
        self.refresh_lock = threading.Lock()
        self.translation_lock = threading.Lock()
        self.closing = threading.Event()
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='chr-download')
        self.jobs = {}
        self.package_jobs = {}
        self.package_indexes = {}
        self.notes = {}
        self.translations = {}
        self.releases = {}
        self.updated = None
        self.preferred_version = DEFAULT_VERSION
        try:
            saved_version = self.preference_path.read_text(encoding='utf-8').strip()
            if valid_version(saved_version):
                self.preferred_version = saved_version
        except (OSError, ValueError):
            pass
        if self.index.is_file():
            try:
                saved = json.loads(self.index.read_text(encoding='utf-8'))
                if isinstance(saved['releases'], dict):
                    self.releases = saved['releases']
                    self.updated = saved['updated']
            except (OSError, ValueError, TypeError, KeyError):
                pass
        self.releases.setdefault(V6_LONG_TERM['version'], V6_LONG_TERM)

    def image(self, version):
        if not valid_version(version):
            return None
        candidate = self.root / version / f'chr-{version}.img'
        return candidate if candidate.is_file() else None

    def local(self, version):
        return bool(self.image(version) or version == DEFAULT_VERSION and any(path.is_file() for path in self.default_paths))

    @property
    def default_version(self):
        with self.lock:
            return self.preferred_version if self.local(self.preferred_version) else DEFAULT_VERSION

    def set_default(self, version):
        if not valid_version(version):
            raise CatalogError('Выберите версию RouterOS CHR', 400)
        with self.lock:
            if not self.local(version):
                raise CatalogError('Сначала скачайте образ этой версии RouterOS', 409)
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                staged = Path(scratch) / self.preference_path.name
                staged.write_text(version + '\n', encoding='utf-8')
                staged.replace(self.preference_path)
            self.preferred_version = version
            return self.snapshot()

    def snapshot(self):
        with self.lock:
            installed = {}
            for path in self.root.iterdir():
                if self.image(path.name):
                    try:
                        meta = json.loads((path / 'image.json').read_text(encoding='utf-8'))
                        if not isinstance(meta, dict):
                            raise ValueError('Invalid image metadata')
                        installed[path.name] = meta
                    except (OSError, ValueError):
                        installed[path.name] = {'source': 'vendor'}
                        try:
                            installed[path.name]['size'] = int((path / 'archive-size.json').read_text(encoding='utf-8'))
                        except (OSError, ValueError):
                            pass
            default_ready = self.local(DEFAULT_VERSION)
            partials = {part.stem: part.stat().st_size for part in self.partials.glob('*.part')
                        if valid_version(part.stem) and part.is_file()}
            versions = set(self.releases) | {DEFAULT_VERSION} | installed.keys() | partials.keys()
            image_jobs = {version: {'version': version, 'status': 'paused', 'received': size, 'total': None}
                          for version, size in partials.items() if not self.local(version)}
            image_jobs.update(self.jobs)
            releases = []
            for version in versions:
                row = self.releases.get(version, {'version': version, 'published': None,
                                                  'channels': ['Stable'] if version == DEFAULT_VERSION else []})
                job = image_jobs.get(version, {})
                local = version in installed or version == DEFAULT_VERSION and default_ready
                meta = installed.get(version, {})
                releases.append({**row, **meta, 'local': local,
                                 'size': meta.get('size') if local else job.get('total'),
                                 'downloaded': version in installed,
                                 'status': 'ready' if local else job.get('status', 'available')})
            releases.sort(key=lambda release: (release['published'] or '', release['version']), reverse=True)
            return {'defaultVersion': self.default_version, 'updated': self.updated,
                    'releases': releases, 'queue': [dict(job) for job in image_jobs.values()],
                    'packageQueue': [dict(job) for job in self.package_jobs.values()]}

    def require_version(self, version):
        if not valid_version(version):
            raise CatalogError('Некорректная версия RouterOS', 400)
        if version != DEFAULT_VERSION and version not in self.releases and not self.local(version):
            raise CatalogError('Версия отсутствует в каталоге', 404)

    def package_path(self, version, name):
        if not valid_version(version) or not isinstance(name, str) or not PACKAGE_NAME.fullmatch(name):
            raise CatalogError('Некорректный пакет RouterOS', 400)
        return self.root / version / 'packages' / f'{name}-{version}.npk'

    def read_package_index(self, version):
        url = f'{DOWNLOAD_ROOT}/{version}/all_packages-x86-{version}.zip'
        request = Request(url, headers={'Range': f'bytes=-{PACKAGE_DIRECTORY_BYTES}'})
        pattern = re.compile(rf'([a-z][a-z0-9-]{{0,39}})-{re.escape(version)}\.npk', re.ASCII)
        with urlopen(request, timeout=12) as response:
            if response.status != 206:
                raise ValueError('MikroTik did not return the ZIP directory range')
            directory = response.read(PACKAGE_DIRECTORY_BYTES + 1)
            if len(directory) > PACKAGE_DIRECTORY_BYTES:
                raise ValueError('Invalid ZIP directory range')
        # zipfile can list a ZIP's central directory without access to the file data it describes.
        with zipfile.ZipFile(io.BytesIO(directory)) as archive:
            return {match[1]: entry.file_size for entry in archive.infolist()
                    if (match := pattern.fullmatch(entry.filename)) and 0 < entry.file_size <= MAX_NPK}

    def packages(self, version, *, local_only=False):
        with self.lock:
            self.require_version(version)
            index = self.package_indexes.get(version)
        warning = ''
        if index is None and not local_only:
            try:
                index = self.read_package_index(version)
            except FETCH_ERRORS:
                warning = 'Не удалось получить список пакетов x86 с сайта MikroTik'
            else:
                with self.lock:
                    self.package_indexes[version] = index
        with self.lock:
            files = {
                path.name.removesuffix(f'-{version}.npk'): path.stat().st_size
                for path in (self.root / version / 'packages').glob(f'*-{version}.npk') if path.is_file()
            }
            known = files if local_only else {**(index or {}), **files}
            return {'version': version, 'warning': warning, 'packages': [
                {'name': name, 'size': size, 'local': name in files,
                 'status': 'ready' if name in files else self.package_jobs.get((version, name), {}).get('status', 'available')}
                for name, size in sorted(known.items()) if PACKAGE_NAME.fullmatch(name)
            ]}

    def enqueue_packages(self, version, names):
        names = self.validate_package_names(names)
        listing = self.packages(version)
        if listing['warning']:
            raise CatalogError(listing['warning'])
        available = {package['name']: package['size'] for package in listing['packages']}
        if any(name not in available for name in names):
            raise CatalogError('Пакет отсутствует в списке x86 этой версии', 404)
        with self.lock:
            self.require_version(version)
            for name in names:
                key = version, name
                if self.package_path(*key).is_file() or self.active_job(self.package_jobs.get(key)):
                    continue
                self.package_jobs[key] = {'version': version, 'name': name, 'status': 'queued',
                                          'received': 0, 'total': available[name]}
                self.worker.submit(self.download_package, version, name)
            return self.snapshot()

    @staticmethod
    def validate_package_names(names):
        if (not isinstance(names, list) or not 1 <= len(names) <= 32
                or any(not isinstance(name, str) or not PACKAGE_NAME.fullmatch(name) for name in names)):
            raise CatalogError('Выберите пакеты RouterOS из списка', 400)
        return list(dict.fromkeys(names))

    @staticmethod
    def active_job(job):
        return job is not None and job['status'] in ('queued', 'downloading', 'pausing')

    def download_package(self, version, name):
        path = self.package_path(version, name)
        with self.lock:
            job = self.package_jobs[version, name]
            job['status'] = 'downloading'
        url = f'{DOWNLOAD_ROOT}/{version}/{path.name}'
        try:
            checksum = read_vendor(url + '.sha256', 1024).split()
            if len(checksum) != 2 or not re.fullmatch(r'[0-9a-f]{64}', checksum[0]) or checksum[1] != path.name:
                raise ValueError('MikroTik вернул некорректную контрольную сумму пакета')
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                target = Path(scratch) / path.name
                digest = hashlib.sha256()
                received = 0
                deadline = time.monotonic() + 180
                with urlopen(url, timeout=12) as response, target.open('wb') as file:
                    for chunk in iter(lambda: response.read(CHUNK_SIZE), b''):
                        received += len(chunk)
                        if self.closing.is_set() or time.monotonic() >= deadline:
                            raise ValueError('Загрузка прервана')
                        if received > job['total']:
                            raise ValueError('Размер пакета не совпадает с каталогом MikroTik')
                        digest.update(chunk)
                        file.write(chunk)
                        with self.lock:
                            job['received'] = received
                if received != job['total'] or digest.hexdigest() != checksum[0]:
                    raise ValueError('Пакет не прошёл проверку размера и SHA-256')
                with self.lock:
                    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    target.replace(path)
                    job['status'] = 'ready'
        except FETCH_ERRORS as exc:
            with self.lock:
                job.update(status='failed', error=str(exc) if isinstance(exc, ValueError) else 'Не удалось скачать пакет MikroTik')

    def delete_package(self, version, name):
        with self.lock:
            path = self.package_path(version, name)
            key = version, name
            if self.active_job(self.package_jobs.get(key)):
                raise CatalogError('Дождитесь окончания загрузки пакета', 409)
            if not path.is_file():
                raise CatalogError('Скачанный пакет не найден', 404)
            path.unlink()
            self.package_jobs.pop(key, None)
            return self.snapshot()

    def delete_image(self, version):
        with self.lock:
            if not self.image(version):
                raise CatalogError('Удалить можно только скачанный образ CHR', 404)
            if version == self.default_version:
                raise CatalogError('Сначала выберите другую версию по умолчанию', 409)
            jobs = [key for key in self.package_jobs if key[0] == version]
            if self.active_job(self.jobs.get(version)) or any(self.active_job(self.package_jobs[key]) for key in jobs):
                raise CatalogError('Дождитесь окончания загрузок этой версии', 409)
            # Move the release directory together with its cached packages before cleaning it up.
            with tempfile.TemporaryDirectory(dir=self.root, prefix='.deleted-chr-') as scratch:
                (self.root / version).rename(Path(scratch) / version)
                self.jobs.pop(version, None)
                for key in jobs:
                    self.package_jobs.pop(key)
            return self.snapshot()

    def refresh(self):
        with self.refresh_lock:
            try:
                page = ReleasePage()
                page.feed(read_vendor(RELEASE_PAGE, 4 * 1024**2))
                page.close()
                if not page.releases:
                    raise ValueError('Пустой список версий')
            except (*FETCH_ERRORS, KeyError, TypeError, IndexError, AttributeError) as exc:
                raise CatalogError('Не удалось получить список RouterOS CHR с сайта MikroTik') from exc
            updated = datetime.now(timezone.utc).isoformat()
            page.releases.setdefault(V6_LONG_TERM['version'], V6_LONG_TERM)
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                staged = Path(scratch) / self.index.name
                staged.write_text(json.dumps({'updated': updated, 'releases': page.releases}), encoding='utf-8')
                staged.replace(self.index)
            with self.lock:
                self.releases = page.releases
                self.updated = updated
        return self.snapshot()

    def changelog(self, version):
        if not valid_version(version):
            raise CatalogError('Некорректная версия RouterOS', 400)
        with self.lock:
            if version not in self.releases and version != DEFAULT_VERSION and not self.local(version):
                raise CatalogError('Версия отсутствует в каталоге', 404)
            if version in self.notes:
                return self.notes[version]
        url = f'{DOWNLOAD_ROOT}/{version}/CHANGELOG'
        try:
            text = read_vendor(url, 512 * 1024)
            headings = list(re.finditer(r"^\s*What's new in ([\w.]+)\b[^\r\n]*", text, re.MULTILINE | re.IGNORECASE))
            match = next((i for i, heading in enumerate(headings) if heading[1].lower() == version), None)
            if match is None:
                raise ValueError('В журнале отсутствует раздел выбранной версии')
            end = headings[match + 1].start() if match + 1 < len(headings) else len(text)
            notes = {'version': version, 'url': url, 'text': text[headings[match].start():end].strip()}
        except FETCH_ERRORS as exc:
            raise CatalogError(f'Не удалось загрузить changelog RouterOS {version}') from exc
        with self.lock:
            self.notes[version] = notes
        return notes

    def changelog_translation(self, version, language):
        if language not in ('ru', 'lv'):
            raise CatalogError('Выберите русский или латышский язык перевода', 400)
        notes = self.changelog(version)
        key = (version, language)
        if not self.translation_lock.acquire(timeout=8):
            raise CatalogError('Перевод занят. Попробуйте ещё раз.', 503)
        try:
            if key not in self.translations:
                try:
                    translation = translate_changelog(notes['text'], language)
                except HTTPError as exc:
                    if exc.code == 429:
                        raise CatalogError('Google временно ограничил перевод. Попробуйте позже.', 503) from exc
                    raise CatalogError('Не удалось перевести changelog через Google') from exc
                except (*FETCH_ERRORS, TypeError, IndexError, KeyError) as exc:
                    raise CatalogError('Не удалось перевести changelog через Google') from exc
                if len(self.translations) >= 32:
                    self.translations.pop(next(iter(self.translations)))
                self.translations[key] = translation
            return {'language': language, 'text': self.translations[key]}
        finally:
            self.translation_lock.release()

    def enqueue(self, versions):
        if not isinstance(versions, list) or not versions or any(not valid_version(item) for item in versions):
            raise CatalogError('Выберите версии RouterOS для скачивания', 400)
        with self.lock:
            if any(version not in self.releases and version != DEFAULT_VERSION
                   and not (self.partials / f'{version}.part').is_file() for version in versions):
                raise CatalogError('Версия отсутствует в каталоге. Обновите список MikroTik.', 404)
            for version in dict.fromkeys(versions):
                if self.local(version) or self.active_job(self.jobs.get(version)):
                    continue
                partial = self.partials / f'{version}.part'
                received = partial.stat().st_size if partial.is_file() else 0
                job = {'version': version, 'status': 'queued', 'received': received, 'total': None}
                self.jobs[version] = job
                self.worker.submit(self.download, job)
            return self.snapshot()

    def pause_download(self, version):
        with self.lock:
            job = self.jobs.get(version)
            if not self.active_job(job):
                raise CatalogError('У этой версии нет активной загрузки образа', 409)
            job['status'] = 'paused' if job['status'] == 'queued' else 'pausing'
            return self.snapshot()

    def discard_download(self, version):
        if not valid_version(version):
            raise CatalogError('Некорректная версия RouterOS', 400)
        with self.lock:
            job = self.jobs.get(version)
            partial = self.partials / f'{version}.part'
            if self.active_job(job):
                raise CatalogError('Сначала приостановите загрузку образа', 409)
            if self.local(version) or not (job or partial.is_file()):
                raise CatalogError('Незавершённая загрузка образа не найдена', 404)
            partial.unlink(missing_ok=True)
            self.jobs.pop(version, None)
            return self.snapshot()

    def check_download(self, job):
        if self.closing.is_set() or job['status'] == 'pausing':
            raise InterruptedError()

    def transfer_archive(self, url, archive, checksum, job):
        offset = archive.stat().st_size if archive.is_file() else 0
        if offset > MAX_ZIP:
            with self.lock:
                archive.unlink()
            offset = 0
        if offset and sha256(archive) == checksum:
            return offset
        request = Request(url, headers={'Range': f'bytes={offset}-'} if offset else {})
        try:
            response = urlopen(request, timeout=12)
        except HTTPError as exc:
            if not offset or exc.code != 416:
                raise
            exc.close()
            response = urlopen(url, timeout=12)
        with response:
            if response.status == 206:
                content_range = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.headers.get('Content-Range', ''))
                if not content_range:
                    raise ValueError('MikroTik вернул некорректный диапазон загрузки')
                start, end, total = map(int, content_range.groups())
                if start != offset or end != total - 1 or start > end:
                    raise ValueError('MikroTik вернул некорректный диапазон загрузки')
            else:
                offset = 0
                total = int(response.headers.get('Content-Length') or 0)
            if not 0 <= total <= MAX_ZIP:
                raise ValueError('Размер ZIP превышает допустимый')
            progress = offset
            deadline = time.monotonic() + 240
            with self.lock:
                self.check_download(job)
                job.update(total=total or None, received=progress)
            with archive.open('ab' if offset else 'wb') as file:
                while True:
                    self.check_download(job)
                    if time.monotonic() >= deadline:
                        raise TimeoutError('Превышено время загрузки')
                    block = response.read(CHUNK_SIZE)
                    if not block:
                        break
                    if progress + len(block) > MAX_ZIP:
                        raise ValueError('Размер ZIP превышает допустимый')
                    file.write(block)
                    progress += len(block)
                    with self.lock:
                        job['received'] = progress
        if total and progress != total:
            raise OSError('Incomplete image transfer')
        return progress

    def unpack_image(self, archive, raw, expected_name=None):
        with zipfile.ZipFile(archive) as compressed:
            images = [member for member in compressed.infolist()
                      if not member.is_dir() and member.filename.lower().endswith('.img')]
            if len(images) != 1 or (expected_name and images[0].filename != expected_name):
                raise ValueError('ZIP должен содержать один образ .img')
            member = images[0]
            if not 512 <= member.file_size <= MAX_IMAGE or member.file_size % 512:
                raise ValueError('Некорректный размер диска CHR')
            with compressed.open(member) as source, raw.open('wb') as destination:
                shutil.copyfileobj(source, destination, CHUNK_SIZE)

    def publish_image(self, version, raw, meta):
        directory = self.root / version
        directory.mkdir(mode=0o700, exist_ok=True)
        raw.chmod(0o444)
        metadata = raw.parent / 'image.json'
        metadata.write_text(json.dumps(meta, ensure_ascii=False), encoding='utf-8')
        metadata.replace(directory / 'image.json')
        raw.replace(directory / f'chr-{version}.img')

    def image_checksum(self, version):
        with self.lock:
            self.require_version(version)
            path = self.image(version)
            if path is not None:
                return {'sha256': sha256(path)}
            if version == DEFAULT_VERSION and self.local(version):
                return {'sha256': IMAGE_RAW_HASH}
            raise CatalogError('Образ RouterOS ещё не скачан', 404)

    def import_image(self, version, archive, format_name, expected_hash):
        if not valid_version(version) or format_name not in ('img', 'zip'):
            raise CatalogError('Укажите версию RouterOS и файл .img или .zip', 400)
        if expected_hash and not CHECKSUM.fullmatch(expected_hash):
            raise CatalogError('SHA-256 должен содержать 64 шестнадцатеричных символа', 400)
        try:
            if expected_hash and expected_hash != sha256(archive):
                raise ValueError('SHA-256 загруженного файла не совпадает с указанным')
            with tempfile.TemporaryDirectory(dir=self.root, prefix='.import-image-') as scratch:
                raw = Path(scratch) / f'chr-{version}.img'
                if format_name == 'zip':
                    self.unpack_image(archive, raw)
                else:
                    archive.replace(raw)
                if not 512 <= raw.stat().st_size <= MAX_IMAGE or raw.stat().st_size % 512:
                    raise ValueError('Некорректный размер диска CHR')
                with raw.open('rb') as file:
                    sector = file.read(512)
                if sector[510:] != b'\x55\xaa' or not any(sector[450:510:16]):
                    raise ValueError('В файле отсутствует таблица разделов диска CHR')
                digest = sha256(raw)
                if version == DEFAULT_VERSION and digest != IMAGE_RAW_HASH:
                    raise ValueError('SHA-256 не совпадает с базовым образом RouterOS')
                with self.lock:
                    if self.local(version) or self.active_job(self.jobs.get(version)):
                        raise CatalogError('Образ этой версии уже есть в стенде или загружается', 409)
                    self.publish_image(version, raw, {'source': 'local', 'sha256': digest,
                                                     'size': raw.stat().st_size})
                    self.jobs.pop(version, None)
                    (self.partials / f'{version}.part').unlink(missing_ok=True)
                    return self.snapshot()
        except (ValueError, KeyError, zipfile.BadZipFile, RuntimeError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else 'Не удалось прочитать ZIP с образом CHR'
            raise CatalogError(message, 400) from exc

    def download(self, job):
        version = job['version']
        with self.lock:
            if job['status'] != 'queued' or self.closing.is_set():
                return
            job['status'] = 'downloading'
        name = f'chr-{version}.img'
        url = f'{DOWNLOAD_ROOT}/{version}/{name}.zip'
        archive = self.partials / f'{version}.part'
        try:
            checksum = read_vendor(url + '.sha256', 1024).split()
            if (len(checksum) != 2 or not CHECKSUM.fullmatch(checksum[0]) or checksum[1] != name + '.zip'
                    or version == DEFAULT_VERSION and checksum[0] != IMAGE_ZIP_HASH):
                raise ValueError('MikroTik вернул некорректную контрольную сумму ZIP')
            self.check_download(job)
            received = self.transfer_archive(url, archive, checksum[0], job)
            self.check_download(job)
            if sha256(archive) != checksum[0]:
                with self.lock:
                    archive.unlink()
                    job['received'] = 0
                raise ValueError('SHA-256 скачанного ZIP не совпадает с опубликованным MikroTik')
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                raw = Path(scratch) / name
                self.unpack_image(archive, raw, name)
                digest = sha256(raw)
                if version == DEFAULT_VERSION and digest != IMAGE_RAW_HASH:
                    raise ValueError('SHA-256 распакованного диска не совпадает с базовым образом')
                with self.lock:
                    self.check_download(job)
                    self.publish_image(version, raw, {'source': 'vendor', 'sha256': digest, 'size': received})
                    archive.unlink()
                    job.update(status='ready', received=received, total=received)
        except InterruptedError:
            with self.lock:
                job['status'] = 'paused'
        except (*FETCH_ERRORS, KeyError) as exc:
            if isinstance(exc, HTTPError):
                message = f'Сайт MikroTik ответил HTTP {exc.code}'
            elif isinstance(exc, ValueError):
                message = str(exc)
            else:
                message = 'Не удалось скачать или распаковать образ MikroTik'
            with self.lock:
                if job['status'] == 'pausing' or self.closing.is_set():
                    job['status'] = 'paused'
                else:
                    job.update(status='failed', error=message)

    def close(self):
        self.closing.set()
        self.worker.shutdown(wait=True, cancel_futures=True)


def ensure_image(state, archive):
    raw = state / IMAGE_FILE
    if raw.is_file() and sha256(raw) == IMAGE_RAW_HASH:
        return raw
    with tempfile.TemporaryDirectory(dir=state) as folder:
        work = Path(folder)
        if archive is None:
            archive = work / (IMAGE_FILE + '.zip')
            print('Downloading the official MikroTik CHR 7.25.2 image (44 MiB).', flush=True)
            subprocess.run([
                'curl', '--http1.1', '--fail', '--location', '--retry', '2', '--connect-timeout', '15',
                '--max-time', '180', '--output', str(archive), IMAGE_URL,
            ], check=True)
        if sha256(archive) != IMAGE_ZIP_HASH:
            raise RuntimeError(f'SHA-256 mismatch for {archive}. Use the official CHR 7.25.2 raw disk ZIP.')
        tmp_raw = work / IMAGE_FILE
        with zipfile.ZipFile(archive) as z, z.open(IMAGE_FILE) as source, tmp_raw.open('wb') as target:
            shutil.copyfileobj(source, target)
        if sha256(tmp_raw) != IMAGE_RAW_HASH:
            raise RuntimeError('The extracted CHR image failed its SHA-256 check.')
        tmp_raw.replace(raw)
    return raw


def qmp(path, command, arguments=None):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(4)
        sock.connect(str(path))
        with sock.makefile('rwb') as stream:
            greeting = json.loads(stream.readline())
            if 'QMP' not in greeting:
                raise RuntimeError(f'{path.stem}: unexpected QMP greeting')
            for call in ({'execute': 'qmp_capabilities'}, {'execute': command, 'arguments': arguments or {}}):
                stream.write(json.dumps(call).encode() + b'\n')
                stream.flush()
                while True:
                    response = json.loads(stream.readline())
                    if 'error' in response:
                        raise RuntimeError(f'{path.stem}: {response["error"]["desc"]}')
                    if 'return' in response:
                        break
            return response['return']


def ssh_diagnostic(port, key, known_hosts, command):
    args = [
        'ssh', '-F', '/dev/null', '-nT', '-i', str(key), '-p', str(port),
        '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes', '-o', 'IdentityAgent=none',
        '-o', 'StrictHostKeyChecking=accept-new', '-o', f'UserKnownHostsFile={known_hosts}',
        '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'ConnectTimeout=5', '-o', 'LogLevel=ERROR',
        f'{DIAGNOSTIC_USER}@127.0.0.1', DIAGNOSTIC_COMMANDS[command],
    ]
    output = bytearray()
    deadline = time.monotonic() + 12
    with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process, selectors.DefaultSelector() as selector:
        try:
            selector.register(process.stdout, selectors.EVENT_READ)
            while len(output) <= DIAGNOSTIC_OUTPUT_LIMIT:
                if not selector.select(max(0, deadline - time.monotonic())):
                    raise subprocess.TimeoutExpired(args[0], 12)
                chunk = os.read(process.stdout.fileno(), min(8192, DIAGNOSTIC_OUTPUT_LIMIT + 1 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
            truncated = len(output) > DIAGNOSTIC_OUTPUT_LIMIT
            code = 0 if truncated else process.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if process.poll() is None:
                process.kill()
    return {
        'output': ANSI.sub(b'', output[:DIAGNOSTIC_OUTPUT_LIMIT]).decode(errors='replace').replace('\r', ''),
        'truncated': truncated,
        'exitCode': code,
    }


class RouterConsole:
    def __init__(self, path, password='', login_timeout=480, *, legacy=False):
        self.path = path
        self.password = password
        self.login_timeout = login_timeout
        self.node = path.stem
        self.legacy = legacy

    def __enter__(self):
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(0.35)
        try:
            self.socket.connect(str(self.path))
            self.synchronize()
        except BaseException:
            self.socket.close()
            raise
        return self

    def __exit__(self, *exc):
        self.socket.close()

    def read(self, test, timeout, cancelled=None):
        data = bytearray()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if cancelled is not None and cancelled.is_set():
                break
            try:
                chunk = self.socket.recv(65536)
            except TimeoutError:
                continue
            if not chunk:
                raise RuntimeError(f'{self.node}: serial console disconnected')
            data.extend(chunk)
            norm = ANSI.sub(b'', data)
            if test(norm):
                return norm
        return ANSI.sub(b'', data)

    def synchronize(self):
        replies = (
            (re.compile(rb'Login:\s*$', re.I), b'admin+cte240w\r' if self.legacy else b'admin+ct\r'),
            (re.compile(rb'Password:\s*$', re.I), self.password.encode() + b'\r'),
            (re.compile(rb'\[Y/n\]:?\s*$', re.I), b'n\r'),
            (re.compile(rb'new password>\s*$', re.I), b'\x03'),
            (re.compile(rb'-- \[Q quit[^\r\n]*\s*$', re.I), b'q'),
        )
        self.socket.sendall(b'\x03\r')
        limit = time.monotonic() + self.login_timeout
        last = b''
        login_started = False
        while time.monotonic() < limit:
            last = self.read(lambda data: PROMPT.search(data) or any(prompt.search(data) for prompt, _ in replies), 8)
            if PROMPT.search(last):
                self.read(lambda _: False, 0.45)
                return
            response = next((response for prompt, response in replies if prompt.search(last)), None)
            if response is not None:
                self.socket.sendall(response)
                login_started = True
            elif not login_started:
                self.socket.sendall(b'\r')
        raise RuntimeError(f'{self.node}: no RouterOS console prompt ({last[-200:]!r})')

    def run(self, command, timeout=40):
        if self.legacy:
            marker = secrets.token_hex(8).encode()
            self.socket.sendall(command.encode() + b'\r:put "' + marker + b'"\r')
            result = self.read(lambda data: marker in data.splitlines() and PROMPT.search(data), timeout)
            if marker not in result.splitlines():
                raise RuntimeError(f'{self.node}: command timed out: {command.split()[0]}')
            result = result.split(b'\n' + marker, 1)[0].split(b'\r' + marker, 1)[0]
            return result.decode(errors='replace').replace('\r', '')
        self.socket.sendall(command.encode() + b'\r')
        result = self.read(lambda data: b'\n' in data and PROMPT.search(data), timeout)
        if not PROMPT.search(result):
            raise RuntimeError(f'{self.node}: command timed out: {command.split()[0]}')
        return result.decode(errors='replace').replace('\r', '')


    def expect(self, command, marker, timeout=60):
        result = self.run(command, timeout)
        lines = [line.strip() for line in result.splitlines()]
        if marker not in lines:
            detail = next((line for line in lines if line.startswith(('failure:', 'expected ', 'syntax ', 'bad command'))),
                          result[-700:])
            raise RuntimeError(f'{self.node}: {command.split()[0]}: {detail}')

    def reboot(self, cancelled):
        confirmation = re.compile(rb'\[y/N\]\s*:?\s*$', re.I)
        login = re.compile(rb'Login:\s*$', re.I)
        self.socket.sendall(b'/system/reboot\r')
        if not confirmation.search(self.read(confirmation.search, 8, cancelled)) or cancelled.is_set():
            raise RuntimeError('RouterOS не подтвердил готовность к перезагрузке')
        self.socket.sendall(b'y\r')
        if not login.search(self.read(login.search, 240, cancelled)):
            raise RuntimeError('Не удалось дождаться перезапуска CHR')

    def sign_certificate(self, name, ca=None):
        signer = f' ca={ca}' if ca else ''
        signing = f'/certificate sign {name}{signer}'
        if self.legacy:
            signing = f':execute {{ {signing} }}'
        self.expect(f':do {{ {signing}; :put "LAB-OK" }}', 'LAB-OK', timeout=120)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            result = self.run(f':put ("LAB-FINGERPRINT=" . [:len [/certificate get [find name={name}] fingerprint]])')
            if 'LAB-FINGERPRINT=64' in result.splitlines():
                return
            time.sleep(2)
        raise RuntimeError(f'{self.node}: {name} signing did not finish')

    def wait_for_ports(self, interfaces, timeout):
        deadline = time.monotonic() + timeout
        while True:
            info = self.run(':foreach i in=[/interface ethernet find] do={ '
                            ':put ("LAB-MAC=" . [/interface ethernet get $i orig-mac-address]) }')
            seen = {line.removeprefix('LAB-MAC=').strip().upper()
                    for line in info.splitlines() if line.startswith('LAB-MAC=')}
            missing = [name for name, mac in interfaces.items() if mac.upper() not in seen]
            remaining = deadline - time.monotonic()
            if not missing or remaining <= 0:
                return missing
            time.sleep(min(2, remaining))

    def configure_ports(self, interfaces):
        for name, mac in interfaces.items():
            same = f'[/interface ethernet find where orig-mac-address={mac.upper()} and name!={name}]'
            self.expect(f':do {{ :if ([:len {same}] > 0) do={{ /interface ethernet set {same} '
                        f'name=lab-move-{name} }}; :put "LAB-OK" }}', 'LAB-OK')
        for name, mac in interfaces.items():
            target = f'[/interface ethernet find where orig-mac-address={mac.upper()}]'
            self.expect(f':do {{ /interface ethernet set {target} name={name}; :put "LAB-OK" }}', 'LAB-OK')

    def enable_management(self):
        for command in (
            '/ip service set [find name=www] disabled=no address=10.77.0.2/32 port=80',
            '/ip service set [find name=winbox] disabled=no address=10.77.0.2/32 port=8291',
        ):
            self.expect(f':do {{ {command}; :put "LAB-OK" }}', 'LAB-OK')

    def enable_remote_management(self, public_key, password):
        user = DIAGNOSTIC_USER
        setup = (
            f':if ([:len [/user/group/find name={user}]] = 0) do={{ /user/group/add name={user} policy=read,ssh }}',
            f':if ([:len [/user/find name={user}]] = 0) do={{ /user/add name={user} group={user} '
            f'address=10.77.0.2/32 password="{password}" }}',
            f'/user/group/set [find name={user}] policy=read,ssh',
            f'/user/set [find name={user}] group={user} address=10.77.0.2/32 disabled=no',
            '/ip/service/set [find name=ssh] disabled=no address=10.77.0.2/32 port=22',
            '/ip/service/set [find name=api] disabled=no address=10.77.0.2/32 port=8728',
            '/ip/service/set [find name=api-ssl] disabled=no address=10.77.0.2/32 port=8729 certificate=lab-web',
        )
        for command in setup:
            self.expect(f':do {{ {command}; :put "LAB-OK" }}', 'LAB-OK')
        self.add_ssh_key(user, public_key)

    def add_ssh_key(self, user, public_key):
        filename = f'{user}.pub'
        file = f'[/file/find name={filename}]'
        self.run(f':if ([:len {file}] > 0) do={{ /file/remove {file} }}')
        try:
            self.expect(f':do {{ /file/add type=file name={filename} contents="{public_key}"; :put "LAB-OK" }}',
                        'LAB-OK')
            self.expect(f':do {{ /user/ssh-keys/remove [find user={user}]; '
                        f'/user/ssh-keys/import user={user} public-key-file={filename}; :put "LAB-OK" }}', 'LAB-OK')
        finally:
            self.run(f':if ([:len {file}] > 0) do={{ /file/remove {file} }}')

    def stage_packages(self, directory, filenames, port, key, known_hosts, public_key):
        user = f'lab-npk-{secrets.token_hex(4)}'
        password = secrets.token_hex(24)
        paths = {name: f'[/file/find name={name}]' for name in filenames}
        for item in paths.values():
            if 'LAB-EXISTS' in self.run(f':if ([:len {item}] > 0) do={{ :put "LAB-EXISTS" }}').splitlines():
                raise RuntimeError('На CHR уже есть файл пакета с таким именем')
        try:
            try:
                self.expect(f':do {{ /user/group/add name={user} policy=read,write,ssh,ftp; :put "LAB-OK" }}', 'LAB-OK')
                self.expect(f':do {{ /user/add name={user} group={user} address=10.77.0.2/32 '
                            f'password="{password}"; :put "LAB-OK" }}', 'LAB-OK')
                self.add_ssh_key(user, public_key)
                batch = ''.join(f'put {name} {name}\n' for name in filenames)
                args = [
                    'sftp', '-q', '-F', '/dev/null', '-b', '-', '-P', str(port), '-i', str(key),
                    '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes', '-o', 'IdentityAgent=none',
                    '-o', 'StrictHostKeyChecking=yes', '-o', f'UserKnownHostsFile={known_hosts}',
                    '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'ConnectTimeout=5', f'{user}@127.0.0.1',
                ]
                transfer = subprocess.run(args, input=batch, text=True, capture_output=True, timeout=100, cwd=directory)
                if transfer.returncode:
                    raise RuntimeError('Не удалось передать пакеты на CHR по SFTP')
                for name, item in paths.items():
                    size = (directory / name).stat().st_size
                    self.expect(f':if ([:len {item}] = 1) do={{ :if ([/file/get {item} size] = {size}) '
                                f'do={{ :put "LAB-OK" }} }}', 'LAB-OK')
            finally:
                self.run(f':if ([:len [/user/find name={user}]] > 0) do={{ /user/remove [find name={user}] }}')
                self.run(f':if ([:len [/user/group/find name={user}]] > 0) do={{ /user/group/remove [find name={user}] }}')
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            for item in paths.values():
                try:
                    self.run(f':if ([:len {item}] > 0) do={{ /file/remove {item} }}')
                except (OSError, RuntimeError):
                    break
            raise RuntimeError(str(exc).replace(password, '***')) from exc

    def import_script(self, source, filename):
        file_name = f'{filename}.txt' if self.legacy else filename
        existing = f'[/file find where name={file_name}]'
        self.run(f':if ([:len {existing}] > 0) do={{ /file remove {existing} }}')
        quoted = source.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        quoted = quoted.replace('$', '\\$').replace('\t', '\\t')
        try:
            if self.legacy:
                # RouterOS v6 creates files with print file= and changes their contents with set.
                self.run(f'/file print file={filename}')
                self.run(f'/file set {existing} contents="{quoted}"', timeout=120)
            else:
                self.run(f'/file add type=file name={filename} contents="{quoted}"', timeout=120)
            length = self.run(f':put ("LAB-IMPORT=" . [:len [/file get {existing} contents]])')
            if f'LAB-IMPORT={len(source.encode("utf-8"))}' not in length.splitlines():
                raise RuntimeError(f'не удалось загрузить весь файл {filename} в RouterOS')
            result = self.run(f'/import file-name={file_name}', timeout=120)
            if 'successfully' not in result:
                if filename == 'lab-start.rsc':
                    errors = [line.strip() for line in result.splitlines()
                              if line.strip().lower().startswith(('failure', 'expected', 'syntax', 'bad command'))]
                    raise RuntimeError(errors[0] if errors else 'RouterOS вернул ошибку при импорте .rsc')
                raise RuntimeError(f'ошибка импорта {filename}: {result[-500:]}')
        finally:
            self.run(f':if ([:len {existing}] > 0) do={{ /file remove {existing} }}')

    def provision(self, name, config, password):
        if config is not None:
            self.import_script(config.read_text(encoding='ascii'), 'lab.rsc')
        if self.legacy:
            client = '[/ip dhcp-client find interface=lab-mgmt]'
            self.expect(f':do {{ :if ([:len {client}] > 0) do={{ /ip dhcp-client disable {client} }}; '
                        ':put "LAB-OK" }', 'LAB-OK')
        setup = (
            f'/system identity set name={name}',
            '/ip address add address=10.77.0.15/24 interface=lab-mgmt comment=lab-web',
            f'/certificate add name=lab-ca common-name={name}-lab-ca days-valid=3650 '
            'key-usage=key-cert-sign,crl-sign',
            f'/certificate add name=lab-web common-name={name} days-valid=3650 '
            'key-usage=digital-signature,key-encipherment,tls-server',
        )
        self.enable_management()
        for command in setup:
            self.expect(f':do {{ {command}; :put "LAB-OK" }}', 'LAB-OK', timeout=120)
        self.sign_certificate('lab-ca')
        self.sign_certificate('lab-web', ca='lab-ca')
        self.expect(':do { /ip service set [find name=www-ssl] disabled=no address=10.77.0.2/32 '
                    'certificate=lab-web port=443; :put "LAB-OK" }', 'LAB-OK')
        self.expect(f':do {{ /user set [find name=admin] password="{password}"; :put "LAB-OK" }}', 'LAB-OK')
