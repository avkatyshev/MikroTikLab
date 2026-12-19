"""Portable snapshots of a stopped lab and recovery of interrupted restores."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import tempfile
import time
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

from routeros import DEFAULT_VERSION, IMAGE_RAW_HASH, MAX_CHR_PORTS, MAX_IMAGE


MAX_ARCHIVE = 9 * 1024**3
MAX_GRAPH = 512 * 1024
MAX_DISK = 256 * 1024**2
DISK_CAPACITY = 128 * 1024**2
LINUX_DISK_CAPACITY = 4 * 1024**3
MAX_LINUX_DISK = LINUX_DISK_CAPACITY + 64 * 1024**2
RESTORE = '.restore-lab'
PROJECT_BACKUPS = ('chr-backups', 'chr-image-backups')


class ArchiveError(ValueError):
    pass


def configuration_name(name):
    if not isinstance(name, str) or not name.strip() or len(name) > 80 or not name.isprintable():
        raise ArchiveError('Введите название конфигурации длиной до 80 символов')
    return name.strip()


def manifest(name, graph):
    if any(node.get('kind') == 'linux' for node in graph['nodes']):
        version = 3
    elif any(node.get('routeros_version', DEFAULT_VERSION) != DEFAULT_VERSION
             for node in graph['nodes'] if node.get('kind', 'router') == 'router'):
        version = 2
    else:
        version = 1
    details = {'version': version, 'name': configuration_name(name),
               'created': datetime.now(timezone.utc).isoformat()}
    if version == 1:
        details['image_sha256'] = IMAGE_RAW_HASH
    return details


def read_json(archive, name, limit):
    if archive.getinfo(name).file_size > limit:
        raise ArchiveError('Слишком большой файл с данными архива')
    with archive.open(name) as source:
        return json.load(source)


def describe(archive):
    data = read_json(archive, 'manifest.json', 4096)
    if (not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] not in (1, 2, 3)
            or data['version'] == 1 and data.get('image_sha256') != IMAGE_RAW_HASH):
        raise ArchiveError('Архив не совместим с этой версией стенда')
    name = configuration_name(data.get('name'))
    created = data.get('created')
    if not isinstance(created, str) or datetime.fromisoformat(created).tzinfo is None:
        raise ArchiveError('В архиве отсутствует корректная дата сохранения')
    return {'name': name, 'created': created, 'version': data['version']}


def archive_disks(graph, runtime):
    disks = []
    for node in graph['nodes']:
        kind = node.get('kind', 'router')
        if kind not in ('router', 'linux'):
            continue
        slot = node['id']
        disk = runtime / (f'{slot}.linux.qcow2' if kind == 'linux' else f'{slot}.qcow2')
        ready = runtime / f'{slot}.ready'
        hardware = runtime / f'{slot}.hardware.json'
        if kind == 'router':
            if not disk.exists() and not ready.exists():
                continue
            if not disk.is_file() or not ready.is_file():
                raise ArchiveError(f'{node["name"]}: не найден диск или маркер готовности CHR')
            metadata = (ready, hardware) if hardware.is_file() else (ready,)
        elif disk.is_file():
            metadata = ()
        else:
            continue
        disks.append((node['name'], kind, disk, metadata))
    return disks


def archive_signatures(disks):
    signatures = {}
    for _, _, disk, metadata in disks:
        for path in (disk, *metadata):
            info = path.stat()
            signatures[path] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return signatures


def estimate_archive_size(graph, runtime):
    deadline = time.monotonic() + 4
    disks = archive_disks(graph, runtime)
    before = archive_signatures(disks)
    # Allow for ZIP headers and the manifest. Disk estimates are for standalone copies before ZIP compression.
    size = len(json.dumps(graph, ensure_ascii=False).encode('utf-8')) + 640
    for _, _, disk, metadata in disks:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        output = subprocess.run(['qemu-img', 'measure', '-f', 'qcow2', '-O', 'qcow2', '--output=json', str(disk)],
                                check=True, capture_output=True, timeout=remaining).stdout
        measurement = json.loads(output)
        required = measurement.get('required') if isinstance(measurement, dict) else None
        if type(required) is not int or required < 0:
            return None
        size += required + sum(before[file][2] for file in metadata) + 128 * (1 + len(metadata))
    return size if before == archive_signatures(archive_disks(graph, runtime)) else None


def create_archive(destination, graph, runtime, name, *, progress=None):
    details = manifest(name, graph)
    disks = archive_disks(graph, runtime)
    before = archive_signatures(disks)
    if progress:
        progress(0, len(disks))
    with tempfile.TemporaryDirectory(dir=runtime.parent, prefix='.archive-') as scratch:
        disk_copy = Path(scratch) / 'disk.qcow2'
        with ZipFile(destination, 'w', compression=ZIP_DEFLATED, compresslevel=3) as archive:
            archive.writestr('manifest.json', json.dumps(details, ensure_ascii=False))
            archive.writestr('topology.json', json.dumps(graph, ensure_ascii=False))
            for index, (label, kind, disk, metadata) in enumerate(disks, 1):
                try:
                    subprocess.run(['qemu-img', 'convert', '-f', 'qcow2', '-O', 'qcow2', str(disk), str(disk_copy)],
                                   check=True, timeout=180 if kind == 'linux' else 90,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                except subprocess.TimeoutExpired as exc:
                    raise ArchiveError(f'{label}: истекло время копирования диска') from exc
                except subprocess.CalledProcessError as exc:
                    raise ArchiveError(f'{label}: не удалось скопировать диск для архива') from exc
                archive.write(disk_copy, f'run/{disk.name}')
                disk_copy.unlink()
                for file in metadata:
                    archive.write(file, f'run/{file.name}')
                if progress:
                    progress(index, len(disks))
            if sum(entry.file_size for entry in archive.infolist()) > MAX_ARCHIVE:
                raise ArchiveError(f'Конфигурация превышает допустимый размер архива {MAX_ARCHIVE // 1024**3} ГиБ')
        if before != archive_signatures(archive_disks(graph, runtime)):
            raise ArchiveError('Диски проекта изменились во время архивации. Сохраните конфигурацию заново.')
    return details


def validate_disk(path, label, maximum, minimum=1):
    with path.open('rb') as source:
        header = source.read(104)
    if len(header) != 104:
        raise ArchiveError(f'Некорректный диск {label} в архиве')
    magic, version, backing, length, bits, capacity, encryption = struct.unpack_from('>4sIQIIQI', header)
    incompatible, = struct.unpack_from('>Q', header, 72)
    supported_capacity = minimum <= capacity <= maximum and capacity % 512 == 0
    if (magic != b'QFI\xfb' or version != 3 or backing or length or not 9 <= bits <= 21
            or not supported_capacity or encryption or incompatible):
        raise ArchiveError(f'В архиве нужен автономный диск {label} без внешних зависимостей')
    subprocess.run(['qemu-img', 'check', '-q', '-f', 'qcow2', str(path)], check=True, timeout=120,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def stage_archive(file, workspace, validate_graph):
    runtime = workspace / 'run'
    runtime.mkdir(mode=0o700)
    try:
        with ZipFile(file) as archive:
            entries = archive.infolist()
            names = set(archive.namelist())
            if (len(entries) != len(names) or len(entries) > 194 or sum(e.file_size for e in entries) > MAX_ARCHIVE
                    or any(e.flag_bits & 1 or e.is_dir() for e in entries)):
                raise ArchiveError('Архив содержит недопустимые или слишком большие записи')
            details = describe(archive)
            graph = validate_graph(read_json(archive, 'topology.json', MAX_GRAPH))
            router_ids = {node['id'] for node in graph['nodes'] if node.get('kind', 'router') == 'router'}
            linux_ids = {node['id'] for node in graph['nodes'] if node.get('kind') == 'linux'}
            if linux_ids and details['version'] != 3:
                raise ArchiveError('Для Linux-ПК нужен архив стенда версии 3')
            disks, ready, hardware = set(), set(), set()
            allowed = {'manifest.json', 'topology.json'}
            for slot in router_ids:
                allowed.update(f'run/{slot}.{ext}' for ext in ('qcow2', 'ready', 'hardware.json'))
            allowed.update(f'run/{slot}.linux.qcow2' for slot in linux_ids)
            if not names <= allowed:
                raise ArchiveError('Архив содержит неизвестные файлы или устройства')
            for entry in entries:
                if not entry.filename.startswith('run/'):
                    continue
                filename = Path(entry.filename).name
                slot, extension = filename.split('.', 1)
                target = runtime / filename
                if extension in ('qcow2', 'linux.qcow2'):
                    linux = extension == 'linux.qcow2'
                    limit, label = (MAX_LINUX_DISK, 'Linux-ПК') if linux else (MAX_DISK, 'CHR')
                    if not 0 < entry.file_size <= limit:
                        raise ArchiveError(f'Размер диска {label} превышает допустимый')
                    with archive.open(entry) as source, target.open('wb') as destination:
                        shutil.copyfileobj(source, destination)
                    if linux:
                        validate_disk(target, label, LINUX_DISK_CAPACITY)
                    else:
                        if details['version'] == 1:
                            validate_disk(target, label, DISK_CAPACITY, DISK_CAPACITY)
                        else:
                            validate_disk(target, label, MAX_IMAGE)
                        disks.add(slot)
                elif extension == 'ready':
                    if entry.file_size > 32:
                        raise ArchiveError('Некорректный маркер готовности CHR')
                    token = archive.read(entry)
                    if not re.fullmatch(rb'[0-9a-f]{24}\n?', token):
                        raise ArchiveError('Некорректный маркер готовности CHR')
                    target.write_bytes(token)
                    ready.add(slot)
                else:
                    data = read_json(archive, entry.filename, 4096)
                    if (not isinstance(data, dict) or set(data) not in (
                            {'ports', 'management'}, {'ports', 'management', 'remote_key'})
                            or not isinstance(data['ports'], list) or not 1 <= len(data['ports']) <= MAX_CHR_PORTS
                            or any(type(port) is not int or not 1 <= port <= MAX_CHR_PORTS for port in data['ports'])
                            or len(set(data['ports'])) != len(data['ports'])
                            or type(data['management']) is not int or not 2 <= data['management'] <= MAX_CHR_PORTS + 1
                            or ('remote_key' in data and (not isinstance(data['remote_key'], str)
                                                         or not re.fullmatch(r'[0-9a-f]{64}', data['remote_key'])))):
                        raise ArchiveError('Некорректные данные портов CHR')
                    target.write_text(json.dumps(data), encoding='utf-8')
                    hardware.add(slot)
            if disks != ready or not hardware <= disks:
                raise ArchiveError('В архиве не хватает файлов состояния CHR')
    except ArchiveError:
        raise
    except (BadZipFile, KeyError, ValueError, UnicodeError, RuntimeError, subprocess.SubprocessError) as exc:
        raise ArchiveError('Не удалось прочитать или проверить архив стенда') from exc
    return graph


def sync_directory(path):
    """Persist directory entries at the boundaries of the restore transaction."""
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def recover_restore(state):
    transaction = state / RESTORE
    if not transaction.exists():
        return
    if not (transaction / 'complete').is_file():
        for name in ('topology.json', 'run', *PROJECT_BACKUPS):
            original = transaction / ('previous-' + name)
            current = state / name
            if original.exists():
                if current.exists():
                    current.rename(transaction / ('replaced-' + name))
                original.rename(current)
    sync_directory(state)
    # Remove the recovery marker and its contents from the active namespace
    # together: interruption during recursive cleanup must not trigger rollback.
    retired = state / ('.retired-restore-' + secrets.token_hex(8))
    transaction.rename(retired)
    sync_directory(state)
    shutil.rmtree(retired)
