"""Connect QEMU's Ethernet ports and forward browser traffic to WebFig."""

import asyncio
from collections import OrderedDict, deque
from dataclasses import dataclass, field
import fcntl
from io import BytesIO
import ipaddress
import json
import os
from pathlib import Path
import re
import random
import secrets
import selectors
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit


PC_NETWORK = {'mode': 'dhcp'}
PCAP_HEADER = struct.pack('<IHHIIII', 0xA1B2C3D4, 2, 4, 0, 0, 65536, 1)
PCAP_RECORD = struct.Struct('<IIII')
PCAP_LIMIT = 16 * 1024**2
PCAP_TOTAL_LIMIT = 64 * 1024**2
PCAP_FILTER_PROTOCOLS = ('any', 'arp', 'ipv4', 'ipv6', 'icmp', 'icmpv6', 'tcp', 'udp')
NAT_MODES = ('internet', 'unrestricted')
NAT_DEFAULT = {'mode': 'internet', 'interface': ''}
LINK_DEFAULT = {'delayMs': 0, 'jitterMs': 0, 'lossPercent': 0}


def link_profile(value):
    if not isinstance(value, dict) or set(value) != set(LINK_DEFAULT):
        raise ValueError('Укажите задержку, джиттер и потери')
    delay, jitter, loss = (value[key] for key in LINK_DEFAULT)
    if (type(delay) is not int or not 0 <= delay <= 3000 or type(jitter) is not int or not 0 <= jitter <= 3000
            or type(loss) not in (int, float) or not 0 <= loss <= 100):
        raise ValueError('Задержка и джиттер должны быть 0–3000 мс, потери — 0–100%')
    return dict(value)
NAT_RESOLVER = '169.254.77.53'
NAT_PUBLIC_DNS = ipaddress.IPv4Address('1.1.1.1')
NAT_INTERFACE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,14}')
PC_HELP = """ip                  показать IPv4-адрес и маршруты
dhcp                запросить адрес заново в режиме DHCP
ping HOST           отправить четыре ICMP-запроса
traceroute HOST     показать маршрут (IPv4)
port HOST PORT      проверить один TCP-порт
curl URL            показать заголовки и содержимое HTTP/HTTPS (до 32 КиБ)
help                показать команды"""


class TestPc:
    """Run a single Ethernet endpoint in its own unprivileged network namespace."""

    def __init__(self, port, mac, network, log):
        self.lock = threading.Lock()
        self.process = None
        self.control, worker = socket.socketpair()
        self.control.settimeout(18)
        self.reader = self.control.makefile('rb')
        self.files = tempfile.TemporaryDirectory(prefix='ml-pc-net-')
        try:
            with worker, socket.create_connection(('127.0.0.1', port), timeout=3) as wire:
                wire.setblocking(True)
                self.process = subprocess.Popen(
                    ['/usr/bin/unshare', '--user', '--map-root-user', '--net', '--mount',
                     '--propagation', 'private', '--', sys.executable, str(Path(__file__).resolve()),
                     str(wire.fileno()), str(worker.fileno()), mac, json.dumps(network), self.files.name],
                    pass_fds=(wire.fileno(), worker.fileno()), start_new_session=True,
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                )
        except Exception:
            self.close()
            raise

    def wait_ready(self):
        reply = self.reader.readline(65536)
        if not reply or not json.loads(reply).get('ready'):
            raise RuntimeError('Не удалось запустить сетевой интерфейс ПК. Проверьте журнал run/.')

    def execute(self, command):
        if not self.lock.acquire(blocking=False):
            raise ValueError('Дождитесь завершения команды на этом ПК.')
        try:
            self.control.sendall(json.dumps(command).encode() + b'\n')
            reply = self.reader.readline(262144)
            if not reply:
                raise RuntimeError('Терминал ПК отключён.')
            return json.loads(reply)
        finally:
            self.lock.release()

    def close(self):
        try:
            self.control.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.control.close()
        if self.process and self.process.poll() is None:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
                self.process.wait(timeout=2)
            except ProcessLookupError:
                pass
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait()
        self.reader.close()
        self.files.cleanup()


def forward_pc_frames(tap, wire, control):
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(tap, selectors.EVENT_READ)
            selector.register(wire, selectors.EVENT_READ)
            while True:
                for key, _ in selector.select():
                    if key.fileobj == tap:
                        frame = os.read(tap, 65536)
                        wire.sendall(struct.pack('!I', len(frame)) + frame)
                    else:
                        header = wire.recv(4, socket.MSG_WAITALL)
                        if len(header) != 4:
                            return
                        size, = struct.unpack('!I', header)
                        if not 14 <= size <= 65536:
                            return
                        frame = wire.recv(size, socket.MSG_WAITALL)
                        if len(frame) != size:
                            return
                        os.write(tap, frame)
    except OSError:
        pass
    finally:
        try:
            control.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def pc_ip(*arguments):
    return subprocess.check_output(['/usr/bin/ip', *arguments], stderr=subprocess.STDOUT,
                                   text=True, timeout=3)


def apply_pc_network(settings, dns):
    pc_ip('-4', 'address', 'flush', 'dev', 'eth0')
    if settings.get('address'):
        pc_ip('address', 'add', settings['address'], 'dev', 'eth0')
    if settings.get('gateway'):
        pc_ip('route', 'replace', 'default', 'via', settings['gateway'], 'dev', 'eth0')
    dns.seek(0)
    dns.truncate()
    dns.write('options timeout:1 attempts:2\n')
    if settings.get('dns'):
        dns.write(f'nameserver {settings["dns"]}\n')
    dns.flush()


def dhcp_options(packet):
    options = {}
    offset = 240
    while offset < len(packet):
        option = packet[offset]
        offset += 1
        if option == 255:
            break
        if option == 0:
            continue
        if offset == len(packet):
            break
        size = packet[offset]
        offset += 1
        if offset + size > len(packet):
            break
        options[option] = packet[offset:offset + size]
        offset += size
    return options


def dhcp_exchange(client, inbound, header, mac, options, expected, deadline):
    message = header + options + b'\xff'
    while time.monotonic() < deadline:
        client.sendto(message.ljust(300, b'\0'), ('255.255.255.255', 67))
        window = min(deadline, time.monotonic() + 1)
        while time.monotonic() < window:
            inbound.settimeout(max(0.01, window - time.monotonic()))
            try:
                ip = inbound.recv(4096)
            except TimeoutError:
                break
            offset = (ip[0] & 15) * 4 if ip else 0
            if (offset < 20 or len(ip) < offset + 8 or ip[0] >> 4 != 4 or ip[9] != 17
                    or ip[6:8] not in (b'\x00\x00', b'\x40\x00')
                    or ip[offset:offset + 4] != b'\x00\x43\x00\x44'):
                continue
            packet = ip[offset + 8:]
            if (len(packet) < 241 or packet[:3] != b'\x02\x01\x06'
                    or packet[4:8] != header[4:8] or packet[28:34] != mac
                    or packet[236:240] != b'\x63\x82\x53\x63'):
                continue
            reply = dhcp_options(packet)
            if reply.get(53) == bytes([expected]):
                return packet[16:20], reply
            if expected == 5 and reply.get(53) == b'\x06':
                raise ValueError('Сервер DHCP отклонил запрос адреса.')
    raise ValueError('DHCP не ответил. Проверьте кабель и наличие DHCP-сервера.')


def acquire_pc_lease(mac, dns):
    header = struct.pack('!BBBB4sHH16x6s202x4s', 1, 1, 6, 0, secrets.token_bytes(4),
                         0, 0x8000, mac, b'\x63\x82\x53\x63')
    requested = b'\x37\x03\x01\x03\x06'
    deadline = time.monotonic() + 5
    with (socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client,
          socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0800)) as inbound):
        # DHCP replies may arrive before eth0 has an IPv4 address.
        inbound.bind(('eth0', 0x0800))
        client.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        client.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b'eth0\0')
        client.bind(('0.0.0.0', 68))
        address, offer = dhcp_exchange(client, inbound, header, mac, b'\x35\x01\x01' + requested, 2, deadline)
        server = offer.get(54, b'')
        if len(server) != 4:
            raise ValueError('Сервер DHCP не указал свой адрес.')
        address, reply = dhcp_exchange(client, inbound, header, mac,
                                       b'\x35\x01\x03\x32\x04' + address + b'\x36\x04' + server + requested,
                                       5, deadline)
    mask = socket.inet_ntoa(reply.get(1, b'\xff\xff\xff\x00')[:4])
    settings = {'address': str(ipaddress.IPv4Interface(f'{socket.inet_ntoa(address)}/{mask}'))}
    for key, option in (('gateway', 3), ('dns', 6)):
        if len(reply.get(option, b'')) >= 4:
            settings[key] = socket.inet_ntoa(reply[option][:4])
    apply_pc_network(settings, dns)
    return f'IPv4 по DHCP: {settings["address"]}'


def pc_command(command, network, mac, dns):
    parts = command.split()
    if not parts or parts == ['help']:
        return PC_HELP
    if parts == ['ip']:
        addresses = pc_ip('-br', '-4', 'address', 'show', 'dev', 'eth0')
        return (addresses or 'eth0: IPv4 не назначен\n') + pc_ip('-4', 'route', 'show')
    if parts == ['dhcp']:
        if network['mode'] != 'dhcp':
            raise ValueError('Выберите режим DHCP в настройках ПК.')
        return acquire_pc_lease(mac, dns)
    action, *arguments = parts
    if action in ('ping', 'traceroute', 'port'):
        count = 2 if action == 'port' else 1
        if len(arguments) != count or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,253}', arguments[0]):
            raise ValueError(f'Используйте {action} HOST' + (' PORT' if action == 'port' else ''))
        host = arguments[0]
        if action == 'port':
            if not re.fullmatch(r'[0-9]{1,5}', arguments[1]) or not 1 <= int(arguments[1]) <= 65535:
                raise ValueError('Укажите TCP-порт от 1 до 65535.')
            with socket.create_connection((host, int(arguments[1])), timeout=3):
                return f'TCP {host}:{arguments[1]} — соединение установлено.'
        argv = (['/usr/bin/ping', '-4', '-n', '-c', '4', '-w', '6'] if action == 'ping' else
                ['/usr/bin/traceroute', '-4', '-I', '-n', '-m', '18', '-q', '1', '-w', '0.6'])
        argv += ['--', host]
    elif action == 'curl':
        if len(arguments) != 1:
            raise ValueError('Используйте curl http(s)://HOST/ПУТЬ')
        url = urlsplit(arguments[0])
        if url.scheme not in ('http', 'https') or not url.hostname or url.username is not None:
            raise ValueError('Укажите HTTP/HTTPS URL без учётных данных.')
        argv = ['/usr/bin/curl', '-q', '--ipv4', '--proto', '=http,https', '--globoff',
                '--noproxy', '*', '--silent', '--show-error', '--include', '--max-time', '8',
                '--max-filesize', '32768', '--', arguments[0]]
    else:
        raise ValueError('Неизвестная команда. Введите help.')
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=13,
                            env={'PATH': '/usr/bin', 'LANG': 'C.UTF-8'})
    output = result.stdout[:32768].decode('utf-8', 'replace')
    return output + (f'\nКод завершения: {result.returncode}' if result.returncode else '')


def run_pc(wire_fd, control_fd, mac_address, settings, files):
    mac = bytes.fromhex(mac_address.replace(':', ''))
    directory = Path(files)
    nss = directory / 'nsswitch.conf'
    nss.write_text(re.sub(r'^hosts:.*$', 'hosts: files dns', Path('/etc/nsswitch.conf').read_text(), flags=re.M))
    with (socket.socket(fileno=wire_fd) as wire, socket.socket(fileno=control_fd) as control,
          control.makefile('rb') as reader, (directory / 'resolv.conf').open('w+') as dns,
          open('/dev/net/tun', 'r+b', buffering=0) as tap):
        fcntl.ioctl(tap, 0x400454ca, struct.pack('16sH22x', b'eth0', 0x0002 | 0x1000))
        for path in (nss, directory / 'resolv.conf'):
            subprocess.run(['/usr/bin/mount', '--bind', str(path), f'/etc/{path.name}'], check=True, timeout=3)
        pc_ip('link', 'set', 'dev', 'eth0', 'address', mac_address, 'up')
        pc_ip('link', 'set', 'dev', 'lo', 'up')
        threading.Thread(target=forward_pc_frames, args=(tap.fileno(), wire, control), daemon=True).start()
        if settings['mode'] == 'static':
            apply_pc_network(settings, dns)
        else:
            try:
                acquire_pc_lease(mac, dns)
            except (OSError, ValueError, subprocess.SubprocessError):
                pass  # The user can retry after connecting a DHCP server.
        control.sendall(b'{"ready":true}\n')
        while line := reader.readline(4096):
            try:
                output = pc_command(json.loads(line), settings, mac, dns)
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                output = f'Ошибка: {exc}'
            control.sendall(json.dumps({'output': output}, ensure_ascii=False).encode() + b'\n')


class PcapFilter:
    def __init__(self, values):
        error = 'Укажите протокол, IP-адреса или подсети, VLAN и порты в допустимом диапазоне'
        if not isinstance(values, dict) or values.keys() - {
                'protocol', 'vlan', 'source', 'destination', 'port', 'sourcePort', 'destinationPort'}:
            raise ValueError(error)
        self.protocol = values.get('protocol', 'any')
        self.vlan = values.get('vlan')
        self.ports = {key: values[key] for key in ('port', 'sourcePort', 'destinationPort') if key in values}
        if (self.protocol not in PCAP_FILTER_PROTOCOLS
                or 'vlan' in values and (type(self.vlan) is not int or not 1 <= self.vlan <= 4094)
                or any(type(port) is not int or not 1 <= port <= 65535 for port in self.ports.values())
                or self.ports and self.protocol not in ('any', 'ipv4', 'ipv6', 'tcp', 'udp')):
            raise ValueError(error)
        self.networks = {}
        for key in ('source', 'destination'):
            if key not in values:
                continue
            value = values[key]
            if not isinstance(value, str) or not value or len(value) > 49 or '%' in value:
                raise ValueError(error)
            self.networks[key] = ipaddress.ip_network(value, strict=False)
        families = {network.version for network in self.networks.values()}
        if (len(families) > 1 or self.networks and self.protocol == 'arp'
                or families == {4} and self.protocol in ('ipv6', 'icmpv6')
                or families == {6} and self.protocol in ('ipv4', 'icmp')):
            raise ValueError(error)

    def description(self):
        return {'protocol': self.protocol, **({'vlan': self.vlan} if self.vlan is not None else {}),
                **{key: str(network) for key, network in self.networks.items()}, **self.ports}

    def matches(self, frame):
        if len(frame) < 14:
            return False
        ethertype = int.from_bytes(frame[12:14], 'big')
        offset, tags = 14, []
        while ethertype in (0x8100, 0x88A8):
            if len(frame) < offset + 4 or len(tags) == 4:
                return False
            tags.append(int.from_bytes(frame[offset:offset+2], 'big') & 0x0fff)
            ethertype = int.from_bytes(frame[offset+2:offset+4], 'big')
            offset += 4
        if self.vlan is not None and self.vlan not in tags:
            return False
        if self.protocol == 'any' and not (self.networks or self.ports):
            return True
        if self.protocol == 'arp':
            return ethertype == 0x0806
        if ethertype == 0x0800 and self.protocol not in ('ipv6', 'icmpv6'):
            return self.match_ipv4(frame[offset:])
        if ethertype == 0x86DD and self.protocol not in ('ipv4', 'icmp'):
            return self.match_ipv6(frame[offset:])
        return False

    def match_addresses(self, source, destination):
        return all(ipaddress.ip_address(bytes(address)) in self.networks[key]
                   for key, address in (('source', source), ('destination', destination)) if key in self.networks)

    def match_ipv4(self, packet):
        if len(packet) < 20 or packet[0] >> 4 != 4:
            return False
        offset = (packet[0] & 15) * 4
        size = int.from_bytes(packet[2:4], 'big')
        if not 20 <= offset <= size <= len(packet) or not self.match_addresses(packet[12:16], packet[16:20]):
            return False
        first_fragment = not int.from_bytes(packet[6:8], 'big') & 0x1fff
        return self.match_transport(packet[9], packet[offset:size], first_fragment)

    def match_ipv6(self, packet):
        if len(packet) < 40 or packet[0] >> 4 != 6:
            return False
        size = 40 + int.from_bytes(packet[4:6], 'big')
        if size > len(packet) or not self.match_addresses(packet[8:24], packet[24:40]):
            return False
        if self.protocol in ('any', 'ipv6') and not self.ports:
            return True
        protocol, offset = packet[6], 40
        extensions = (0, 43, 44, 51, 60)
        for _ in range(8):
            if protocol not in extensions:
                return self.match_transport(protocol, packet[offset:size], True)
            if offset + 2 > size:
                return False
            following = packet[offset]
            if protocol == 44:
                if offset + 8 > size:
                    return False
                if int.from_bytes(packet[offset+2:offset+4], 'big') & 0xfff8:
                    return self.match_transport(following, (), False)
                offset += 8
            else:
                offset += (packet[offset+1] + 2) * 4 if protocol == 51 else (packet[offset+1] + 1) * 8
            if offset > size:
                return False
            protocol = following
        return protocol not in extensions and self.match_transport(protocol, packet[offset:size], True)

    def match_transport(self, protocol, payload, first_fragment):
        preferred = {'icmp': 1, 'icmpv6': 58, 'tcp': 6, 'udp': 17}
        if self.protocol in preferred and protocol != preferred[self.protocol]:
            return False
        if not self.ports:
            return True
        if protocol not in (6, 17) or not first_fragment or len(payload) < 4:
            return False
        source = int.from_bytes(payload[:2], 'big')
        destination = int.from_bytes(payload[2:4], 'big')
        return ('port' not in self.ports or self.ports['port'] in (source, destination)) and (
            self.ports.get('sourcePort', source) == source and self.ports.get('destinationPort', destination) == destination)


def filter_pcap(data, frame_filter, *, export):
    if not data.startswith(PCAP_HEADER):
        raise ValueError('Некорректный заголовок захвата PCAP')
    offset, frames, size = len(PCAP_HEADER), 0, len(PCAP_HEADER)
    selected = BytesIO(PCAP_HEADER) if export else None
    if selected is not None:
        selected.seek(0, os.SEEK_END)
    view = memoryview(data)
    while offset < len(data):
        start = offset + PCAP_RECORD.size
        if start > len(data):
            raise ValueError('Некорректная запись захвата PCAP')
        _, _, captured, original = PCAP_RECORD.unpack_from(view, offset)
        end = start + captured
        if not 14 <= captured <= min(original, 65536) or end > len(data):
            raise ValueError('Некорректный размер кадра PCAP')
        if frame_filter.matches(view[start:end]):
            frames += 1
            size += end - offset
            if selected is not None:
                selected.write(view[offset:end])
        offset = end
    return frames, size, selected.getvalue() if selected is not None else None


@dataclass
class CableCapture:
    recording: bool = True
    frames: int = 0
    limited: bool = False
    data: BytesIO = field(default_factory=lambda: BytesIO(PCAP_HEADER))
    generation: str = field(default_factory=lambda: secrets.token_hex(12))

    def __post_init__(self):
        self.data.seek(0, os.SEEK_END)

    def status(self):
        return {'recording': self.recording, 'frames': self.frames, 'limited': self.limited}


def nat_settings(value):
    if not isinstance(value, dict) or set(value) != NAT_DEFAULT.keys():
        raise ValueError('Некорректные параметры NAT')
    interface = value['interface']
    if (value['mode'] not in NAT_MODES or not isinstance(interface, str)
            or interface and not NAT_INTERFACE.fullmatch(interface) or interface == 'lo'):
        raise ValueError('Некорректные параметры NAT')
    return {'mode': value['mode'], 'interface': interface}


def ip_json(*args):
    return json.loads(subprocess.check_output(['ip', '-j', '-4', *args], timeout=3))


def nat_interfaces():
    interfaces = []
    for link in ip_json('address', 'show', 'up', 'scope', 'global'):
        name = link.get('ifname', '')
        addresses = [item['local'] for item in link.get('addr_info', ()) if 'local' in item]
        if addresses and name != 'lo' and NAT_INTERFACE.fullmatch(name):
            interfaces.append({'name': name, 'addresses': addresses})
    return interfaces


def restricted_nat_ranges():
    subnets = set()
    for route in ip_json('route', 'show', 'table', 'all'):
        destination = route.get('dst', 'default')
        if destination != 'default':
            prefix = ipaddress.IPv4Network(destination, strict=False)
            if prefix.prefixlen > 1:
                subnets.add(prefix)
    for raw in os.environ.get('LAB_NAT_BLOCKED_PREFIXES', '').split():
        subnets.add(ipaddress.IPv4Network(raw))
    return tuple(subnets)


def nat_route_snapshot():
    return restricted_nat_ranges(), {entry['name'] for entry in nat_interfaces()}


def nat_frame_allowed(frame, slot, blocked):
    # NAT handles untagged IPv4, plus ARP needed for the virtual gateway.
    if frame[12:14] == b'\x08\x06':
        return len(frame) >= 42 and frame[14:20] == b'\x00\x01\x08\x00\x06\x04'
    if frame[12:14] != b'\x08\x00' or len(frame) < 34 or frame[14] != 0x45:
        return False
    packet = frame[14:]
    length = int.from_bytes(packet[2:4], 'big')
    if not 20 <= length <= len(packet):
        return False
    source = packet[12:16]
    target = packet[16:20]
    network = bytes((10, 78, slot))
    unfragmented = not int.from_bytes(packet[6:8], 'big') & 0x3fff
    if unfragmented and length >= 28:
        if (packet[9] == 17 and target in (network + b'\x02', b'\xff\xff\xff\xff')
                and packet[20:24] == b'\x00\x44\x00\x43'):
            return True
        if (source[:3] == network and target == network + b'\x03'
                and packet[9] in (6, 17) and packet[22:24] == b'\x00\x35'
                and blocked is not None and all(NAT_PUBLIC_DNS not in subnet for subnet in blocked)):
            return True
    if blocked is None or source[:3] != network:
        return False
    address = ipaddress.IPv4Address(target)
    return (address.is_global and not address.is_multicast and not address.is_reserved
            and all(address not in subnet for subnet in blocked))


@dataclass
class NatRun:
    config: dict
    path: Path
    interface: str = ''
    ifindex: int = 0
    process: asyncio.subprocess.Process | None = None
    error: str = ''

    @property
    def wire(self):
        return self.path.with_suffix('.nat')

    @property
    def resolver(self):
        return self.path.with_suffix('.nat-resolver')

    def interface_present(self):
        try:
            return self.ifindex == socket.if_nametoindex(self.interface)
        except OSError:
            return False


UPLINK_NAME = re.compile(r'labup[a-zA-Z0-9_-]{1,10}')


def uplink_interfaces():
    interfaces = {}
    for tap in Path('/sys/class/net').glob('labup*'):
        if not UPLINK_NAME.fullmatch(tap.name):
            continue
        try:
            owner = int((tap / 'owner').read_text())
            mode = int((tap / 'tun_flags').read_text(), 0)
            bridge = (tap / 'master').resolve(strict=True)
            if owner == os.getuid() and mode & 0x000f == 2 and (bridge / 'bridge').is_dir():
                interfaces[tap.name] = bridge.name
        except (OSError, ValueError):
            continue
    return interfaces


class Uplink:
    def __init__(self, fabric, endpoint, name):
        self.fabric, self.endpoint, self.name = fabric, endpoint, name
        self.fd = os.open('/dev/net/tun', os.O_NONBLOCK | os.O_RDWR | os.O_CLOEXEC)
        try:
            fcntl.ioctl(self.fd, 0x400454ca, struct.pack('16sH', name.encode(), 0x1002))
            fabric.loop.add_reader(self.fd, self.receive)
        except OSError:
            os.close(self.fd)
            raise

    def receive(self):
        try:
            frame = os.read(self.fd, 65536)
            if len(frame) >= 14:
                self.fabric.forward(self.endpoint, struct.pack('!I', len(frame)), frame)
        except BlockingIOError:
            return
        except OSError:
            self.close()

    def writelines(self, parts):
        try:
            os.write(self.fd, parts[-1])
        except BlockingIOError:
            return
        except OSError:
            self.close()

    def is_closing(self):
        return self.fd is None

    def close(self):
        if self.fd is not None:
            self.fabric.loop.remove_reader(self.fd)
            self.fabric.streams.pop(self.endpoint, None)
            os.close(self.fd)
            self.fd = None


class Fabric:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.listeners = {}
        self.streams = {}
        self.uplinks = {}
        self.uplink_status = {}
        self.domains = {}
        self.captures = {}
        self.capture_size = 0
        self.wire_tree = {}
        self.wire_edges = {}
        self.wire_profiles = {}
        self.wire_profile_paths = OrderedDict()
        self.delayed_frames = {}
        self.delayed_bytes = 0
        self.capture_routes = {}
        self.learned = OrderedDict()
        self.nat = {}
        self.nat_blocked = None
        self.nat_available = set()
        self.nat_route_socket = None
        self.nat_route_task = None
        self.nat_route_generation = 0
        self.web_servers = {}
        self.web_clients = {}

    def call(self, operation):
        return asyncio.run_coroutine_threadsafe(operation, self.loop).result(timeout=10)

    async def patch(self, links, switches, clouds, retain_captures=False, uplinks=None):
        # A chain of software switches is one Ethernet domain. Collapsing it
        # also prevents a redundant virtual cable from circulating frames.
        components = {}
        # Keep the loop-free cable paths for attributing frames to a capture.
        tree = {}
        edges = {}
        profiles = {}

        def join(first, second):
            left = components.get(first, {first})
            right = components.get(second, {second})
            if left is right:
                return False
            connected = left | right
            for endpoint in connected:
                components[endpoint] = connected
            return True

        for link in links:
            if not link.get('enabled', True):
                continue
            first, second = (tuple(end) if end[0] not in switches else (end[0], 0)
                             for end in (link['a'], link['b']))
            if join(first, second):
                tree.setdefault(first, set()).add(second)
                tree.setdefault(second, set()).add(first)
                edges[link['id']] = (first, second)
                if link.get('profile') and any(link['profile'].values()):
                    profiles[frozenset((first, second))] = link['profile']
        uplinks = uplinks or {}
        available = uplink_interfaces() if uplinks else {}
        domain_counts, bridge_counts = {}, {}
        for slot, name in uplinks.items():
            domain = frozenset(components.get((slot, 0), {(slot, 0)}))
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
            bridge = available.get(name)
            bridge_counts[bridge] = bridge_counts.get(bridge, 0) + 1
        valid = {}
        self.uplink_status = {}
        for slot, name in uplinks.items():
            domain = frozenset(components.get((slot, 0), {(slot, 0)}))
            bridge = available.get(name)
            if bridge is None:
                self.uplink_status[slot] = 'unavailable'
            elif domain_counts[domain] > 1 or bridge_counts[bridge] > 1:
                self.uplink_status[slot] = 'conflict'
            else:
                valid[slot] = name
        for slot, uplink in list(self.uplinks.items()):
            if valid.get(slot) != uplink.name or uplink.is_closing():
                uplink.close()
                del self.uplinks[slot]
        for slot, name in valid.items():
            endpoint = (-slot, 1)
            if slot not in self.uplinks:
                try:
                    self.uplinks[slot] = self.streams[endpoint] = Uplink(self, endpoint, name)
                except OSError:
                    self.uplink_status[slot] = 'unavailable'
                    continue
            join((slot, 0), endpoint)
            tree.setdefault((slot, 0), set()).add(endpoint)
            tree[endpoint] = {(slot, 0)}
            self.uplink_status[slot] = 'connected'
        self.domains = {}
        for endpoint, members in components.items():
            if endpoint not in self.domains and endpoint[0] not in switches:
                domain = frozenset(member for member in members if member[0] not in switches)
                self.domains.update(dict.fromkeys(domain, domain))
        self.learned.clear()
        self.wire_tree, self.wire_edges = tree, edges
        self.wire_profiles = profiles
        self.wire_profile_paths.clear()
        for handle in self.delayed_frames:
            handle.cancel()
        self.delayed_frames.clear()
        self.delayed_bytes = 0
        if not retain_captures:
            for identifier in self.captures.keys() - {link['id'] for link in links}:
                self.remove_capture(identifier)
        self.update_capture_routes()

        if clouds and self.nat_route_socket is None:
            await self.watch_nat_routes()
        retired = self.nat.keys() - clouds.keys()
        retired.update(slot for slot, run in self.nat.items() if slot in clouds and (
            run.config != clouds[slot][1] or run.process is None or run.process.returncode is not None))
        await asyncio.gather(*(self.close_nat(slot) for slot in retired))
        await asyncio.gather(*(self.open_nat(slot, clouds[slot]) for slot in clouds.keys() - self.nat.keys()))

    def update_capture_routes(self):
        routes = {}
        for identifier, capture in self.captures.items():
            if not capture.recording or identifier not in self.wire_edges:
                continue
            first, second = self.wire_edges[identifier]
            side = {first}
            pending = [first]
            while pending:
                for neighbor in self.wire_tree[pending.pop()] - side - {second}:
                    side.add(neighbor)
                    pending.append(neighbor)
            endpoint = next((end for end in side if end in self.domains), None)
            if endpoint is not None:
                domain = self.domains[endpoint]
                local = domain & side
                remote = domain - local
                if remote:
                    routes.setdefault(domain, []).append((capture, local, remote))
        self.capture_routes = routes

    def remove_capture(self, identifier):
        capture = self.captures.pop(identifier)
        self.capture_size -= capture.data.tell()
        capture.data.close()

    async def clear_captures(self):
        for identifier in list(self.captures):
            self.remove_capture(identifier)
        self.capture_routes.clear()

    async def capture_control(self, identifier, action):
        capture = self.captures.get(identifier)
        if action == 'start':
            if capture and capture.recording:
                return True
            if ((capture and capture.limited)
                    or self.capture_size + len(PCAP_HEADER) > PCAP_TOTAL_LIMIT):
                return False
            if capture:
                capture.recording = True
            else:
                self.captures[identifier] = CableCapture()
                self.capture_size += len(PCAP_HEADER)
        elif capture:
            if action == 'stop':
                capture.recording = False
            elif not capture.recording:
                self.remove_capture(identifier)
            else:
                return False
        self.update_capture_routes()
        return True

    async def capture_download(self, identifier):
        capture = self.captures.get(identifier)
        return capture.data.getvalue() if capture else None

    async def capture_snapshot(self, identifier):
        capture = self.captures.get(identifier)
        if capture:
            return capture.generation, capture.status(), capture.data.getvalue()
        return None

    async def capture_generation(self, identifier):
        capture = self.captures.get(identifier)
        return capture.generation if capture else None

    async def capture_status(self):
        return {key: capture.status() for key, capture in self.captures.items()}

    async def capture_inventory(self):
        return {key: capture.data.tell() for key, capture in self.captures.items()}

    def record_frame(self, routes, source, delivered, frame):
        seconds, nanos = divmod(time.time_ns(), 10**9)
        size = len(frame)
        header = PCAP_RECORD.pack(seconds, nanos // 1000, size, size)
        record_size = len(header) + size
        for capture, local, remote in routes:
            if not ((source in local and not delivered.isdisjoint(remote))
                    or (source in remote and not delivered.isdisjoint(local))):
                continue
            if (capture.data.tell() + record_size > PCAP_LIMIT
                    or self.capture_size + record_size > PCAP_TOTAL_LIMIT):
                capture.recording = False
                capture.limited = True
                continue
            capture.data.write(header)
            capture.data.write(frame)
            capture.frames += 1
            self.capture_size += record_size
        if any(capture.limited for capture, _, _ in routes):
            self.update_capture_routes()

    async def refresh_nat_routes(self):
        while True:
            generation = self.nat_route_generation
            try:
                blocked, available = await asyncio.to_thread(nat_route_snapshot)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                print(f'NAT routes: {exc}', flush=True)
                blocked, available = None, set()
            if generation == self.nat_route_generation:
                self.nat_blocked, self.nat_available = blocked, available
                return

    def nat_routes_changed(self):
        while True:
            try:
                self.nat_route_socket.recv(65536)
            except BlockingIOError:
                break
            except OSError:
                break  # Refresh from the current kernel table after a lost event.
        self.nat_blocked = None
        self.nat_available = set()
        self.nat_route_generation += 1
        if self.nat_route_task is None or self.nat_route_task.done():
            self.nat_route_task = self.loop.create_task(self.refresh_nat_routes())

    async def watch_nat_routes(self):
        watcher = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW | socket.SOCK_NONBLOCK, socket.NETLINK_ROUTE)
        try:
            # Link, IPv4 interface address and IPv4 route changes.
            watcher.bind((0, 0x01 | 0x10 | 0x40))
            self.loop.add_reader(watcher, self.nat_routes_changed)
        except OSError:
            watcher.close()
            return
        self.nat_route_socket = watcher
        self.nat_route_task = self.loop.create_task(self.refresh_nat_routes())
        await self.nat_route_task

    async def open_nat(self, slot, cloud):
        socket_path, config = cloud
        run = self.nat[slot] = NatRun(config, socket_path)
        if self.nat_route_socket is None:
            run.error = 'Не удалось следить за маршрутами для изоляции NAT'
            return
        try:
            interfaces = {item['name'] for item in await asyncio.to_thread(nat_interfaces)}
            interface = config['interface']
            if not interface:
                routes = await asyncio.to_thread(ip_json, 'route', 'get', str(NAT_PUBLIC_DNS))
                interface = routes[0].get('dev', '') if routes else ''
            if interface not in interfaces:
                run.error = 'Исходящий интерфейс NAT недоступен'
                return
            run.interface = interface
            run.ifindex = socket.if_nametoindex(interface)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as check:
                check.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, interface.encode('ascii') + b'\0')
            for path in (run.path, run.wire):
                path.unlink(missing_ok=True)
            run.resolver.write_text(f'nameserver {NAT_RESOLVER}\n', encoding='ascii')

            async def accept(reader, writer):
                await self.accept_port(reader, writer, (slot, 1))

            self.listeners[slot, 1] = await asyncio.start_unix_server(accept, str(run.wire))
            run.process = await asyncio.create_subprocess_exec(
                'pasta', '-q', '--config-net', '-4', '-a', '169.254.77.15', '-n', '24',
                '-g', '169.254.77.1', '--outbound-if4', interface, '--no-map-gw',
                '--dns-forward', NAT_RESOLVER, '--dns-host', str(NAT_PUBLIC_DNS),
                '-t', 'none', '-u', 'none', '-T', 'none', '-U', 'none', '--',
                'unshare', '--mount', '--propagation', 'private', '--',
                sys.executable, str(Path(__file__).resolve()), '--nat', str(slot),
                str(run.wire), str(run.path), str(run.resolver),
                start_new_session=True, stdout=asyncio.subprocess.DEVNULL,
            )
        except FileNotFoundError as exc:
            print(f'NAT {slot}: {exc}', flush=True)
            run.error = 'Для NAT требуется pasta из пакета passt'
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f'NAT {slot}: {exc}', flush=True)
            run.error = 'Не удалось запустить выход через NAT'
        if run.error:
            await self.close_ports(slot)
            run.wire.unlink(missing_ok=True)
            run.resolver.unlink(missing_ok=True)

    async def close_nat(self, slot):
        run = self.nat.pop(slot)
        await self.close_ports(slot)
        process = run.process
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(process.wait(), 2)
            except TimeoutError:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await process.wait()
        for path in (run.path, run.wire, run.resolver):
            path.unlink(missing_ok=True)

    async def nat_status(self):
        result = {}
        for slot, run in self.nat.items():
            error = run.error
            if not error and (not run.process or run.process.returncode is not None):
                error = 'Не удалось запустить выход через NAT'
            if not error and run.config['mode'] == 'internet' and self.nat_blocked is None:
                error = 'Изоляция NAT ожидает таблицу маршрутов'
            if not error and (run.interface not in self.nat_available or not run.interface_present()):
                error = 'Исходящий интерфейс NAT недоступен'
            status = 'error' if error else 'running' if (slot, 1) in self.streams else 'starting'
            result[slot] = {'status': status, 'natInterface': run.interface, **({'error': error} if error else {})}
        return result

    def path_profiles(self, source, destination):
        key = (source, destination)
        if key in self.wire_profile_paths:
            self.wire_profile_paths.move_to_end(key)
            return self.wire_profile_paths[key]
        pending = deque([(source, None, ())])
        while pending:
            node, previous, profiles = pending.popleft()
            if node == destination:
                self.wire_profile_paths[key] = profiles
                if len(self.wire_profile_paths) > 8192:
                    self.wire_profile_paths.popitem(last=False)
                return profiles
            for other in self.wire_tree.get(node, ()):
                if other != previous:
                    profile = self.wire_profiles.get(frozenset((node, other)))
                    pending.append((other, node, (*profiles, profile) if profile else profiles))
        return ()

    def delay_frame(self, seconds, source, destination, peer, header, frame):
        if len(self.delayed_frames) >= 4096 or self.delayed_bytes + len(frame) > 8 * 1024**2:
            return

        def deliver():
            self.delayed_bytes -= self.delayed_frames.pop(handle)
            if self.streams.get(destination) is not peer or self.streams.get(source) is not origin:
                return
            nat = self.nat.get(destination[0])
            if nat and (nat.interface not in self.nat_available or not nat.interface_present()
                        or nat.config['mode'] == 'internet' and not nat_frame_allowed(frame, destination[0], self.nat_blocked)):
                return
            if isinstance(peer, Uplink) or peer.transport.get_write_buffer_size() < 262144:
                peer.writelines((header, frame))
                routes = self.capture_routes.get(self.domains.get(source))
                if routes:
                    self.record_frame(routes, source, {destination}, frame)

        origin = self.streams.get(source)
        handle = self.loop.call_later(seconds, deliver)
        self.delayed_frames[handle] = len(frame)
        self.delayed_bytes += len(frame)

    def forward(self, local, header, frame):
        domain = self.domains.get(local)
        if not domain:
            return
        destinations = domain - {local}
        if len(domain) > 2:
            dst, src = frame[:6], frame[6:12]
            vlan = frame[14:16] if frame[12:14] in (b'\x81\x00', b'\x88\xa8') else b''
            if vlan:
                vlan = int.from_bytes(vlan) & 0x0fff
            now = time.monotonic()
            if not src[0] & 1:
                key = (domain, vlan, src)
                self.learned[key] = (local, now)
                self.learned.move_to_end(key)
                if len(self.learned) > 8192:
                    self.learned.popitem(last=False)
            known = self.learned.get((domain, vlan, dst))
            if known and known[0] in self.streams and now - known[1] < 300:
                destinations = {known[0]} - {local}
        routes = self.capture_routes.get(domain)
        delivered = set() if routes else None
        for endpoint in destinations:
            nat = self.nat.get(endpoint[0])
            if nat:
                if nat.interface not in self.nat_available or not nat.interface_present():
                    continue
                if nat.config['mode'] == 'internet' and not nat_frame_allowed(frame, endpoint[0], self.nat_blocked):
                    continue
            peer = self.streams.get(endpoint)
            if peer and (isinstance(peer, Uplink) or peer.transport.get_write_buffer_size() < 262144):
                if self.wire_profiles:
                    profiles = self.path_profiles(local, endpoint)
                    if any(random.random() * 100 < profile['lossPercent'] for profile in profiles):
                        continue
                    delay = sum(max(0, profile['delayMs'] + random.uniform(-profile['jitterMs'], profile['jitterMs']))
                                for profile in profiles)
                    if delay:
                        self.delay_frame(delay / 1000, local, endpoint, peer, header, frame)
                        continue
                peer.writelines((header, frame))
                if delivered is not None:
                    delivered.add(endpoint)
        if delivered:
            self.record_frame(routes, local, delivered, frame)

    async def accept_port(self, reader, writer, local):
        if local in self.streams:
            writer.close()
            return
        self.streams[local] = writer
        try:
            while True:
                header = await reader.readexactly(4)
                size = struct.unpack('!I', header)[0]
                if size < 14 or size > 65536:
                    break
                frame = await reader.readexactly(size)
                self.forward(local, header, frame)
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            if self.streams.get(local) is writer:
                del self.streams[local]
            writer.close()

    async def listen(self, slot, port_numbers):
        ports = []
        for port in port_numbers:
            endpoint = (slot, port)

            async def accept(reader, writer, local=endpoint):
                await self.accept_port(reader, writer, local)

            server = await asyncio.start_server(accept, '127.0.0.1', 0)
            self.listeners[endpoint] = server
            ports.append(server.sockets[0].getsockname()[1])
        return ports

    async def open_web_ports(self, slot, bind, forwards):
        servers = self.web_servers.setdefault(slot, [])
        clients = self.web_clients.setdefault(slot, set())

        async def copy(source, destination):
            while data := await source.read(65536):
                destination.write(data)
                await destination.drain()
            if destination.can_write_eof():
                destination.write_eof()

        first = len(servers)
        try:
            for port, target in forwards:
                async def accept(reader, writer, local=target):
                    remote = None
                    clients.add(writer)
                    try:
                        upstream, remote = await asyncio.open_connection('127.0.0.1', local)
                        if not writer.is_closing():
                            await asyncio.gather(copy(reader, remote), copy(upstream, writer))
                    except OSError:
                        pass
                    finally:
                        clients.discard(writer)
                        writer.close()
                        if remote:
                            remote.close()

                servers.append(await asyncio.start_server(accept, bind, port, start_serving=False))
            for server in servers[first:]:
                await server.start_serving()
        except OSError:
            opened = servers[first:]
            del servers[first:]
            for server in opened:
                server.close()
            for server in opened:
                await server.wait_closed()
            raise

    async def close_ports(self, slot):
        servers = self.web_servers.pop(slot, [])
        for server in servers:
            server.close()
        for writer in self.web_clients.pop(slot, set()):
            writer.close()
        for server in servers:
            await server.wait_closed()
        for endpoint in list(self.listeners):
            if endpoint[0] != slot:
                continue
            server = self.listeners.pop(endpoint)
            server.close()
            writer = self.streams.pop(endpoint, None)
            if writer:
                writer.close()
            await server.wait_closed()

    def close(self):
        self.call(self.close_uplinks())
        self.call(self.clear_captures())
        for slot in list(self.nat):
            self.call(self.close_nat(slot))
        for slot in {slot for slot, port in list(self.listeners)} | self.web_servers.keys():
            self.call(self.close_ports(slot))
        self.call(self.close_nat_routes())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join()
        self.loop.close()

    async def close_uplinks(self):
        for uplink in self.uplinks.values():
            uplink.close()
        self.uplinks.clear()

    async def close_nat_routes(self):
        if self.nat_route_socket is not None:
            self.loop.remove_reader(self.nat_route_socket)
            self.nat_route_socket.close()
        if self.nat_route_task is not None:
            self.nat_route_task.cancel()
            await asyncio.gather(self.nat_route_task, return_exceptions=True)


def run_nat(slot, wire, qmp_path, resolver):
    # This subprocess runs inside the network namespace created by pasta and a private mount namespace.
    subprocess.run(['mount', '--bind', resolver, str(Path('/etc/resolv.conf').resolve(strict=True))], check=True)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.connect(wire)
        connection.set_inheritable(True)
        os.execvp('qemu-system-x86_64', [
            'qemu-system-x86_64', '-machine', 'none', '-nodefaults', '-display', 'none',
            '-monitor', 'none', '-serial', 'none', '-m', '16M',
            '-qmp', f'unix:{qmp_path},server=on,wait=off', '-net', f'socket,fd={connection.fileno()}',
            '-net', f'user,net=10.78.{slot}.0/24,ipv6=off',
        ])


if __name__ == '__main__':
    if sys.argv[1] == '--nat':
        run_nat(int(sys.argv[2]), *sys.argv[3:])
    else:
        run_pc(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], json.loads(sys.argv[4]), sys.argv[5])
