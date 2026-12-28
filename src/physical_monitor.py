"""Read-only SNMPv3 polling in a dedicated Linux management namespace."""

import argparse
from base64 import b64encode
from contextlib import contextmanager
import hashlib
import hmac
import http.client
from ipaddress import IPv4Address, IPv4Interface
import json
import os
from pathlib import Path
import re
import selectors
import signal
import socket
from socketserver import StreamRequestHandler, UnixStreamServer
import ssl
import stat
import subprocess
from tempfile import TemporaryDirectory
import time


SOCKET_PATH = Path('/run/mikrotik-lab-monitor/monitor.sock')
POLICY_PATH = Path('/etc/mikrotik-lab-monitor.json')
NAMESPACE = 'mikrotik-monitor'
INTERFACE = 'labmon0'
MAX_TARGETS = 32
REPLY_LIMIT = 128 * 1024
SYS_UPTIME = '.1.3.6.1.2.1.1.3.0'
LLDP_SYSTEM_NAME = '.1.0.8802.1.1.2.1.3.3.0'
LLDP_LOCAL_PORTS = '.1.0.8802.1.1.2.1.3.7.1'
LLDP_REMOTE_PORTS = '.1.0.8802.1.1.2.1.4.1.1'
LLDP_REMOTE_LIMIT = 128
MNDP_TUNNEL_TYPES = {
    'gre', 'gre6', 'eoip', 'eoip6', 'ipip', 'ipipv6', 'ip6tnl', '6to4', 'sit', 'wireguard', 'wg',
    'vxlan', 'geneve', 'zerotier', 'zt', 'vpls', 'l2tp-ether', 'sot', 'sstp-in', 'sstp-out',
    'l2tp-in', 'l2tp-out', 'pptp-in', 'pptp-out', 'ovpn-in', 'ovpn-out', 'eoipv6',
}
REST_IDENTITY = '/rest/system/identity?.proplist=name'
REST_INTERFACES = '/rest/interface?.proplist=name,type'
REST_NEIGHBORS = ('/rest/ip/neighbor?.proplist=interface,interface-name,identity,mac-address,'
                  'address,address4,address6,discovered-by')
PORT_COLUMNS = {
    'description': '.1.3.6.1.2.1.2.2.1.2',
    'type': '.1.3.6.1.2.1.2.2.1.3',
    'admin': '.1.3.6.1.2.1.2.2.1.7',
    'oper': '.1.3.6.1.2.1.2.2.1.8',
    'name': '.1.3.6.1.2.1.31.1.1.1.1',
    'speed': '.1.3.6.1.2.1.31.1.1.1.15',
}
USERNAME = re.compile(r'[A-Za-z0-9_.-]{1,32}')
MAC = re.compile(r'(?:[a-f0-9]{2}:){5}[a-f0-9]{2}')
MONITOR_ACTIONS = ('poll', 'lldp', 'mndp')


def valid_passphrase(value):
    return isinstance(value, str) and value.isprintable() and 8 <= len(value.encode('utf-8')) <= 255


def device_address(value):
    if not isinstance(value, str):
        raise ValueError('Invalid IPv4 address')
    address = IPv4Address(value)
    if address.is_loopback or address.is_multicast or address.is_unspecified or address.is_link_local:
        raise ValueError('Invalid management IPv4 address')
    return str(address)


def local_target(source, target):
    ip = IPv4Address(device_address(target))
    return ip in source.network and ip not in (
        source.ip, source.network.network_address, source.network.broadcast_address)


def update_credentials(data, previous=None):
    if not isinstance(data, dict) or set(data) - {'snmp', 'mndp'}:
        raise ValueError('Некорректные параметры опроса')
    result = dict(previous or {})
    for kind, fields in (
        ('snmp', ('user', 'auth', 'priv')),
        ('mndp', ('username', 'password', 'certificate_sha256')),
    ):
        if kind not in data:
            continue
        supplied = data[kind]
        if supplied is None:
            result.pop(kind, None)
            continue
        if not isinstance(supplied, dict) or set(supplied) - set(fields):
            raise ValueError('Некорректные поля профиля опроса')
        profile = (result.get(kind) or {}) | supplied
        for field in fields:
            value = profile.get(field)
            if field in ('user', 'username'):
                valid = isinstance(value, str) and USERNAME.fullmatch(value)
            elif field == 'certificate_sha256':
                valid = isinstance(value, str) and re.fullmatch(r'[0-9a-fA-F]{64}', value)
            else:
                valid = valid_passphrase(value)
            if not valid:
                raise ValueError(f'Некорректное поле {field} в профиле {kind.upper()}')
        if kind == 'snmp' and profile['auth'] == profile['priv']:
            raise ValueError('Пароли аутентификации и шифрования SNMPv3 должны различаться')
        result[kind] = profile
    return result


def load_policy(path):
    with path.open('rb') as current:
        info = os.fstat(current.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                or stat.S_IMODE(info.st_mode) not in (0o600, 0o640) or info.st_size > 32768):
            raise ValueError('The SNMP policy must be a root-owned regular file with mode 0640 or 0600')
        data = json.load(current)
    source = IPv4Interface(data['source'])
    mac = data['mac'].lower()
    targets = data['targets']
    if (source.network.prefixlen < 8 or source.network.prefixlen > 30 or not MAC.fullmatch(mac)
            or not isinstance(targets, dict) or not 1 <= len(targets) <= MAX_TARGETS):
        raise ValueError('Invalid SNMP management policy')
    device_address(str(source.ip))
    for address in [str(source.ip), *targets]:
        ip = IPv4Address(device_address(address))
        if ip not in source.network or ip in (source.network.network_address, source.network.broadcast_address):
            raise ValueError('All addresses must be usable in the local management subnet')
    for address, credential in targets.items():
        if (address == str(source.ip) or not USERNAME.fullmatch(credential['user'])
                or not all(valid_passphrase(credential[key]) for key in ('auth', 'priv'))):
            raise ValueError('Invalid SNMPv3 credential in management policy')
        if 'mndp' in credential:
            profile = credential['mndp']
            if (not isinstance(profile, dict) or set(profile) != {'username', 'password', 'certificate_sha256'}
                    or not USERNAME.fullmatch(profile['username']) or not valid_passphrase(profile['password'])
                    or not re.fullmatch(r'[0-9a-fA-F]{64}', profile['certificate_sha256'])):
                raise ValueError('Invalid MNDP credential in management policy')
    return source, mac, targets


def ip_json(*args):
    return json.loads(subprocess.check_output(['/usr/sbin/ip', '-j', *args], timeout=3))


def isolated(namespace):
    return os.path.samefile('/proc/self/ns/net', f'/run/netns/{namespace}')


def channel_ready(source, mac, target):
    try:
        link, = ip_json('link', 'show', 'dev', INTERFACE)
        addresses, = ip_json('-4', 'address', 'show', 'dev', INTERFACE)
        route, = ip_json('-4', 'route', 'get', target, 'from', str(source.ip))
        return (link.get('address') == mac and {'UP', 'LOWER_UP'} <= set(link.get('flags', ()))
                and any(info['local'] == str(source.ip) for info in addresses['addr_info'])
                and route.get('dev') == INTERFACE and not route.get('gateway'))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return False


def snmp_output(binary, target, oid, environment):
    command = ['/usr/bin/' + binary, '-v', '3', '-l', 'authPriv', '-a', 'SHA-256', '-x', 'AES',
               '-OnetU', '-m', '', '-t', '1', '-r', '0']
    if binary == 'snmpbulkwalk':
        command.append('-Cr12')
    with subprocess.Popen([*command, 'udp:' + target + ':161', oid], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment) as child:
        try:
            result = bytearray()
            deadline = time.monotonic() + 3
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                while True:
                    if not selector.select(max(0, deadline - time.monotonic())):
                        raise TimeoutError
                    block = os.read(child.stdout.fileno(), 4096)
                    if not block:
                        break
                    result.extend(block)
                    if len(result) > REPLY_LIMIT or time.monotonic() >= deadline:
                        raise TimeoutError
            if child.wait(timeout=max(0.1, deadline - time.monotonic())):
                raise TimeoutError
            return result.decode('utf-8', 'replace').splitlines()
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


def read_column(rows, oid):
    result = {}
    pattern = re.compile(re.escape(oid) + r'\.([1-9]\d{0,9}) = (.+)')
    for line in rows:
        match = pattern.fullmatch(line)
        if match and len(result) < 512:
            value = re.sub(r'^(?:STRING|INTEGER|Gauge32|Counter32): ', '', match[2]).strip('"')
            result[int(match[1])] = ''.join(char for char in value[:128] if char.isprintable())
    return result


def number(value):
    return int(value) if value and re.fullmatch(r'\d{1,10}', value) else None


class ManagementLinkUnavailable(OSError):
    pass


@contextmanager
def snmp_session(source, mac, target, credential):
    with TemporaryDirectory(prefix='lab-snmp-') as name:
        # Keep passphrases outside argv, the environment, the project and the browser.
        with open(Path(name) / 'snmp.conf', 'x', encoding='utf-8',
                  opener=lambda path, flags: os.open(path, flags, 0o600)) as conf:
            conf.write(f'clientaddr {source.ip}\ndefSecurityName {credential["user"]}\n'
                       f'defAuthPassphrase {json.dumps(credential["auth"], ensure_ascii=False)}\n'
                       f'defPrivPassphrase {json.dumps(credential["priv"], ensure_ascii=False)}\n')
        environment = {'SNMPCONFPATH': name, 'HOME': name, 'LC_ALL': 'C', 'SNMP_DONT_PERSIST_STATE': '1'}

        def query(binary, oid):
            if not channel_ready(source, mac, target):
                raise ManagementLinkUnavailable
            return snmp_output(binary, target, oid, environment)

        yield query


def poll(source, mac, target, credential, action='poll'):
    try:
        with snmp_session(source, mac, target, credential) as query:
            uptime = query('snmpget', SYS_UPTIME)
            if not any(row.startswith(SYS_UPTIME + ' = ') for row in uptime):
                return {'status': 'no-response'}
            if action == 'lldp':
                return poll_lldp(query)
            columns = {name: read_column(query('snmpbulkwalk', oid), oid) for name, oid in PORT_COLUMNS.items()}
    except ManagementLinkUnavailable:
        return {'status': 'channel-unavailable'}
    except (TimeoutError, subprocess.TimeoutExpired):
        return {'status': 'no-response' if channel_ready(source, mac, target) else 'channel-unavailable'}
    except OSError:
        return {'status': 'collector-unavailable'}

    ports = []
    for index in sorted(columns['oper']):
        if number(columns['type'].get(index)) not in (6, 62, 69, 117):
            continue
        ports.append({'index': index, 'name': columns['name'].get(index) or columns['description'].get(index) or str(index),
                      'admin': number(columns['admin'].get(index)), 'oper': number(columns['oper'][index]),
                      'speed': number(columns['speed'].get(index))})
    return {'status': 'ok', 'ports': ports}


def lldp_value(kind, value):
    if kind == 'Hex-STRING':
        return ':'.join(value.split()).lower()[:128]
    return ''.join(char for char in value.removeprefix('"').removesuffix('"')[:128] if char.isprintable())


def lldp_rows(query, oid, index_length, columns):
    pattern = re.compile(re.escape(oid) + r'((?:\.\d{1,10})+) = (STRING|Hex-STRING|INTEGER|Gauge32): (.*)')
    rows = {}
    for line in query('snmpbulkwalk', oid):
        if match := pattern.fullmatch(line):
            column, *index = map(int, match[1][1:].split('.'))
            if column in columns and len(index) == index_length:
                rows.setdefault(tuple(index), {})[columns[column]] = lldp_value(match[2], match[3])
    return rows


def poll_lldp(query):
    identity = ''
    for row in query('snmpget', LLDP_SYSTEM_NAME):
        if row.startswith(LLDP_SYSTEM_NAME + ' = STRING: '):
            identity = lldp_value('STRING', row.split(' = STRING: ', 1)[1])
            break
    local = lldp_rows(query, LLDP_LOCAL_PORTS, 1, {3: 'id', 4: 'description'})
    remote = lldp_rows(query, LLDP_REMOTE_PORTS, 3,
                       {4: 'chassisType', 5: 'chassis', 7: 'portId', 8: 'portDescription', 9: 'name'})
    if not (identity or local or remote):
        return {'status': 'lldp-unavailable'}
    names_oid = PORT_COLUMNS['name']
    names = read_column(query('snmpbulkwalk', names_oid), names_oid)
    neighbors = {}
    for (_, local_index, _), peer in remote.items():
        port = local.get((local_index,), {})
        row = {'localId': port.get('id', ''), 'localDescription': port.get('description', ''), **peer}
        key = (local_index, peer.get('chassisType'), peer.get('chassis'), peer.get('portId'),
               peer.get('portDescription'), peer.get('name'))
        neighbors[key] = row
    return {'status': 'ok', 'name': identity, 'interfaces': sorted(set(names.values())),
            'neighbors': list(neighbors.values())[:LLDP_REMOTE_LIMIT], 'truncated': len(neighbors) > LLDP_REMOTE_LIMIT}


class MndpError(ValueError):
    pass


def read_routeros(target, source, profile, path):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    # RouterOS appliances can use a private CA or a self-issued server certificate.
    # The pinned certificate must match before any credentials leave the collector.
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    connection = http.client.HTTPSConnection(target, 443, timeout=4, context=context,
                                             source_address=(str(source.ip), 0))
    try:
        connection.connect()
        certificate = connection.sock.getpeercert(binary_form=True)
        if not certificate or not hmac.compare_digest(
                hashlib.sha256(certificate).hexdigest(), profile['certificate_sha256'].lower()):
            raise MndpError('mndp-certificate')
        connection.auto_open = False
        token = b64encode(f'{profile["username"]}:{profile["password"]}'.encode()).decode('ascii')
        connection.request('GET', path, headers={'Authorization': 'Basic ' + token, 'Accept': 'application/json'})
        with connection.getresponse() as response:
            if response.status in (401, 403):
                raise MndpError('mndp-access-denied')
            if response.status != 200:
                raise MndpError('mndp-unavailable')
            content = response.read(REPLY_LIMIT + 1)
            if len(content) > REPLY_LIMIT:
                raise MndpError('mndp-unavailable')
            return json.loads(content)
    finally:
        connection.close()


def mndp_text(row, field):
    value = row.get(field)
    return ''.join(char for char in value[:128] if char.isprintable()) if isinstance(value, str) else ''


def mndp_observations(name, interfaces, rows):
    if not (isinstance(name, dict) and isinstance(interfaces, list) and isinstance(rows, list)
            and all(isinstance(row, dict) for row in interfaces) and all(isinstance(row, dict) for row in rows)):
        raise MndpError('mndp-unavailable')
    if rows and not any('discovered-by' in row for row in rows):
        raise MndpError('mndp-unavailable')
    types = {mndp_text(row, 'name'): mndp_text(row, 'type').lower() for row in interfaces}
    neighbors = {}
    for row in rows:
        if 'mndp' not in {protocol.strip().lower() for protocol in mndp_text(row, 'discovered-by').split(',')}:
            continue
        ports = [port.strip() for port in mndp_text(row, 'interface').split(',') if port.strip()]
        ethernet = [port for port in ports if types.get(port) == 'ether']
        tunnels = [port for port in ports if types.get(port, '').endswith('-tunnel')
                   or types.get(port) in MNDP_TUNNEL_TYPES]
        category = 'tunnel' if tunnels else 'ethernet' if ethernet and all(
            types.get(port) in ('ether', 'bridge') for port in ports) else 'other'
        local_id = ethernet[0] if category == 'ethernet' and len(ethernet) == 1 else ''
        local = ', '.join(tunnels or ethernet or ports)
        remote = mndp_text(row, 'interface-name')
        identity = mndp_text(row, 'identity')
        mac = mndp_text(row, 'mac-address').lower()
        address = mndp_text(row, 'address4') or mndp_text(row, 'address') or mndp_text(row, 'address6')
        key = (tuple(ports), remote, identity, mac, address)
        neighbors[key] = {'category': category, 'localId': local_id, 'localDescription': local,
                          'portId': remote, 'name': identity, 'address': address,
                          'chassis': mac if MAC.fullmatch(mac) and mac != '00:00:00:00:00:00' else ''}
    return {'status': 'ok', 'name': mndp_text(name, 'name'),
            'interfaces': sorted(interface for interface, kind in types.items() if kind == 'ether'),
            'neighbors': list(neighbors.values())[:LLDP_REMOTE_LIMIT], 'truncated': len(neighbors) > LLDP_REMOTE_LIMIT}


def poll_mndp(source, mac, target, credential):
    profile = credential.get('mndp')
    if not profile:
        return {'status': 'mndp-not-configured'}
    try:
        data = []
        for path in (REST_IDENTITY, REST_INTERFACES, REST_NEIGHBORS):
            if not channel_ready(source, mac, target):
                return {'status': 'channel-unavailable'}
            data.append(read_routeros(target, source, profile, path))
        return mndp_observations(*data)
    except MndpError as exc:
        return {'status': str(exc)}
    except (OSError, ValueError, http.client.HTTPException):
        return {'status': 'mndp-unavailable' if channel_ready(source, mac, target) else 'channel-unavailable'}


class Collector(UnixStreamServer):
    def __init__(self, path, source, mac, targets):
        self.source, self.mac, self.targets = source, mac, targets
        super().__init__(str(path), Request)


class Request(StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(2)
        try:
            data = json.loads(self.rfile.readline(8192))
            if data == {'action': 'status'}:
                reply = {'status': 'ok', 'interface': INTERFACE, 'source': str(self.server.source.ip),
                         'network': str(self.server.source), 'allowed': sorted(self.server.targets)}
            elif isinstance(data, dict) and data.get('action') in MONITOR_ACTIONS:
                target = device_address(data.get('address'))
                credential = self.server.targets.get(target)
                if 'credentials' in data:
                    profiles = update_credentials(data['credentials'])
                    credential = (profiles.get('snmp') or {}) | (
                        {'mndp': profiles['mndp']} if 'mndp' in profiles else {})
                if not local_target(self.server.source, target) or not credential:
                    reply = {'status': 'target-denied'}
                elif data['action'] == 'mndp':
                    reply = poll_mndp(self.server.source, self.server.mac, target, credential)
                elif not {'user', 'auth', 'priv'} <= credential.keys():
                    reply = {'status': 'target-denied'}
                else:
                    reply = poll(self.server.source, self.server.mac, target, credential, data['action'])
            else:
                reply = {'status': 'invalid-request'}
            self.wfile.write(json.dumps(reply, ensure_ascii=False).encode() + b'\n')
        except (ValueError, OSError):
            return


def request(action, address=None, *, path=SOCKET_PATH, credentials=None):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(26 if action in MONITOR_ACTIONS else .7)
            conn.connect(str(path))
            data = {'action': action}
            if address:
                data['address'] = address
            if credentials is not None:
                data['credentials'] = credentials
            conn.sendall(json.dumps(data, ensure_ascii=False).encode() + b'\n')
            with conn.makefile('rb') as reply:
                line = reply.readline(REPLY_LIMIT + 1)
            if len(line) > REPLY_LIMIT:
                return {'status': 'collector-unavailable'}
            return json.loads(line)
    except (OSError, ValueError):
        return {'status': 'collector-unavailable'}


def namespace_command(*args, input=None):
    subprocess.run(args, input=input, text=True, check=True, timeout=8)


def setup_namespace(source, mac, targets, namespace):
    links = ip_json('link', 'show')
    link, = [entry for entry in links if entry.get('address') == mac]
    device = link['ifname']
    if device == 'lo' or not re.fullmatch(r'[A-Za-z0-9_.-]{1,15}', device):
        raise ValueError('Invalid management interface')
    addresses, = ip_json('address', 'show', 'dev', device)
    if (any(info.get('scope') == 'global' for info in addresses.get('addr_info', ()))
            or any(route.get('dev') == device for route in ip_json('-4', 'route', 'show', 'default'))):
        raise ValueError('The selected interface is already in use')
    cmd = '/usr/sbin/ip'
    namespace_command(cmd, 'netns', 'add', namespace)
    try:
        # Targets entered in the UI are checked by the collector against this
        # directly connected subnet. No other destinations or protocols leave it.
        local = source.network
        namespace_command(cmd, 'netns', 'exec', namespace, '/usr/sbin/nft', '-f', '-', input=f'''
table inet lab_management {{
    chain input {{
        type filter hook input priority filter; policy drop;
        iifname "{INTERFACE}" ip saddr {local} udp sport 161 ct state established accept
        iifname "{INTERFACE}" ip saddr {local} tcp sport 443 ct state established accept
    }}
    chain output {{
        type filter hook output priority filter; policy drop;
        oifname "{INTERFACE}" ip saddr {source.ip} ip daddr {local} udp dport 161 accept
        oifname "{INTERFACE}" ip saddr {source.ip} ip daddr {local} tcp dport 443 accept
    }}
    chain forward {{ type filter hook forward priority filter; policy drop; }}
}}
''')
        namespace_command(cmd, 'link', 'set', 'dev', device, 'netns', namespace)
        namespace_command(cmd, '-n', namespace, 'link', 'set', 'dev', device, 'name', INTERFACE)
        namespace_command(cmd, '-n', namespace, '-4', 'address', 'add', str(source), 'dev', INTERFACE)
        namespace_command(cmd, '-n', namespace, 'link', 'set', 'dev', INTERFACE, 'up')
    except (OSError, subprocess.SubprocessError):
        namespace_command(cmd, 'netns', 'delete', namespace)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'serve'))
    parser.add_argument('--policy', type=Path, default=POLICY_PATH)
    parser.add_argument('--socket', type=Path, default=SOCKET_PATH)
    parser.add_argument('--namespace', default=NAMESPACE)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,32}', args.namespace):
        parser.error('Invalid namespace name')
    try:
        source, mac, targets = load_policy(args.policy)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        parser.exit(1, 'Invalid SNMP management policy. Check ownership, format and values.\n')
    if args.action == 'prepare':
        setup_namespace(source, mac, targets, args.namespace)
        return
    if os.getuid() == 0 or not isolated(args.namespace):
        parser.exit(1, 'SNMP collector needs an unprivileged user in the dedicated management namespace.\n')
    os.umask(0o077)
    if args.socket.is_socket():
        args.socket.unlink()

    def terminate(*_):
        raise SystemExit

    signal.signal(signal.SIGTERM, terminate)
    try:
        with Collector(args.socket, source, mac, targets) as server:
            server.serve_forever()
    finally:
        if args.socket.is_socket():
            args.socket.unlink()


if __name__ == '__main__':
    main()
