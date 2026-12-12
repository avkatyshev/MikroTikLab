from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
from http.client import HTTPException
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen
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
VERSION = re.compile(r'7\.\d{1,3}(?:\.\d{1,3})?(?:(?:beta|rc)\d{1,3})?', re.ASCII)
CHANNELS = {'longTerm': 'Long-term', 'stable': 'Stable', 'testing': 'Testing', 'development': 'Development'}
CHUNK_SIZE = 256 * 1024
MAX_IMAGE = 256 * 1024**2
MAX_ZIP = 160 * 1024**2
FETCH_ERRORS = (OSError, HTTPException, ValueError, RuntimeError, zipfile.BadZipFile)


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
        self.default_paths = default_paths
        self.lock = threading.RLock()
        self.refresh_lock = threading.Lock()
        self.translation_lock = threading.Lock()
        self.closing = threading.Event()
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='chr-download')
        self.jobs = {}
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
                        installed[path.name] = json.loads((path / 'archive-size.json').read_text(encoding='utf-8'))
                    except (OSError, ValueError):
                        installed[path.name] = None
            default_ready = self.local(DEFAULT_VERSION)
            versions = set(self.releases) | {DEFAULT_VERSION} | installed.keys()
            releases = []
            for version in versions:
                row = self.releases.get(version, {'version': version, 'published': None,
                                                  'channels': ['Stable'] if version == DEFAULT_VERSION else []})
                job = self.jobs.get(version, {})
                local = version in installed or version == DEFAULT_VERSION and default_ready
                releases.append({**row, 'local': local, 'size': job.get('total') or installed.get(version),
                                 'status': 'ready' if local else job.get('status', 'available')})
            releases.sort(key=lambda release: (release['published'] or '', release['version']), reverse=True)
            return {'defaultVersion': self.default_version, 'updated': self.updated,
                    'releases': releases, 'queue': [dict(job) for job in self.jobs.values()]}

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
            if any(version not in self.releases and version != DEFAULT_VERSION for version in versions):
                raise CatalogError('Версия отсутствует в каталоге. Обновите список MikroTik.', 404)
            for version in dict.fromkeys(versions):
                previous = self.jobs.get(version, {})
                if self.local(version) or previous.get('status') in ('queued', 'downloading'):
                    continue
                self.jobs[version] = {'version': version, 'status': 'queued', 'received': 0, 'total': None}
                self.worker.submit(self.download, version)
            return self.snapshot()

    def download(self, version):
        with self.lock:
            job = self.jobs[version]
            job['status'] = 'downloading'
        name = f'chr-{version}.img'
        url = f'{DOWNLOAD_ROOT}/{version}/{name}.zip'
        try:
            checksum = read_vendor(url + '.sha256', 1024).split()
            if (len(checksum) != 2 or not re.fullmatch(r'[0-9a-f]{64}', checksum[0]) or checksum[1] != name + '.zip'
                    or version == DEFAULT_VERSION and checksum[0] != IMAGE_ZIP_HASH):
                raise ValueError('MikroTik вернул некорректную контрольную сумму ZIP')
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                work = Path(scratch)
                archive = work / (name + '.zip')
                checksum_actual = hashlib.sha256()
                started = time.monotonic()
                received = 0
                with urlopen(url, timeout=12) as response, archive.open('wb') as file:
                    total = int(response.headers.get('Content-Length') or 0)
                    if not 0 <= total <= MAX_ZIP:
                        raise ValueError('Размер ZIP превышает допустимый')
                    with self.lock:
                        job['total'] = total or None
                    for chunk in iter(lambda: response.read(CHUNK_SIZE), b''):
                        received += len(chunk)
                        if self.closing.is_set() or time.monotonic() - started > 240:
                            raise ValueError('Загрузка прервана')
                        if received > MAX_ZIP:
                            raise ValueError('Размер ZIP превышает допустимый')
                        checksum_actual.update(chunk)
                        file.write(chunk)
                        with self.lock:
                            job['received'] = received
                if checksum_actual.hexdigest() != checksum[0]:
                    raise ValueError('SHA-256 скачанного ZIP не совпадает с опубликованным MikroTik')
                package = work / 'image'
                package.mkdir()
                raw = package / name
                with zipfile.ZipFile(archive) as compressed:
                    member = compressed.getinfo(name)
                    if member.is_dir() or not 0 < member.file_size <= MAX_IMAGE or member.file_size % 512:
                        raise ValueError('Некорректный размер диска CHR')
                    with compressed.open(member) as source, raw.open('wb') as destination:
                        shutil.copyfileobj(source, destination)
                if version == DEFAULT_VERSION and sha256(raw) != IMAGE_RAW_HASH:
                    raise ValueError('SHA-256 распакованного диска не совпадает с базовым образом')
                (package / 'archive-size.json').write_text(str(received), encoding='utf-8')
                raw.chmod(0o444)
                package.rename(self.root / version)
            with self.lock:
                job.update(status='ready', total=received)
        except (*FETCH_ERRORS, KeyError) as exc:
            if isinstance(exc, HTTPError):
                message = f'Сайт MikroTik ответил HTTP {exc.code}'
            elif isinstance(exc, ValueError):
                message = str(exc)
            else:
                message = 'Не удалось скачать или распаковать образ MikroTik'
            with self.lock:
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


class RouterConsole:
    def __init__(self, path, password=''):
        self.path = path
        self.password = password
        self.node = path.stem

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

    def read(self, test, timeout):
        data = bytearray()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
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
            (re.compile(rb'Login:\s*$', re.I), b'admin+ct\r'),
            (re.compile(rb'Password:\s*$', re.I), self.password.encode() + b'\r'),
            (re.compile(rb'\[Y/n\]:?\s*$', re.I), b'n\r'),
            (re.compile(rb'new password>\s*$', re.I), b'\x03'),
            (re.compile(rb'-- \[Q quit[^\r\n]*\s*$', re.I), b'q'),
        )
        self.socket.sendall(b'\x03\r')
        limit = time.monotonic() + 480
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
        self.socket.sendall(command.encode() + b'\r')
        result = self.read(lambda data: b'\n' in data and PROMPT.search(data), timeout)
        if not PROMPT.search(result):
            raise RuntimeError(f'{self.node}: command timed out: {command.split()[0]}')
        return result.decode(errors='replace').replace('\r', '')


    def expect(self, command, marker, timeout=60):
        result = self.run(command, timeout)
        if marker not in result.splitlines():
            raise RuntimeError(f'{self.node}: {command.split()[0]}: {result[-700:]}')

    def sign_certificate(self, name, ca=None):
        signer = f' ca={ca}' if ca else ''
        self.expect(f':do {{ /certificate/sign {name}{signer}; :put "LAB-OK" }}', 'LAB-OK', timeout=120)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            result = self.run(f':put ("LAB-FINGERPRINT=" . [:len [/certificate/get [find name={name}] fingerprint]])')
            if 'LAB-FINGERPRINT=64' in result.splitlines():
                return
            time.sleep(2)
        raise RuntimeError(f'{self.node}: {name} signing did not finish')

    def configure_ports(self, ports, management_mac):
        interfaces = {'lab-mgmt': management_mac, **{f'ether{port}': mac for port, mac in ports.items()}}
        for _ in range(50):
            info = self.run(':put ("LAB-NICS=" . [:len [/interface/ethernet/find]])')
            if f'LAB-NICS={len(interfaces)}' in info.splitlines():
                break
            time.sleep(2)
        else:
            raise RuntimeError(f'{self.node}: CHR не обнаружил {len(interfaces)} Ethernet-интерфейсов')

        for name, mac in interfaces.items():
            same = f'[/interface/ethernet/find where mac-address={mac.upper()} and name!={name}]'
            self.expect(f':do {{ :if ([:len {same}] > 0) do={{ /interface/ethernet/set {same} '
                        f'name=lab-move-{name} }}; :put "LAB-OK" }}', 'LAB-OK')
        for name, mac in interfaces.items():
            target = f'[/interface/ethernet/find where mac-address={mac.upper()}]'
            self.expect(f':do {{ /interface/ethernet/set {target} name={name}; :put "LAB-OK" }}', 'LAB-OK')

    def enable_management(self):
        for command in (
            '/ip/service/set [find name=www] disabled=no address=10.77.0.2/32 port=80',
            '/ip/service/set [find name=winbox] disabled=no address=10.77.0.2/32 port=8291',
        ):
            self.expect(f':do {{ {command}; :put "LAB-OK" }}', 'LAB-OK')

    def import_script(self, source, filename):
        existing = f'[/file/find where name={filename}]'
        self.run(f':if ([:len {existing}] > 0) do={{ /file/remove {existing} }}')
        quoted = source.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        quoted = quoted.replace('$', '\\$').replace('\t', '\\t')
        try:
            self.run(f'/file/add type=file name={filename} contents="{quoted}"', timeout=120)
            length = self.run(f':put ("LAB-IMPORT=" . [:len [/file/get {existing} contents]])')
            if f'LAB-IMPORT={len(source.encode("utf-8"))}' not in length.splitlines():
                raise RuntimeError(f'не удалось загрузить весь файл {filename} в RouterOS')
            result = self.run(f'/import file-name={filename}', timeout=120)
            if 'successfully' not in result:
                if filename == 'lab-start.rsc':
                    errors = [line.strip() for line in result.splitlines()
                              if line.strip().lower().startswith(('failure', 'expected', 'syntax', 'bad command'))]
                    raise RuntimeError(errors[0] if errors else 'RouterOS вернул ошибку при импорте .rsc')
                raise RuntimeError(f'ошибка импорта {filename}: {result[-500:]}')
        finally:
            self.run(f':if ([:len {existing}] > 0) do={{ /file/remove {existing} }}')

    def provision(self, name, config, password):
        if config is not None:
            self.import_script(config.read_text(encoding='ascii'), 'lab.rsc')
        setup = (
            f'/system/identity/set name={name}',
            '/ip/address/add address=10.77.0.15/24 interface=lab-mgmt comment=lab-web',
            f'/certificate/add name=lab-ca common-name={name}-lab-ca days-valid=3650 '
            'key-usage=key-cert-sign,crl-sign',
            f'/certificate/add name=lab-web common-name={name} days-valid=3650 '
            'key-usage=digital-signature,key-encipherment,tls-server',
        )
        self.enable_management()
        for command in setup:
            self.expect(f':do {{ {command}; :put "LAB-OK" }}', 'LAB-OK', timeout=120)
        self.sign_certificate('lab-ca')
        self.sign_certificate('lab-web', ca='lab-ca')
        self.expect(':do { /ip/service/set [find name=www-ssl] disabled=no address=10.77.0.2/32 '
                    'certificate=lab-web port=443; :put "LAB-OK" }', 'LAB-OK')
        self.expect(f':do {{ /user/set [find name=admin] password="{password}"; :put "LAB-OK" }}', 'LAB-OK')
