from concurrent.futures import ThreadPoolExecutor
from base64 import b64encode
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
import hashlib
import io
from ipaddress import IPv4Address, IPv4Network, ip_address, ip_interface, ip_network
from html.parser import HTMLParser
from http.client import HTTPConnection, HTTPException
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
    'ipv6-addresses': '/ipv6/address/print without-paging',
    'ipv6-routes': '/ipv6/route/print without-paging',
    'bridge-ports': '/interface/bridge/port/print without-paging',
    'bridge-vlans': '/interface/bridge/vlan/print without-paging',
    'vlans': '/interface/vlan/print without-paging',
    'ospf': '/routing/ospf/neighbor/print without-paging',
    'bgp': '/routing/bgp/session/print without-paging',
    'ldp': '/mpls/ldp/neighbor/print without-paging',
    'mpls': '/mpls/forwarding-table/print without-paging',
    'vpls': '/interface/vpls/print without-paging',
    'vrf': '/ip/vrf/print without-paging',
    'vpnv4': '/routing/route/print without-paging where afi=vpnv4',
    'dhcp-leases': '/ip/dhcp-server/lease/print without-paging',
    'firewall-counters': '/ip/firewall/filter/print stats without-paging',
    'packages': '/system/package/print terse without-paging',
}
DIAGNOSTIC_OUTPUT_LIMIT = 64 * 1024
DIAGNOSTIC_WINDOW_LIMIT = 10
DIAGNOSTIC_WINDOW_ROWS = 50
DIAGNOSTIC_WINDOW_BYTES = 16 * 1024
TORCH_PROTOCOLS = ('any', 'icmp', 'tcp', 'udp')
LOG_NETWORK_TOPICS = ('interface', 'bridge', 'route', 'bgp', 'ospf', 'ldp', 'vpls', 'wireguard', 'dhcp')
LOG_LEVELS = ('info', 'warning', 'error')
LOG_TOPICS = (*LOG_NETWORK_TOPICS, *LOG_LEVELS)
P2_CLIENTS = {'pppoe': 'interface/pppoe-client', 'ovpn': 'interface/ovpn-client'}
P2_TUNNELS = {kind: f'interface/{kind}' for kind in ('gre', 'ipip', 'eoip')}
P2_OBJECT_ACTIONS = ('add', 'enable', 'disable', 'remove')
P2_CERT_STORES = ('www-ssl', 'ovpn', 'ipsec', 'radius')
P2_SERVICE_NAMES = ('telnet', 'ftp', 'www-ssl', 'api-ssl', 'winbox')
P2_FILE_NAME = re.compile(r'mcp-[A-Za-z0-9][A-Za-z0-9_-]{0,40}\.(?:txt|rsc)')
P2_NAME = re.compile(r'mcp-[A-Za-z0-9][A-Za-z0-9_-]{0,40}')
P2_PEM = re.compile(r'(?:-----BEGIN CERTIFICATE-----\r?\n(?:[A-Za-z0-9+/=]{1,76}\r?\n)+'
                    r'-----END CERTIFICATE-----[ \t\r\n]*){1,8}')
P2_FILE_LIMIT = 48 * 1024
P2_EXPORTS = {
    'system': (('system/identity', 'name', '', 'set'),),
    'network': (('interface/list', 'name', 'name', 'add'),
                ('interface/bridge', 'name protocol-mode vlan-filtering disabled', 'name', 'add'),
                ('interface/vlan', 'name interface vlan-id disabled', 'name interface vlan-id', 'add'),
                ('ip/address', 'address interface disabled', 'address interface', 'add'),
                ('ipv6/address', 'address interface advertise disabled', 'address interface', 'add'),
                ('ip/route', 'dst-address gateway distance routing-table disabled', 'dst-address gateway', 'add'),
                ('ipv6/route', 'dst-address gateway distance routing-table disabled', 'dst-address gateway', 'add')),
}
NETWATCH_PROBE_TYPES = ('simple', 'icmp', 'tcp-conn', 'http-get', 'https-get', 'dns')
VRF_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}')
NETWATCH_FIELDS = ('name host type src-address port status since done-tests failed-tests disabled '
                   'dns-server record-type http-codes http-status-code http-resp-time tcp-connect-time')
P2_METRICS = {
    'resources': ('system/resource', 'uptime cpu-load free-memory total-memory free-hdd-space total-hdd-space'),
    'interfaces': ('interface', 'name type running rx-byte tx-byte rx-packet tx-packet rx-drop tx-drop'),
    'checks': ('tool/netwatch', NETWATCH_FIELDS),
    'wan-checks': ('tool/netwatch', NETWATCH_FIELDS),
}
MANAGEMENT_SUBNET = IPv4Network('10.77.0.0/24')
ROUTER_VIEWS = {
    'identity': ('system/identity', 'name'),
    'system': ('system/resource', 'version board-name architecture-name uptime cpu-load free-memory total-memory'),
    'clock': ('system/clock', 'time date time-zone-name gmt-offset'),
    'packages': ('system/package', 'name version disabled scheduled'),
    'interfaces': ('interface', 'name type running disabled mtu actual-mtu mac-address rx-byte tx-byte'),
    'ethernet': ('interface/ethernet', 'name running disabled mtu arp comment mac-address orig-mac-address speed full-duplex'),
    'wifi-remote-caps': ('interface/wifi/capsman/remote-cap',
                         'address identity board-name version base-mac state connected-time uptime'),
    'wifi-registrations': ('interface/wifi/registration-table',
                           'interface ssid mac-address authorized uptime last-activity signal tx-rate rx-rate '
                           'auth-type band vlan-id dhcp-address'),
    'interface-lists': ('interface/list', 'name include exclude comment builtin'),
    'interface-list-members': ('interface/list/member', 'list interface dynamic disabled comment'),
    'bridges': ('interface/bridge', 'name running disabled protocol-mode vlan-filtering mtu'),
    'bridge-ports': ('interface/bridge/port', 'bridge interface pvid frame-types ingress-filtering inactive disabled'),
    'bridge-vlans': ('interface/bridge/vlan',
                     'bridge vlan-ids tagged untagged current-tagged current-untagged dynamic disabled comment'),
    'bridge-hosts': ('interface/bridge/host', 'bridge on-interface mac-address vid dynamic local'),
    'vlans': ('interface/vlan', 'name interface vlan-id mtu running disabled'),
    'ipv4-addresses': ('ip/address', 'address network interface actual-interface dynamic disabled invalid'),
    'ipv6-addresses': ('ipv6/address', 'address interface advertise dynamic disabled invalid'),
    'ipv4-neighbors': ('ip/arp', 'address mac-address interface status dynamic disabled'),
    'ipv6-neighbors': ('ipv6/neighbor', 'address mac-address interface status router'),
    'neighbors': ('ip/neighbor', 'interface address address6 mac-address identity platform version'),
    'static-routes': ('ip/route', 'dst-address gateway routing-table distance static active disabled dynamic'),
    'ipv6-routes': ('ipv6/route', 'dst-address gateway routing-table distance active disabled'),
    'routing-tables': ('routing/table', 'name fib disabled'),
    'routing-rules': ('routing/rule', 'src-address dst-address interface routing-mark action table disabled'),
    'ospf': ('routing/ospf/neighbor', 'router-id address state interface instance area state-changes'),
    'bgp': ('routing/bgp/session', 'name remote.address remote.as local.role established uptime prefix-count'),
    'ldp': ('mpls/ldp/neighbor', 'transport lsr-id neighbor local-transport operational on-interface'),
    'vpls': ('interface/vpls', 'name peer running disabled dynamic pw-type'),
    'vrf': ('ip/vrf', 'name interfaces'),
    'dhcp-servers': ('ip/dhcp-server', 'name interface address-pool lease-time disabled invalid'),
    'dhcp-clients': ('ip/dhcp-client', 'interface status address gateway disabled add-default-route'),
    'dhcp-leases': ('ip/dhcp-server/lease', 'address mac-address host-name server status expires-after dynamic'),
    'dhcp-networks': ('ip/dhcp-server/network', 'address gateway dns-server domain netmask'),
    'dhcpv6-clients': ('ipv6/dhcp-client', 'interface status request pool-name prefix disabled'),
    'dhcpv6-bindings': ('ipv6/dhcp-server/binding', 'address duid server status expires-after dynamic'),
    'ip-pools': ('ip/pool', 'name ranges next-pool'),
    'dns': ('ip/dns', 'servers dynamic-servers allow-remote-requests cache-size cache-used'),
    'dns-records': ('ip/dns/static', 'name type address cname ttl disabled'),
    'firewall-ipv4': ('ip/firewall/filter', 'chain action protocol src-address dst-address in-interface out-interface packets bytes disabled'),
    'firewall-ipv6': ('ipv6/firewall/filter', 'chain action protocol src-address dst-address in-interface out-interface packets bytes disabled'),
    'nat': ('ip/firewall/nat', 'chain action protocol src-address dst-address to-addresses to-ports packets bytes disabled'),
    'mangle': ('ip/firewall/mangle', 'chain action protocol src-address dst-address packets bytes disabled'),
    'firewall-address-lists': ('ip/firewall/address-list', 'list address timeout dynamic disabled'),
    'queues': ('queue/simple', 'name target parent max-limit limit-at rate queued-packets dropped disabled'),
    'queue-trees': ('queue/tree', 'name parent packet-mark max-limit rate dropped disabled'),
    'ntp': ('system/ntp/client', 'enabled mode status synced-server system-offset'),
    'ntp-servers': ('system/ntp/client/servers', 'address resolved-address min-poll max-poll iburst'),
    'vrrp': ('interface/vrrp', 'name interface vrid priority interval running disabled'),
    'interface-bonding': ('interface/bonding', 'name slaves mode link-monitoring running disabled comment'),
    'wireguard-interfaces': ('interface/wireguard', 'name listen-port mtu public-key running disabled'),
    'wireguard-peers': ('interface/wireguard/peers',
                        'interface public-key allowed-address endpoint-address endpoint-port persistent-keepalive '
                        'last-handshake rx tx disabled'),
    'ipsec-sessions': ('ip/ipsec/active-peers', 'local-address remote-address state side uptime ph2-total'),
    'ipsec-profiles': ('ip/ipsec/profile', 'name enc-algorithm hash-algorithm dh-group nat-traversal default'),
    'ipsec-proposals': ('ip/ipsec/proposal', 'name auth-algorithms enc-algorithms pfs-group lifetime disabled'),
    'ipsec-peers': ('ip/ipsec/peer', 'name address local-address profile exchange-mode passive responder disabled'),
    'ipsec-identities': ('ip/ipsec/identity', 'peer auth-method certificate remote-certificate match-by generate-policy disabled'),
    'ipsec-policies': ('ip/ipsec/policy', 'peer src-address dst-address proposal tunnel action template ph2-state disabled'),
    'ipsec-associations': ('ip/ipsec/installed-sa', 'src-address dst-address spi state auth-algorithm enc-algorithm current-bytes'),
    'ppp-profiles': ('ppp/profile', 'name local-address remote-address use-encryption only-one change-tcp-mss'),
    'ppp-accounts': ('ppp/secret', 'name service profile local-address remote-address disabled'),
    'ppp-sessions': ('ppp/active', 'name service caller-id address uptime encoding'),
    'pppoe-servers': ('interface/pppoe-server/server', 'service-name interface default-profile authentication disabled'),
    'pppoe-clients': ('interface/pppoe-client', 'name interface service-name profile add-default-route disabled running'),
    'certificates': ('certificate', 'name common-name issuer fingerprint expires-after trusted'),
    'radius-clients': ('radius', 'address service protocol authentication-port accounting-port timeout disabled'),
    'login-aaa': ('user/aaa', 'use-radius accounting default-group exclude-groups'),
    'ppp-aaa': ('ppp/aaa', 'use-radius accounting interim-update'),
    'logging-rules': ('system/logging', 'topics action prefix disabled'),
    'logging-actions': ('system/logging/action', 'name target memory-lines memory-stop-on-full'),
    'log-topics': ('log', 'time topics'),
}
# The first tuple contains the fields that identify a record and the second contains
# the other values accepted by this MCP tool. Paths and fields are server-defined.
ROUTER_RECORDS = {
    'bridge': ('interface/bridge', ('name',), ('protocol-mode',)),
    'bridge-port': ('interface/bridge/port', ('bridge', 'port'), ('pvid',)),
    'bridge-settings': ('interface/bridge', ('name',), ('vlan-filtering',)),
    'bridge-port-settings': ('interface/bridge/port', ('bridge', 'port'), ('pvid', 'ingress-filtering', 'frame-types')),
    'ethernet-settings': ('interface/ethernet', ('port',), ('mtu', 'arp', 'disabled', 'comment')),
    'interface-list': ('interface/list', ('name',), ('include', 'exclude', 'comment')),
    'interface-list-member': ('interface/list/member', ('list', 'interface'), ('disabled', 'comment')),
    'bridge-vlan': ('interface/bridge/vlan', ('bridge', 'vlan-ids'), ('tagged', 'untagged', 'disabled', 'comment')),
    'bonding': ('interface/bonding', ('name',), ('slaves', 'mode', 'link-monitoring', 'disabled', 'comment')),
    'vlan': ('interface/vlan', ('name',), ('port', 'vlan-id')),
    'routing-table': ('routing/table', ('name',), ('fib',)),
    'static-route': ('ip/route', ('dst-address', 'routing-table'), ('gateway', 'distance')),
    'ipv6-address': ('ipv6/address', ('address', 'port'), ('advertise',)),
    'ipv6-static-route': ('ipv6/route', ('dst-address', 'routing-table'), ('gateway', 'distance')),
    'dns-a': ('ip/dns/static', ('name', 'type'), ('address',)),
    'dns-aaaa': ('ip/dns/static', ('name', 'type'), ('address',)),
    'dns-cname': ('ip/dns/static', ('name', 'type'), ('cname',)),
    'dhcp-pool': ('ip/pool', ('name',), ('ranges',)),
    'dhcp-network': ('ip/dhcp-server/network', ('address',), ('gateway', 'dns-server')),
    'dhcp-server': ('ip/dhcp-server', ('name',), ('port', 'address-pool')),
    'ntp-server': ('system/ntp/client/servers', ('address',), ()),
    'vrrp': ('interface/vrrp', ('name',), ('port', 'vrid', 'priority')),
    'simple-queue': ('queue/simple', ('name',), ('target', 'max-limit', 'disabled')),
    'firewall-address': ('ip/firewall/address-list', ('list', 'address'), ('comment', 'disabled')),
    'logging-memory-rule': ('system/logging', ('topics', 'action', 'prefix'), ('disabled',)),
    'wireguard-interface': ('interface/wireguard', ('name',), ('listen-port', 'mtu')),
    'wireguard-peer': ('interface/wireguard/peers', ('interface', 'public-key'),
                       ('allowed-address', 'endpoint-address', 'endpoint-port', 'persistent-keepalive')),
    'wireguard-address': ('ip/address', ('address',), ('interface',)),
    'ipsec-profile': ('ip/ipsec/profile', ('name',), ('enc-algorithm', 'hash-algorithm', 'dh-group', 'nat-traversal')),
    'ipsec-proposal': ('ip/ipsec/proposal', ('name',), ('auth-algorithms', 'enc-algorithms', 'pfs-group', 'lifetime')),
    'ipsec-peer': ('ip/ipsec/peer', ('name',), ('address', 'local-address', 'profile', 'exchange-mode', 'passive', 'disabled')),
    'ipsec-identity': ('ip/ipsec/identity', ('peer',), ('auth-method', 'certificate', 'remote-certificate', 'match-by',
                                                         'generate-policy', 'disabled')),
    'ipsec-policy': ('ip/ipsec/policy', ('src-address', 'dst-address'), ('peer', 'proposal', 'tunnel', 'action', 'disabled')),
    'ppp-profile': ('ppp/profile', ('name',), ('local-address', 'remote-address', 'use-encryption', 'only-one')),
    'pppoe-server': ('interface/pppoe-server/server', ('service-name', 'port'),
                    ('default-profile', 'authentication', 'disabled')),
}
L2_SETTINGS = frozenset({'ethernet-settings', 'bridge-settings', 'bridge-port-settings'})
L2_RECORDS = ('interface-list', 'interface-list-member', 'bridge-vlan', 'bonding')
L2_PORT_FIELDS = {
    'interface-list-member': ('interface',), 'bridge-vlan': ('tagged', 'untagged'), 'bonding': ('slaves',),
}
L2_LIST_FIELDS = {
    'interface-list': ('include', 'exclude'), 'bridge-vlan': ('tagged', 'untagged'), 'bonding': ('slaves',),
}


def vlan_numbers(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{1,4}(?:-[0-9]{1,4})?(?:,[0-9]{1,4}(?:-[0-9]{1,4})?)*', value):
        return None
    result = set()
    for token in value.split(','):
        start, _, stop = token.partition('-')
        first, last = int(start), int(stop or start)
        if not 1 <= first <= last <= 4094:
            return None
        result.update(range(first, last + 1))
    return result


def vlan_ranges(numbers):
    ranges = []
    for number in sorted(numbers):
        if ranges and number == ranges[-1][1] + 1:
            ranges[-1][1] = number
        else:
            ranges.append([number, number])
    return ','.join(str(first) if first == last else f'{first}-{last}' for first, last in ranges)


def comparison_addresses(values):
    if not isinstance(values, list) or len(values) > 256:
        raise ValueError('Некорректный список IP-адресов порта')
    addresses = set()
    for value in values:
        if not isinstance(value, dict) or set(value) != {'address', 'vlan'}:
            raise ValueError('Некорректная запись IP-адреса порта')
        address, vlan = value['address'], value['vlan']
        if (not isinstance(address, str) or '/' not in address or '%' in address
                or vlan is not None and (type(vlan) is not int or not 1 <= vlan <= 4094)):
            raise ValueError('Некорректный адрес или VLAN порта')
        addresses.add((vlan or 0, str(ip_interface(address))))
    return [{'vlan': vlan or None, 'address': address} for vlan, address in sorted(addresses)]


ROUTER_UPDATE_RECORDS = frozenset({
    *L2_SETTINGS, *L2_RECORDS,
    'bridge', 'bridge-port', 'vlan', 'static-route', 'ipv6-address', 'ipv6-static-route',
    'dns-a', 'dns-aaaa', 'dns-cname', 'dhcp-pool', 'dhcp-network', 'dhcp-server', 'vrrp',
    'wireguard-interface', 'wireguard-peer', 'ipsec-profile', 'ipsec-proposal',
    'ipsec-peer', 'ppp-profile', 'pppoe-server', 'simple-queue', 'firewall-address',
})
# Each of these tables has a complete writable projection without credential fields.
DNS_RECREATE_FIELDS = ('ttl', 'match-subdomain', 'address-list', 'regexp', 'comment', 'disabled')
ROUTER_RECREATE_FIELDS = {
    'dns-a': DNS_RECREATE_FIELDS, 'dns-aaaa': DNS_RECREATE_FIELDS, 'dns-cname': DNS_RECREATE_FIELDS,
    'dhcp-pool': ('next-pool', 'comment'),
    'ipsec-proposal': ('disabled', 'comment'),
    'interface-list': (), 'interface-list-member': (), 'bridge-vlan': ('mvrp-forbidden',),
}


@dataclass(frozen=True)
class PolicyTable:
    path: str
    fields: str
    required: str
    ordered: bool = False
    actions: str = ''
    allow_update: bool = True
    singleton: bool = False

    @property
    def operations(self):
        if self.singleton:
            return ['update']
        return ['add', 'remove', *(['update'] if self.allow_update else []), *(['move'] if self.ordered else [])]


POLICY_MATCH = ('chain action comment disabled log log-prefix protocol src-address dst-address '
                'src-address-list dst-address-list in-interface-list out-interface-list src-port dst-port '
                'jump-target in-port out-port')
ROUTE_FIELDS = 'dst-address routing-table gateway distance scope target-scope check-gateway disabled comment'
WIFI_PROFILE_REFERENCES = (
    ('wifi-security', 'security'), ('wifi-channels', 'channel'), ('wifi-datapaths', 'datapath'),
)
WIFI_INTERFACE_REFERENCES = dict((*WIFI_PROFILE_REFERENCES, ('wifi-configurations', 'configuration')))
WIFI_POLICY_TABLES = {
    'wifi-capsman': PolicyTable('interface/wifi/capsman', 'enabled listen-ports', '', singleton=True),
    'wifi-cap-client': PolicyTable('interface/wifi/cap', 'enabled caps-man-addresses discovery-ports slaves-datapath',
                                   '', singleton=True),
    'wifi-security': PolicyTable('interface/wifi/security', 'name authentication-types management-protection', 'name'),
    'wifi-channels': PolicyTable('interface/wifi/channel', 'name band frequency width', 'name'),
    'wifi-datapaths': PolicyTable('interface/wifi/datapath', 'name bridge vlan-id client-isolation traffic-processing',
                                 'name'),
    'wifi-configurations': PolicyTable('interface/wifi/configuration', 'name mode ssid security channel datapath',
                                      'name ssid'),
    'wifi-provisioning': PolicyTable('interface/wifi/provisioning', 'action master-configuration slave-configurations '
                                    'supported-bands radio-mac disabled comment', 'action master-configuration', True),
}
WIFI_BANDS = ('2ghz-n', '5ghz-n', '5ghz-ac', '2ghz-ax', '5ghz-ax', '6ghz-ax')
WIFI_LIST_FIELDS = {
    'authentication-types': ('wpa2-psk', 'wpa3-psk', 'wpa2-eap', 'wpa3-eap', 'owe'),
    'supported-bands': WIFI_BANDS,
}
WIFI_ENUMS = {
    'band': WIFI_BANDS, 'management-protection': ('disabled', 'allowed', 'required'), 'mode': ('ap',),
    'width': ('20mhz', '20/40mhz', '20/40/80mhz', '20/40/80/160mhz'),
    'action': ('create-disabled', 'create-enabled', 'create-dynamic-enabled', 'none'),
    'traffic-processing': ('on-cap', 'on-capsman', 'on-capsman-secure'),
}
WIFI_UNSET = {
    'wifi-security': {'authentication-types', 'management-protection'},
    'wifi-channels': {'band', 'frequency', 'width'},
    'wifi-datapaths': {'bridge', 'vlan-id', 'client-isolation', 'traffic-processing'},
    'wifi-configurations': {'mode', 'security', 'channel', 'datapath'},
    'wifi-provisioning': {'slave-configurations', 'supported-bands', 'radio-mac'},
}
NETWORK_SERVICE_TABLES = {
    'dhcp-clients': PolicyTable(
        'ip/dhcp-client', 'interface-port add-default-route default-route-distance use-peer-dns use-peer-ntp disabled comment',
        'interface-port'),
    'dhcp-static-leases': PolicyTable(
        'ip/dhcp-server/lease', 'address mac-address server lease-time disabled comment', 'address mac-address'),
    'dhcp-relays': PolicyTable('ip/dhcp-relay', 'name interface-port dhcp-server local-address disabled comment',
                               'name interface-port dhcp-server'),
    'dhcpv6-clients': PolicyTable(
        'ipv6/dhcp-client', 'interface-port request pool-name pool-prefix-length add-default-route '
        'use-peer-dns disabled comment', 'interface-port request'),
    'dhcpv6-pools': PolicyTable('ipv6/pool', 'name prefix prefix-length comment', 'name prefix prefix-length'),
    'dhcpv6-servers': PolicyTable(
        'ipv6/dhcp-server', 'name interface-port prefix-pool address-pool lease-time rapid-commit disabled comment',
        'name interface-port'),
    'dhcpv6-relays': PolicyTable('ipv6/dhcp-relay', 'name interface-port dhcp-server link-address disabled comment',
                                 'name interface-port dhcp-server'),
    'dns-settings': PolicyTable('ip/dns', 'servers allow-remote-requests cache-size cache-max-ttl', '', singleton=True),
    'ntp-client-settings': PolicyTable('system/ntp/client', 'enabled mode', '', singleton=True),
    'ntp-server-settings': PolicyTable('system/ntp/server', 'enabled use-local-clock local-clock-stratum', '',
                                        singleton=True),
    'ntp-peers': PolicyTable(
        'system/ntp/client/servers', 'address min-poll max-poll iburst disabled comment', 'address'),
}
MPLS_POLICY_TABLES = {
    'vrfs': PolicyTable('ip/vrf', 'name vrf-ports disabled comment', 'name vrf-ports', True),
    'mpls-interfaces': PolicyTable('mpls/interface', 'interface-port mpls-mtu', 'interface-port mpls-mtu'),
    'ldp-instances': PolicyTable('mpls/ldp', 'afi lsr-id transport-addresses disabled comment',
                                 'afi lsr-id transport-addresses'),
    'ldp-interfaces': PolicyTable('mpls/ldp/interface', 'interface-port accept-dynamic-neighbors disabled comment',
                                  'interface-port'),
    'bgp-vpls': PolicyTable(
        'routing/bgp/vpls', 'name rd site-id import-route-targets export-route-targets pw-type pw-l2mtu '
        'pw-control-word bridge bridge-horizon disabled comment',
        'name rd site-id import-route-targets export-route-targets pw-type bridge'),
    'bgp-vpn': PolicyTable(
        'routing/bgp/vpn', 'name instance vrf route-distinguisher label-allocation-policy import.route-targets '
        'export.route-targets export.redistribute export.filter-chain disabled comment',
        'name instance vrf route-distinguisher label-allocation-policy import.route-targets '
        'export.route-targets export.redistribute'),
    'ipv6-nd': PolicyTable(
        'ipv6/nd', 'interface-port ra-interval ra-lifetime advertise-dns managed-address-configuration '
        'other-configuration disabled comment', 'interface-port'),
    'ipv6-nd-prefixes': PolicyTable(
        'ipv6/nd/prefix', 'interface-port prefix on-link autonomous preferred-lifetime valid-lifetime disabled comment',
        'interface-port prefix'),
}
ROUTING_PROTOCOL_TABLES = {
    'route-filters': PolicyTable('routing/filter/rule', 'chain rule disabled comment', 'chain rule', True),
    'ospf-instances': PolicyTable(
        'routing/ospf/instance', 'name version router-id in-filter-chain out-filter-chain disabled comment',
        'name version router-id'),
    'ospf-areas': PolicyTable('routing/ospf/area', 'name instance area-id type disabled comment', 'name instance area-id'),
    'ospf-interface-templates': PolicyTable(
        'routing/ospf/interface-template', 'area ospf-port type cost passive disabled comment', 'area ospf-port'),
    'bgp-instances': PolicyTable('routing/bgp/instance', 'name as router-id disabled comment', 'name as router-id'),
    'bgp-connections': PolicyTable(
        'routing/bgp/connection',
        'name instance local.address local.role remote.address remote.as afi input.filter output.filter-chain '
        'output.network disabled comment',
        'name instance local.address local.role remote.address remote.as afi'),
    **MPLS_POLICY_TABLES,
}
ROUTING_POLICY_TABLES = {
    'routes-ipv4': PolicyTable('ip/route', ROUTE_FIELDS, 'dst-address gateway'),
    'routes-ipv6': PolicyTable('ipv6/route', ROUTE_FIELDS, 'dst-address gateway'),
    'routing-tables': PolicyTable('routing/table', 'name fib', 'name fib', allow_update=False),
    'routing-rules': PolicyTable(
        'routing/rule', 'action table src-address dst-address interface-port min-prefix disabled comment',
        'action', True, 'lookup lookup-only-in-table drop unreachable'),
    **ROUTING_PROTOCOL_TABLES,
}
POLICY_TABLES = {
    **{
        f'{kind}-{family}': PolicyTable(
            f'{menu}/firewall/{kind}', f'{POLICY_MATCH} {fields}'.strip(), 'chain action', True, actions)
        for family, menu in (('ipv4', 'ip'), ('ipv6', 'ipv6'))
        for kind, fields, actions in (
            ('filter', 'connection-state reject-with',
             'accept drop reject log jump return fasttrack-connection'),
            ('nat', 'connection-state to-addresses to-ports',
             'accept jump return log masquerade src-nat dst-nat redirect netmap'),
            ('mangle', 'connection-state passthrough new-packet-mark new-connection-mark new-routing-mark new-dscp',
             'accept drop log jump return mark-packet mark-connection mark-routing change-dscp'),
            ('raw', '', 'accept drop log jump return notrack'),
        )
    },
    'address-list-ipv4': PolicyTable('ip/firewall/address-list', 'list address comment disabled', 'list address'),
    'address-list-ipv6': PolicyTable('ipv6/firewall/address-list', 'list address comment disabled', 'list address'),
    'simple-queues': PolicyTable(
        'queue/simple', 'name target parent max-limit limit-at priority queue packet-marks comment disabled',
        'name target', True),
    'queue-tree': PolicyTable(
        'queue/tree', 'name parent parent-port packet-mark max-limit limit-at priority queue comment disabled', 'name'),
    'queue-types': PolicyTable(
        'queue/type', 'name kind pfifo-limit bfifo-limit pcq-classifier pcq-rate pcq-limit pcq-total-limit', 'name kind'),
    **ROUTING_POLICY_TABLES,
    **NETWORK_SERVICE_TABLES,
    **WIFI_POLICY_TABLES,
}
POLICY_PORTS = {'in-port': 'in-interface', 'out-port': 'out-interface', 'parent-port': 'parent',
                'interface-port': 'interface', 'ospf-port': 'interfaces'}
POLICY_PORT_LISTS = {'vrf-ports': 'interfaces', 'listen-ports': 'interfaces', 'discovery-ports': 'discovery-interfaces'}
MPLS_NUMBERS = {
    'mpls-mtu': (576, 65535), 'site-id': (1, 65535), 'pw-l2mtu': (576, 65535), 'bridge-horizon': (1, 4294967294),
}
MPLS_BOOLEANS = frozenset({
    'accept-dynamic-neighbors', 'managed-address-configuration', 'other-configuration', 'on-link', 'autonomous',
})
NETWORK_SERVICE_BOOLEANS = frozenset({
    'add-default-route', 'use-peer-dns', 'use-peer-ntp', 'rapid-commit', 'allow-remote-requests',
    'enabled', 'use-local-clock', 'iburst',
})
NETWORK_SERVICE_NUMBERS = {
    'default-route-distance': (1, 255), 'pool-prefix-length': (1, 128), 'prefix-length': (1, 128),
    'cache-size': (64, 65536), 'local-clock-stratum': (1, 15), 'min-poll': (3, 17), 'max-poll': (3, 17),
}
NETWORK_SERVICE_DEFAULTS = {
    'dhcp-clients': {'allow-reconfigure': 'false', 'check-gateway': 'none', 'default-route-tables': 'default',
                     'dhcp-options': 'hostname,clientid', 'use-broadcast': 'both'},
    'dhcp-static-leases': {'address-lists': '', 'agent-circuit-id': '', 'agent-remote-id': '', 'blocked': 'false',
                           'dhcp-option': '', 'radius': 'false'},
    'dhcp-relays': {'add-relay-info': 'false', 'delay-threshold': 'none', 'dhcp-server-vrf': 'main',
                    'local-address-as-src-ip': 'false'},
    'dhcpv6-clients': {'accept-prefix-without-address': 'true', 'allow-reconfigure': 'false',
                       'check-gateway': 'none', 'default-route-tables': 'default', 'dhcp-options': 'fqdn',
                       'prefix-address-lists': '', 'prefix-hint': '::/0', 'validate-server-duid': 'true'},
    'dhcpv6-servers': {'add-dns-entries-suffix': 'lan', 'address-lists': '', 'dhcp-option': '',
                       'ignore-ia-na-bindings': 'false', 'preference': '255', 'route-distance': '1',
                       'use-radius': 'no', 'use-reconfigure': 'false'},
    'dhcpv6-relays': {'delay-threshold': 'none', 'dhcp-options': 'client_mac', 'store-relayed-bindings': 'false'},
    'ntp-peers': {'auth-key': 'none'},
}
NETWORK_SERVICE_RUNTIME = {
    'dhcp-clients': 'name status address actual-address gateway dhcp-server primary-dns secondary-dns '
                    'primary-ntp secondary-ntp expires-after domain',
    'dhcp-static-leases': 'active-agent-circuit-id active-agent-circuit-id-ascii active-agent-remote-id '
                          'active-agent-remote-id-ascii active-address active-mac-address active-server '
                          'active-client-id age class-id host-name last-seen src-mac-address status expires-after '
                          'reconfigure-key reconfigure-last-sent reconfigure-status',
    'dhcpv6-clients': 'status address prefix dhcp-server-v6 duid iaid primary-dns secondary-dns expires-after',
    'dhcpv6-pools': 'actual-prefix inactive',
    'dhcpv6-servers': 'duid',
    'ntp-peers': 'resolved-address status offset delay jitter stratum',
}
NETWORK_SERVICE_PORT_TABLES = frozenset({
    'dhcp-clients', 'dhcp-relays', 'dhcpv6-clients', 'dhcpv6-servers', 'dhcpv6-relays',
})
NETWORK_SERVICE_UNSET = {
    'dhcp-static-leases': {'server', 'lease-time'},
    'dhcpv6-clients': {'pool-name', 'pool-prefix-length'},
    'dhcpv6-servers': {'prefix-pool', 'address-pool'},
}
TARGET_FIELDS = frozenset({'import.route-targets', 'export.route-targets', 'import-route-targets', 'export-route-targets'})
POLICY_RUNTIME_FIELDS = frozenset({
    '.id', '.about', '.nextid', 'dynamic', 'invalid', 'default', 'builtin', 'managed',
    'bytes', 'packets', 'rate', 'packet-rate', 'queued-bytes', 'queued-packets', 'dropped',
    'pcq-queues', 'total-bytes', 'total-packets', 'total-rate', 'total-packet-rate',
    'total-queued-bytes', 'total-queued-packets', 'total-dropped', 'creation-time',
})
POLICY_DEFAULT_FIELDS = {
    'simple-queues': 'burst-limit burst-threshold burst-time bucket-size dst time total-queue total-max-limit '
                     'total-limit-at total-priority total-burst-limit total-burst-threshold total-burst-time '
                     'total-bucket-size',
    'queue-tree': 'burst-limit burst-threshold burst-time bucket-size',
    'queue-types': 'pcq-burst-rate pcq-burst-threshold pcq-burst-time pcq-src-address-mask pcq-dst-address-mask '
                   'pcq-src-address6-mask pcq-dst-address6-mask mq-pfifo-limit sfq-perturb sfq-allot '
                   'red-limit red-min-threshold red-max-threshold red-burst red-avg-packet',
    'address-list-ipv6': 'timeout',
    'address-list-ipv4': 'timeout',
}
ROUTE_STATUS_FIELDS = frozenset({
    'active', 'inactive', 'immediate-gw', 'static', 'ecmp', 'hw-offloaded', 'local-address', 'transit-capable',
})
ROUTING_NUMBERS = {
    'distance': (1, 255), 'scope': (0, 254), 'target-scope': (0, 254), 'min-prefix': (0, 128),
}
ROUTING_RULE_SELECTORS = frozenset({'src-address', 'dst-address', 'interface', 'min-prefix', 'table'})
ROUTING_PROTOCOL_ENUMS = {
    ('ospf-instances', 'version'): ('2', '3'),
    ('ospf-areas', 'type'): ('default', 'stub', 'nssa'),
    ('ospf-interface-templates', 'type'): ('broadcast', 'ptp', 'ptmp', 'nbma'),
    ('bgp-connections', 'local.role'): ('ebgp', 'ibgp', 'ibgp-rr'),
}
ROUTING_PROTOCOL_NAMES = frozenset({
    'name', 'chain', 'area', 'instance', 'in-filter-chain', 'out-filter-chain',
    'input.filter', 'output.filter-chain', 'output.network',
})
ROUTING_PROTOCOL_DEFAULTS = {
    'ospf-instances': {'vrf': 'main'},
    'ospf-interface-templates': {'instance-id': '0', 'priority': '128', 'hello-interval': '10s',
                                 'dead-interval': '40s', 'retransmit-interval': '5s', 'transmit-delay': '1s'},
    'bgp-connections': {'routing-table': 'main'},
    'ipv6-nd': {'advertise-mac-address': 'true', 'hop-limit': 'unspecified', 'mtu': 'unspecified',
                 'ra-delay': '3s', 'ra-preference': 'medium', 'reachable-time': 'unspecified',
                 'retransmit-interval': 'unspecified'},
    'ipv6-nd-prefixes': {'6to4-interface': 'none', 'dhcp6-pd-preferred': 'false'},
}
POLICY_PARENTS = {
    'ospf-areas': (('ospf-instances', 'instance'),),
    'ospf-interface-templates': (('ospf-areas', 'area'),),
    'bgp-connections': (('bgp-instances', 'instance'),),
    'bgp-vpn': (('bgp-instances', 'instance'), ('vrfs', 'vrf')),
    'dhcpv6-servers': (('dhcpv6-pools', 'prefix-pool'), ('dhcpv6-pools', 'address-pool')),
    'wifi-configurations': WIFI_PROFILE_REFERENCES,
    'wifi-provisioning': (('wifi-configurations', 'master-configuration'), ('wifi-configurations', 'slave-configurations')),
    'wifi-cap-client': (('wifi-datapaths', 'slaves-datapath'),),
}
ROUTING_PROTOCOL_UNSET = {
    'ospf-instances': {'in-filter-chain', 'out-filter-chain'},
    'bgp-connections': {'input.filter', 'output.filter-chain', 'output.network'},
    'bgp-vpn': {'export.filter-chain'},
    'bgp-vpls': {'bridge-horizon'},
}


def policy_fields(resource):
    fields = set(POLICY_TABLES[resource].fields.split())
    return fields | {POLICY_PORTS[key] for key in fields if key in POLICY_PORTS} | {
        POLICY_PORT_LISTS[key] for key in fields if key in POLICY_PORT_LISTS}


def policy_record_id(value):
    return isinstance(value, str) and re.fullmatch(r'\*[0-9a-fA-F]{1,16}', value) is not None


def policy_step(item):
    resource, values = item['resource'], item['values']
    table = POLICY_TABLES[resource]
    action = item.get('action', 'add')
    if table.singleton and (action != 'update' or item.get('recordId') != 'settings'):
        raise ValueError('Укажите действие update и recordId settings')
    expected_keys = {'resource', 'action', 'values', 'recordId', 'before'}
    if (set(item) - expected_keys or not isinstance(values, dict) or set(values) - set(table.fields.split())
            or action not in ('add', 'update', 'remove', 'move')
            or (action == 'add') != ('recordId' not in item)
            or 'recordId' in item and not table.singleton and not policy_record_id(item['recordId'])
            or action in ('remove', 'move') and values
            or action == 'update' and not values):
        raise ValueError('Укажите действие, ID записи и поддерживаемые поля таблицы политики')
    if ('before' in item and (not table.ordered or action not in ('add', 'move')
                              or item['before'] is not None and not policy_record_id(item['before']))
            or action == 'move' and 'before' not in item):
        raise ValueError('Укажите ID записи для вставки перед ней или null для конца таблицы')
    if action == 'add' and not set(table.required.split()) <= values.keys():
        raise ValueError('Заполните обязательные поля записи')
    if {'parent', 'parent-port'} <= values.keys():
        raise ValueError('Укажите родительскую очередь или порт данных')
    if resource == 'queue-types' and action == 'update' and 'kind' in values:
        raise ValueError('Выберите существующий тип очереди или создайте новый алгоритм')
    if not table.allow_update and action == 'update':
        raise ValueError('Для таблицы маршрутизации доступны создание и удаление')
    result = {}
    for key, value in values.items():
        if key in POLICY_PORTS:
            if type(value) is not int or not 1 <= value <= MAX_CHR_PORTS:
                raise ValueError('Укажите номер порта данных CHR')
        elif key in POLICY_PORT_LISTS:
            minimum = 0 if key == 'discovery-ports' else 1
            if (not isinstance(value, list) or not minimum <= len(value) <= MAX_CHR_PORTS
                    or any(type(port) is not int or not 1 <= port <= MAX_CHR_PORTS for port in value)
                    or len(value) != len(set(value))):
                raise ValueError('Укажите уникальные номера портов данных CHR')
        elif resource == 'route-filters' and key == 'rule':
            value = compile_route_filter(value)
        elif (key in ('disabled', 'log', 'passthrough', 'fib', 'passive') or key in MPLS_BOOLEANS
              or key in NETWORK_SERVICE_BOOLEANS or resource == 'wifi-datapaths' and key == 'client-isolation'):
            if type(value) is not bool:
                raise ValueError(f'Некорректное значение {key}')
            if (resource, key) in (('dhcp-clients', 'add-default-route'), ('wifi-capsman', 'enabled'),
                                    ('wifi-cap-client', 'enabled')):
                value = 'yes' if value else 'no'
            else:
                value = str(value).lower()
        elif key in ('pcq-rate', 'pfifo-limit', 'bfifo-limit', 'new-dscp'):
            limit = 63 if key == 'new-dscp' else 10**10
            if type(value) is not int or not 0 <= value <= limit:
                raise ValueError(f'Некорректное значение {key}')
            value = str(value)
        elif key in ROUTING_NUMBERS and resource in ROUTING_POLICY_TABLES:
            low, high = ROUTING_NUMBERS[key]
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'Некорректное значение {key}')
            value = str(value)
        elif resource in MPLS_POLICY_TABLES and key in MPLS_NUMBERS:
            low, high = MPLS_NUMBERS[key]
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'Некорректное значение {key}')
            value = str(value)
        elif resource in NETWORK_SERVICE_TABLES and key in NETWORK_SERVICE_NUMBERS:
            low, high = NETWORK_SERVICE_NUMBERS[key]
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'Некорректное значение {key}')
            value = str(value)
        elif resource == 'wifi-datapaths' and key == 'vlan-id':
            if type(value) is not int or not 1 <= value <= 4094:
                raise ValueError('Укажите VLAN ID от 1 до 4094')
            value = str(value)
        elif resource in ROUTING_PROTOCOL_TABLES and key in ('as', 'remote.as', 'cost', 'version'):
            low, high = {'as': (1, 4294967294), 'remote.as': (1, 4294967294), 'cost': (1, 65535),
                         'version': (2, 3)}[key]
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'Некорректное значение {key}')
            value = str(value)
        else:
            if not isinstance(value, str) or len(value) > 253 or value and not value.isprintable():
                raise ValueError(f'Некорректное значение {key}')
            if key not in ('comment', 'log-prefix'):
                if resource in WIFI_POLICY_TABLES:
                    value = wifi_policy_text(key, value)
                elif resource in NETWORK_SERVICE_TABLES:
                    value = network_service_text(resource, key, value)
                elif resource in ROUTING_POLICY_TABLES:
                    value = routing_policy_text(resource, key, value)
                else:
                    value = policy_text(resource, key, value)
        result[key] = value
    return {**item, 'action': action, 'values': result}


def wifi_policy_text(key, value):
    if key == 'caps-man-addresses':
        addresses = [service_address(address.strip()) for address in value.split(',')] if value else []
        if len(addresses) != len(set(addresses)):
            raise ValueError('Укажите уникальные адреса менеджеров CAPsMAN')
        return ','.join(addresses)
    if key == 'slaves-datapath' and not value:
        return value
    if key in WIFI_ENUMS and value in WIFI_ENUMS[key]:
        return value
    if key in WIFI_LIST_FIELDS:
        items = value.split(',')
        if len(items) == len(set(items)) and all(item in WIFI_LIST_FIELDS[key] for item in items):
            return value
    if key in ('name', 'bridge', 'security', 'channel', 'datapath', 'master-configuration', 'slave-configurations',
               'slaves-datapath'):
        names = value.split(',') if key == 'slave-configurations' else [value]
        if len(names) == len(set(names)) and all(
                re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', name) and name.casefold() != 'lab-mgmt'
                for name in names):
            return value
    if key == 'ssid' and 1 <= len(value.encode('utf-8')) <= 32:
        return value
    if key == 'frequency' and re.fullmatch(r'[0-9]{4,5}(?:-[0-9]{4,5})?(?:,[0-9]{4,5}(?:-[0-9]{4,5})?)*', value):
        return value
    if key == 'radio-mac' and re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}', value):
        return value.upper()
    raise ValueError(f'Некорректное значение Wi-Fi {key}')


def compile_route_filter(value):
    if (not isinstance(value, dict) or set(value) - {'action', 'prefix', 'minLength', 'maxLength'}
            or value.get('action') not in ('accept', 'reject')):
        raise ValueError('Укажите действие accept или reject и необязательный префикс маршрута')
    action = value['action']
    if 'prefix' not in value:
        if len(value) != 1:
            raise ValueError('Для диапазона длины укажите префикс')
        return f'{action};'
    prefix = value['prefix']
    if not isinstance(prefix, str) or '/' not in prefix:
        raise ValueError('Укажите префикс IPv4 или IPv6 в записи CIDR')
    network = ip_network(prefix)
    if 'minLength' not in value and 'maxLength' not in value:
        return f'if (dst == {network}) {{ {action}; }}'
    first, last = value.get('minLength'), value.get('maxLength')
    if (type(first) is not int or type(last) is not int
            or not network.prefixlen <= first <= last <= network.max_prefixlen):
        raise ValueError('Укажите допустимые minLength и maxLength для префикса')
    condition = f'dst in {network} && dst-len in {first}-{last}' if first < last else f'dst in {network} && dst-len == {first}'
    return f'if ({condition}) {{ {action}; }}'


def route_identifier(value):
    owner, sep, index = value.rpartition(':')
    if not sep or not re.fullmatch(r'[0-9]{1,10}', index):
        raise ValueError('Укажите RD или RT в формате AS:число либо IPv4:число')
    high = 65535
    if '.' in owner:
        owner = str(IPv4Address(owner))
    elif re.fullmatch(r'[0-9]{1,10}', owner) and 1 <= int(owner) <= 4294967295:
        high = 4294967295 if int(owner) <= 65535 else high
        owner = str(int(owner))
    else:
        raise ValueError('Некорректный администратор RD или RT')
    if int(index) > high:
        raise ValueError('Число в RD или RT выходит за допустимые пределы')
    return f'{owner}:{int(index)}'


def mpls_policy_text(resource, key, value):
    if key in ('rd', 'route-distinguisher'):
        return route_identifier(value)
    if key in TARGET_FIELDS:
        targets = [route_identifier(item) for item in value.split(',')]
        if len(targets) > 16 or len(set(targets)) != len(targets):
            raise ValueError('Укажите до 16 уникальных route target через запятую')
        return ','.join(targets)
    if key in ('lsr-id', 'transport-addresses'):
        return routing_protocol_text('ospf-instances', 'router-id', value)
    if key == 'prefix':
        network = ip_network(value)
        if network.version == 6 and 1 <= network.prefixlen <= 128 and not network.is_link_local and not network.is_multicast:
            return str(network)
        raise ValueError('Укажите префикс IPv6 для анонса')
    if key in ('ra-interval', 'ra-lifetime', 'preferred-lifetime', 'valid-lifetime'):
        parts = value.split('-')
        if len(parts) != (2 if key == 'ra-interval' else 1):
            raise ValueError(f'Некорректное время {key}')
        seconds = []
        for part in parts:
            match = re.fullmatch(r'([0-9]{1,7})([smhd])', part)
            if not match:
                raise ValueError(f'Укажите время {key} с единицей s, m, h или d')
            seconds.append(int(match[1]) * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}[match[2]])
        if key == 'ra-interval' and not (3 <= seconds[0] <= seconds[1] <= 1800):
            raise ValueError('Укажите интервал RA от 3 до 1800 секунд')
        if key == 'ra-lifetime' and seconds[0] > 9000:
            raise ValueError('Укажите время жизни маршрутизатора до 9000 секунд')
        return value
    enums = {'afi': ('ip',), 'advertise-dns': ('yes', 'no', 'self'), 'pw-type': ('vpls', 'raw-ethernet', 'tagged-ethernet'),
             'pw-control-word': ('enabled', 'disabled'), 'label-allocation-policy': ('per-vrf', 'per-prefix')}
    if key in enums and value in enums[key]:
        return value
    if key == 'export.redistribute' and set(value.split(',')) <= {'connected', 'static', 'bgp', 'ospf'}:
        return ','.join(sorted(set(value.split(','))))
    if key in ('vrf', 'bridge', 'export.filter-chain') and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', value):
        if value.casefold() not in ('lab-mgmt', 'main'):
            return value
    raise ValueError(f'Некорректное значение {key}')


def duration_seconds(value):
    parts = re.findall(r'([0-9]+)([wdhms])', value)
    if not parts or ''.join(number + unit for number, unit in parts) != value:
        raise ValueError('Некорректное время RouterOS')
    return sum(int(number) * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400, 'w': 604800}[unit] for number, unit in parts)


def service_address(value, family=None, *, unspecified=False):
    address = ip_address(value)
    if (family is not None and address.version != family or address in MANAGEMENT_SUBNET
            or address.is_loopback or address.is_multicast or address.is_link_local
            or address.is_unspecified and not unspecified
            or address.version == 4 and int(address) == 0xffffffff
            or getattr(address, 'ipv4_mapped', None) or getattr(address, 'scope_id', None)):
        raise ValueError('Укажите адрес сети данных подходящего семейства')
    return str(address)


def router_dns_name(value):
    if not isinstance(value, str) or len(value) > 253 or any(
            not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label)
            for label in value.split('.')):
        raise ValueError('Некорректное имя DNS')
    return value.lower()


def probe_vrf(value):
    if not isinstance(value, str) or not VRF_NAME.fullmatch(value) or value.casefold() == 'main':
        raise ValueError('Укажите имя отдельной VRF')
    return value


def netwatch_settings(options):
    host, interval = (options.get(key) for key in ('host', 'interval'))
    kind = options.get('type', 'simple')
    if kind not in NETWATCH_PROBE_TYPES or not isinstance(host, str) or type(interval) is not int or not 10 <= interval <= 3600:
        raise ValueError('Укажите тип Netwatch, цель и интервал от 10 до 3600 секунд')
    if kind == 'dns':
        supported = {'dnsServer', 'recordType'}
        settings = {'host': router_dns_name(host.removesuffix('.')), 'type': kind}
        server = options.get('dnsServer')
        record = options.get('recordType', 'A')
        if not isinstance(server, str) or record not in ('A', 'AAAA'):
            raise ValueError('Укажите IP-адрес DNS-сервера и тип A или AAAA')
        settings.update({'dns-server': service_address(server), 'record-type': record})
    else:
        supported = {'sourceAddress', 'vrf'}
        host = service_address(host)
        settings = {'host': host, 'type': kind}
        if 'vrf' in options:
            settings['host'] = f"{host}@{probe_vrf(options['vrf'])}"
        if 'sourceAddress' in options:
            source = options['sourceAddress']
            if not isinstance(source, str):
                raise ValueError('Укажите IP-адрес источника')
            settings['src-address'] = service_address(source, ip_address(host).version)
        if kind in ('tcp-conn', 'http-get', 'https-get'):
            supported.add('port')
            port = options.get('port', {'http-get': 80, 'https-get': 443}.get(kind))
            if type(port) is not int or not 1 <= port <= 65535:
                raise ValueError('Укажите порт от 1 до 65535')
            settings['port'] = port
        if kind in ('http-get', 'https-get'):
            supported.add('httpCodes')
            codes = options.get('httpCodes')
            if 'httpCodes' in options:
                if (not isinstance(codes, list) or not 1 <= len(codes) <= 16
                        or any(type(code) is not int or not 100 <= code <= 599 for code in codes)
                        or len(codes) != len(set(codes))):
                    raise ValueError('Укажите до 16 разных кодов HTTP от 100 до 599')
                settings['http-codes'] = ','.join(str(code) for code in sorted(codes))
        if kind == 'https-get':
            settings['check-certificate'] = True
    if options.keys() - ({'type', 'host', 'interval'} | supported):
        raise ValueError('Укажите только поля выбранного типа Netwatch')
    return {**settings, 'interval': f'{interval}s', 'timeout': '1s', 'startup-delay': '1s'}


def netwatch_wan_rows(rows):
    groups = {}
    for row in rows:
        _, separator, vrf = row.get('host', '').rpartition('@')
        if separator and vrf != 'main' and row.get('type') != 'dns':
            groups.setdefault(vrf, []).append(row)
    summary = []
    for vrf, checks in sorted(groups.items()):
        states = {row.get('status') for row in checks if row.get('disabled') not in ('true', True)}
        if 'up' in states and 'down' in states:
            status = 'partial'
        elif not states:
            status = 'disabled'
        elif len(states) != 1 or not states <= {'up', 'down'}:
            status = 'unknown'
        else:
            status, = states
        summary.append({'vrf': vrf, 'status': status, 'checks': checks})
    return summary


def network_service_text(resource, key, value):
    family = 6 if resource.startswith('dhcpv6-') else 4
    if key in ('dhcp-server', 'servers'):
        if key == 'servers' and not value:
            return ''
        addresses = [service_address(item, None if key == 'servers' else family) for item in value.split(',')]
        if len(addresses) > 8 or len(addresses) != len(set(addresses)):
            raise ValueError('Укажите до восьми уникальных адресов через запятую')
        return ','.join(addresses)
    if key in ('local-address', 'link-address'):
        return service_address(value, family, unspecified=True)
    if key == 'address' and resource == 'ntp-peers':
        try:
            ip_address(value)
        except ValueError:
            labels = value.removesuffix('.').split('.')
            if (not labels[-1].isdigit()
                    and all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', item) for item in labels)):
                return value.removesuffix('.').lower()
            raise ValueError('Укажите имя или IP-адрес NTP-сервера') from None
        return service_address(value)
    if key == 'address':
        return service_address(value, family)
    if key == 'mac-address':
        if (re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}', value)
                and not int(value[:2], 16) & 1 and int(value.replace(':', ''), 16)):
            return value.upper()
        raise ValueError('Укажите MAC-адрес клиента')
    if key == 'prefix':
        network = ip_network(value)
        if network.version == 6 and network.prefixlen and not network.is_link_local and not network.is_multicast:
            return str(network)
        raise ValueError('Укажите префикс IPv6 для пула')
    if key in ('lease-time', 'cache-max-ttl') and 1 <= duration_seconds(value) <= 365 * 86400:
        return value
    if key in ('name', 'server', 'pool-name', 'prefix-pool', 'address-pool'):
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', value) and value.casefold() != 'lab-mgmt':
            return value
    if key == 'mode' and value in ('unicast', 'broadcast', 'multicast', 'manycast'):
        return value
    if key == 'request' and value in ('address', 'prefix', 'address,prefix', 'prefix,address'):
        return ','.join(sorted(value.split(',')))
    raise ValueError(f'Некорректное значение {key}')


def routing_protocol_text(resource, key, value):
    choices = ROUTING_PROTOCOL_ENUMS.get((resource, key))
    if choices is not None and value in choices:
        return value
    if key in ROUTING_PROTOCOL_NAMES and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', value):
        if value.casefold() != 'lab-mgmt' and (key != 'name' or value.casefold() not in ('default', 'main')):
            return value
    if key == 'area-id':
        return str(IPv4Address(value))
    if key in ('router-id', 'local.address', 'remote.address'):
        host, separator, mask = value.partition('/')
        address = IPv4Address(host) if key == 'router-id' else ip_address(host)
        if separator and (key != 'remote.address' or mask != str(address.max_prefixlen)):
            raise ValueError('Укажите один адрес BGP-соседа')
        if (address in MANAGEMENT_SUBNET or address.is_loopback or address.is_unspecified
                or address.is_multicast or address.is_link_local
                or getattr(address, 'ipv4_mapped', None) or getattr(address, 'scope_id', None)):
            raise ValueError('Укажите адрес сети данных CHR')
        return str(address)
    if resource == 'bgp-connections' and key == 'afi':
        families = value.split(',')
        if set(families) <= {'ip', 'ipv6', 'l2vpn', 'vpnv4'} and len(families) == len(set(families)):
            return ','.join(sorted(families))
    if resource in MPLS_POLICY_TABLES:
        return mpls_policy_text(resource, key, value)
    raise ValueError(f'Некорректное значение {key}')


def routing_policy_text(resource, key, value):
    if resource in ROUTING_PROTOCOL_TABLES:
        return routing_protocol_text(resource, key, value)
    family = 6 if resource == 'routes-ipv6' else 4
    if key in ('src-address', 'dst-address'):
        if resource == 'routing-rules' and value == '':
            return ''
        network = ip_network(value, strict=resource != 'routing-rules')
        if resource != 'routing-rules' and network.version != family:
            raise ValueError('Укажите префикс соответствующего семейства')
        return str(network)
    if key == 'gateway':
        host, separator, table = value.partition('@')
        address = ip_address(host)
        if (address.version != family or address in MANAGEMENT_SUBNET or address.is_loopback
                or address.is_multicast or address.is_unspecified or address.is_link_local
                or getattr(address, 'ipv4_mapped', None)):
            raise ValueError('Укажите шлюз сети данных соответствующего семейства')
        if separator:
            table = routing_policy_text(resource, 'routing-table', table)
            if table != 'main':
                raise ValueError('Для шлюза доступна таблица main')
        return f'{address}{separator}{table}'
    if key == 'action' and value in ROUTING_POLICY_TABLES[resource].actions.split():
        return value
    if key == 'check-gateway' and value in ('none', 'ping', 'arp', 'bfd'):
        return value
    if key in ('name', 'table', 'routing-table'):
        if (re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', value)
                and value.casefold() != 'lab-mgmt' and (key != 'name' or value.casefold() != 'main')):
            return value
    raise ValueError(f'Некорректное значение {key}')


def policy_text(resource, key, value):
    table = POLICY_TABLES[resource]
    if key in ('src-address', 'dst-address', 'address', 'target', 'to-addresses'):
        if value == '' and key in ('src-address', 'dst-address', 'to-addresses'):
            return value
        parts = value.split(',') if key == 'target' else [value]
        family = 6 if resource.endswith('ipv6') else 4
        normalized = []
        for part in parts:
            inverted = part.startswith('!') and key in ('src-address', 'dst-address')
            clean = part[1:] if inverted else part
            if key == 'to-addresses':
                address = ip_address(clean)
                if address.version != family or address in MANAGEMENT_SUBNET:
                    raise ValueError('Укажите адрес трансляции вне сети управления')
                normalized.append(str(address))
                continue
            network = ip_network(clean, strict=False)
            if key != 'target' and network.version != family or key == 'target' and (
                    not network.prefixlen or network.overlaps(MANAGEMENT_SUBNET)):
                raise ValueError('Укажите адрес подходящего семейства вне сети управления')
            normalized.append(('!' if inverted else '') + str(network))
        return ','.join(normalized)
    if key == 'action':
        valid = value in table.actions.split()
    elif key == 'protocol':
        valid = value in ('', 'tcp', 'udp', 'icmp', 'icmpv6', 'ipv6-icmp', 'gre', 'esp', 'ah', 'sctp', 'ospf') or (
            re.fullmatch(r'[0-9]{1,3}', value) and int(value) <= 255)
        if value == 'icmpv6':
            return 'ipv6-icmp'
        if valid and value.isdigit():
            return {1: 'icmp', 6: 'tcp', 17: 'udp', 47: 'gre', 50: 'esp', 51: 'ah', 58: 'ipv6-icmp',
                    89: 'ospf', 132: 'sctp'}.get(int(value), str(int(value)))
    elif key in ('src-port', 'dst-port', 'to-ports'):
        valid = value == '' or re.fullmatch(r'[0-9]{1,5}(?:-[0-9]{1,5})?(?:,[0-9]{1,5}(?:-[0-9]{1,5})?)*', value)
        if valid and value:
            valid = all(0 <= int(pair[0]) <= int(pair[-1]) <= 65535
                        for item in value.split(',') if (pair := item.split('-')))
    elif key in ('max-limit', 'limit-at', 'priority'):
        components = value.split('/')
        valid = len(components) == (2 if resource == 'simple-queues' else 1) and all(
            re.fullmatch(r'[1-8]' if key == 'priority' else r'[0-9]{1,12}', part) for part in components)
    elif key in ('pcq-limit', 'pcq-total-limit'):
        value = value.removesuffix('KiB')
        valid = re.fullmatch(r'[1-9][0-9]{0,5}', value)
    elif key == 'pcq-classifier':
        valid = value == '' or set(value.split(',')) <= {'src-address', 'dst-address', 'src-port', 'dst-port'}
    elif key == 'kind':
        valid = value in ('pfifo', 'bfifo', 'pcq', 'fq-codel', 'cake', 'sfq', 'red', 'codel', 'mq-pfifo')
    elif key == 'connection-state':
        valid = value == '' or set(value.split(',')) <= {'new', 'established', 'related', 'invalid', 'untracked'}
    elif key in ('queue', 'packet-marks', 'packet-mark'):
        parts = value.split('/' if key == 'queue' else ',')
        valid = (key != 'queue' or len(parts) == (2 if resource == 'simple-queues' else 1)) and all(
            re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', part) for part in parts)
        if key in ('packet-marks', 'packet-mark') and value == '':
            valid = True
    else:
        valid = (value == '' and key not in ('chain', 'name', 'list', 'parent')
                 or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,62}', value) and value.lower() != 'lab-mgmt')
    if not valid:
        raise ValueError(f'Некорректное значение {key}')
    return value


ROUTER_CONFIG_VIEWS = {
    'identity': 'name',
    'ethernet': 'name disabled mtu arp comment orig-mac-address',
    'interface-lists': 'name include exclude comment',
    'interface-list-members': 'list interface dynamic disabled comment',
    'bridges': 'name disabled protocol-mode vlan-filtering mtu',
    'bridge-ports': 'bridge interface pvid frame-types ingress-filtering disabled',
    'bridge-vlans': 'bridge vlan-ids tagged untagged dynamic disabled comment',
    'interface-bonding': 'name slaves mode link-monitoring disabled comment',
    'vlans': 'name interface vlan-id mtu disabled',
    'ipv4-addresses': 'address network interface disabled dynamic',
    'ipv6-addresses': 'address interface disabled advertise dynamic',
    'static-routes': 'dst-address gateway routing-table distance disabled static',
    'ipv6-routes': 'dst-address gateway routing-table distance disabled static',
    'routing-tables': 'name fib disabled',
    'routing-rules': 'src-address dst-address interface routing-mark action table disabled',
    'vrf': 'name interfaces',
    'dhcp-servers': 'name interface address-pool lease-time disabled',
    'dhcp-networks': 'address gateway dns-server domain netmask',
    'ip-pools': 'name ranges next-pool',
    'dns': 'servers allow-remote-requests cache-size',
    'dns-records': 'name type address cname ttl disabled dynamic',
    'firewall-ipv4': 'chain action protocol src-address dst-address in-interface out-interface disabled dynamic',
    'firewall-ipv6': 'chain action protocol src-address dst-address in-interface out-interface disabled dynamic',
    'nat': 'chain action protocol src-address dst-address to-addresses to-ports disabled dynamic',
    'mangle': 'chain action protocol src-address dst-address disabled dynamic',
    'ntp-servers': 'address min-poll max-poll iburst',
    'vrrp': 'name interface vrid priority interval disabled',
    'wireguard-interfaces': 'name listen-port mtu public-key disabled',
    'wireguard-peers': 'interface public-key allowed-address endpoint-address endpoint-port persistent-keepalive disabled',
    'ipsec-profiles': 'name enc-algorithm hash-algorithm dh-group nat-traversal',
    'ipsec-proposals': 'name auth-algorithms enc-algorithms pfs-group lifetime disabled',
    'ipsec-peers': 'name address local-address profile exchange-mode passive disabled',
    'ipsec-identities': 'peer auth-method certificate remote-certificate match-by generate-policy disabled dynamic',
    'ipsec-policies': 'peer src-address dst-address proposal tunnel action template disabled dynamic',
    'ppp-profiles': 'name local-address remote-address use-encryption only-one change-tcp-mss',
    'ppp-accounts': 'name service profile local-address remote-address disabled',
    'pppoe-servers': 'service-name interface default-profile authentication disabled',
}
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


# Version boundaries documented in MikroTik's release notes. Do not copy RSC
# arguments into MCP history: startup scripts can contain credentials.
RSC_CHANGES = (
    ((7, 13), '/interface wifiwave2', None, '/interface wifi',
     'https://help.mikrotik.com/docs/spaces/ROS/pages/224559120/WiFi'),
    ((7, 20), '/interface vxlan', 'vrf', 'vtep-vrf', 'https://cdn.mikrotik.com/routeros/7.20/CHANGELOG'),
    ((7, 25), '/interface bridge', 'last-member-interval', 'last-member-query-interval',
     'https://cdn.mikrotik.com/routeros/7.25/CHANGELOG'),
    ((7, 25), '/interface dot1x server', 'reauth-timeout', 'reauth-period',
     'https://cdn.mikrotik.com/routeros/7.25/CHANGELOG'),
)


def upgrade_compatibility(source, current, target):
    before = tuple(map(int, current.split('.')[:2]))
    after = tuple(map(int, target.split('.')[:2]))
    report = {'source': 'startup.rsc', 'from': current, 'to': target,
              'changes': [], 'unverifiedLines': [], 'unverifiedCount': 0, 'unverified': []}
    try:
        for item in statements(source):
            text = item.text.strip()
            if not text or text.startswith('#'):
                continue
            keys = {attr['key'] for attr in attributes(item.text)}
            matched = False
            for boundary, menu, key, replacement, link in RSC_CHANGES:
                if not before < boundary <= after:
                    continue
                if key is None:
                    if item.menu != menu and not item.menu.startswith(menu + ' '):
                        continue
                elif item.menu != menu or key not in keys:
                    continue
                matched = True
                keys.discard(key)
                report['changes'].append({'line': item.line, 'menu': menu, 'property': key,
                                          'replacement': replacement, 'reference': link})
            if not matched or keys:
                report['unverifiedCount'] += 1
                if len(report['unverifiedLines']) < 100:
                    report['unverifiedLines'].append(item.line)
                    report['unverified'].append({'line': item.line, 'menu': item.menu, 'verb': item.verb,
                                                 'properties': sorted(keys)[:32]})
    except RscError:
        report['incomplete'] = True
    return report


def script_parts(source, *, include_context=False):
    source = normalize_rsc(source).rstrip()
    def part(line, text, prefix_lines):
        return (line, text, prefix_lines) if include_context else (line, text)

    if len(source.encode('utf-8')) <= IMPORT_PART_SIZE:
        return [part(1, source + '\n', 0)]
    source += '\n'
    parts = []
    buffer = ''
    length = 0
    first_line = 1
    prefix_lines = 0
    for item in statements(source):
        command = item.text.lstrip()
        if re.match(r'(?:\.\.(?:\s|$)|:(?:local|global)\b)', command):
            raise RscError(f'Строка {item.line} требует общего контекста. Скачайте экспорт целиком')
        size = len(item.text.encode('utf-8'))
        if length + size >= IMPORT_PART_SIZE:
            if buffer.strip():
                parts.append(part(first_line, buffer.rstrip() + '\n', prefix_lines))
            prefix = item.context + '\n' if item.context != '/' else ''
            buffer, length, first_line = prefix, len(prefix.encode('utf-8')), item.line
            prefix_lines = bool(prefix)
        if length + size >= IMPORT_PART_SIZE:
            raise RscError(f'Команда в строке {item.line} слишком велика для импорта по частям')
        buffer += item.text
        length += size
    if buffer.strip():
        parts.append(part(first_line, buffer.rstrip() + '\n', prefix_lines))
    return parts


def quote_rsc_file(source):
    escapes = {9: r'\t', 10: r'\n', 34: r'\"', 36: r'\$', 92: r'\\'}
    return ''.join(escapes.get(byte, chr(byte) if 32 <= byte < 127 else f'\\{byte:02X}')
                   for byte in source.encode('utf-8'))


class StartupImportError(RuntimeError):
    def __init__(self, output):
        lines = output.splitlines()
        diagnostics = [line.strip().removeprefix('LAB-START-ERROR=') for line in lines if line.lstrip().lower().startswith(
            ('lab-start-error=', 'failure', 'expected', 'syntax', 'bad command', 'script error', 'input does not match'))]
        message = diagnostics[-1] if diagnostics else ''
        reported = re.search(r'\bline (\d{1,6}) column \d{1,6}\b', message, re.I)
        markers = [line for line in lines if re.fullmatch(r'#line \d{1,6}', line.strip())]
        self.line = int(reported[1]) if reported else int(markers[-1].split()[1]) if markers else None
        # A diagnostic can echo arguments, so only expose recognized error categories.
        categories = ('bad command name', 'expected end of command', 'syntax error', 'already have such entry',
                      'already have interface with such name',
                      'input does not match any value', 'no such item', 'invalid value', 'permission denied')
        self.reason = next((category for category in categories if category in message.lower()), 'import failed')
        super().__init__(self.reason)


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


DRAFT_NETWORK_FIELDS = {
    '/interface ethernet': 'name mtu arp disabled',
    '/interface bridge': 'name mtu arp protocol-mode vlan-filtering pvid ingress-filtering frame-types disabled',
    '/interface bridge port': 'bridge interface pvid ingress-filtering frame-types edge disabled',
    '/interface bridge vlan': 'bridge vlan-ids tagged untagged disabled',
    '/interface vlan': 'name interface vlan-id mtu arp use-service-tag disabled',
    '/interface list': 'name include exclude',
    '/interface list member': 'list interface disabled',
    '/ip address': 'address interface network disabled',
    '/ipv6 address': 'address interface advertise eui-64 no-dad disabled',
    '/ip route': 'dst-address gateway distance routing-table scope target-scope disabled',
    '/ipv6 route': 'dst-address gateway distance routing-table scope target-scope disabled',
    '/routing table': 'name fib disabled',
    '/ip vrf': 'name interfaces',
}
DRAFT_VALUE = r'(?:"[\w .:/,%!@+*=-]{1,255}"|[\w.:/,%!@+*=-]{1,255})'
DRAFT_ARGUMENT = re.compile(rf'\s+([a-z][a-z0-9-]*)=({DRAFT_VALUE})(?=\s|$)', re.ASCII)
DRAFT_ETHERNET = re.compile(rf'\s+\[\s*find\s+(?:where\s+)?default-name=({DRAFT_VALUE})\s*\]', re.ASCII)


def adapt_draft_rsc(source, ports, mapping):
    """Adapt a static network subset without retaining opaque commands or their arguments."""
    commands, excluded = [], []
    for item in statements(normalize_rsc(source)):
        text = re.sub(r'\\\n[ \t]*', ' ', item.text.strip().removesuffix(';'))
        if not text or text.startswith('#') or not item.verb and text.startswith('/') and text == item.menu:
            continue
        fields = DRAFT_NETWORK_FIELDS.get(item.menu, '').split()
        prefix = item.menu + ' ' + item.verb if text.startswith('/') else item.verb
        rest = text[len(prefix):] if text.startswith(prefix) else ''
        ethernet = item.menu == '/interface ethernet'
        selector = DRAFT_ETHERNET.match(rest) if ethernet else None
        if not fields or (ethernet and (item.verb != 'set' or not selector)) or (not ethernet and item.verb != 'add'):
            excluded.append({'line': item.line, 'kind': 'hardware' if belongs(item.menu, HARDWARE_MENUS) else 'unsupported'})
            continue
        tail = rest[selector.end():] if selector else rest
        args, extra, names = [], [], set()
        while tail.strip():
            match = DRAFT_ARGUMENT.match(tail)
            if not match or match[1] in names:
                break
            key, raw = match.groups()
            names.add(key)
            if key in fields:
                args.append(f'{key}={raw}')
            else:
                extra.append(key)
            tail = tail[match.end():]
        # Drop opaque/unknown options with their command. Comments and Ethernet hardware
        # settings may be removed independently of the allowed Ethernet options.
        removable = {'comment', 'poe-out', 'poe-priority', 'sfp-rate-select', 'mac-address', 'l2mtu',
                     'auto-negotiation', 'speed', 'advertise'} if ethernet else {'comment'}
        if tail.strip() or set(extra) - removable or not args or re.search(r'\blab-mgmt\b', ' '.join(args), re.I) or (
                selector and selector[1].strip('"').lower() == 'lab-mgmt'):
            excluded.append({'line': item.line, 'kind': 'unsupported'})
            continue
        if extra:
            excluded.append({'line': item.line, 'kind': 'hardware' if set(extra) - {'comment'} else 'unsupported'})
        target = f' [ find default-name={selector[1]} ]' if selector else ''
        commands.append(f'{item.menu} {item.verb}{target} {" ".join(args)}\n')
    result = adapt_rsc(''.join(commands), ports, mapping, 'empty', True)
    return {'script': result['script'], 'interfaces': result['interfaces'], 'missing': result['missing'],
            'importError': result['importError'], 'excluded': excluded}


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
            if not local_only or not valid_version(version):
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
        try:
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                target = Path(scratch) / path.name
                self.fetch_npk(version, target, job['total'], job)
                with self.lock:
                    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    target.replace(path)
                    job['status'] = 'ready'
        except FETCH_ERRORS as exc:
            with self.lock:
                job.update(status='failed', error=str(exc) if isinstance(exc, ValueError) else 'Не удалось скачать пакет MikroTik')

    def fetch_npk(self, version, target, expected_size=None, job=None):
        url = f'{DOWNLOAD_ROOT}/{version}/{target.name}'
        checksum = read_vendor(url + '.sha256', 1024).split()
        if len(checksum) != 2 or not re.fullmatch(r'[0-9a-f]{64}', checksum[0]) or checksum[1] != target.name:
            raise ValueError('MikroTik вернул некорректную контрольную сумму пакета')
        digest = hashlib.sha256()
        received = 0
        deadline = time.monotonic() + 180
        with urlopen(url, timeout=12) as response, target.open('wb') as file:
            for chunk in iter(lambda: response.read(CHUNK_SIZE), b''):
                received += len(chunk)
                if self.closing.is_set() or time.monotonic() >= deadline:
                    raise ValueError('Загрузка прервана')
                if received > (expected_size if expected_size is not None else MAX_NPK):
                    raise ValueError('Размер пакета превышает допустимый')
                digest.update(chunk)
                file.write(chunk)
                if job is not None:
                    with self.lock:
                        job['received'] = received
        if not received or (expected_size is not None and received != expected_size) or digest.hexdigest() != checksum[0]:
            raise ValueError('Пакет не прошёл проверку размера и SHA-256')

    def require_upgrade_release(self, version):
        versions = {release['version']: release for release in self.snapshot()['releases']}
        if not set(versions.get(version, {}).get('channels', ())) & {'Stable', 'Long-term'}:
            raise CatalogError('Выберите выпуск RouterOS из канала Stable или Long-term в каталоге', 409)

    def stage_upgrade_packages(self, version, names, directory):
        self.require_upgrade_release(version)
        index = self.read_package_index(version) if names else {}
        if any(name not in index for name in names):
            raise CatalogError('В целевой версии отсутствует один из дополнительных пакетов CHR', 409)
        files = [directory / f'routeros-{version}.npk',
                 *(directory / self.package_path(version, name).name for name in names)]
        for file, size in zip(files, (None, *(index[name] for name in names))):
            self.fetch_npk(version, file, size)
        return [file.name for file in files]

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


class RouterResponseTooLarge(RuntimeError):
    pass


def diagnostic_window_rows(rows, limit, *, truncated=False):
    selected, size = [], 2
    for row in rows:
        row_size = len(json.dumps(row, ensure_ascii=False).encode())
        size += row_size + (2 if selected else 0)
        if len(selected) == limit or size > DIAGNOSTIC_WINDOW_BYTES:
            truncated = True
            break
        selected.append(row)
    return {'rows': selected, 'truncated': truncated}


class RouterRest:
    """Typed operations over the guest's private management link."""

    def __init__(self, port, password, *, management_mac=None):
        self.port = port
        self.management_mac = management_mac
        auth = b64encode(f'admin:{password}'.encode()).decode('ascii')
        self.headers = {'Authorization': f'Basic {auth}', 'Content-Type': 'application/json'}

    def request(self, method, path, body=None, *, timeout=5, limit=DIAGNOSTIC_OUTPUT_LIMIT):
        conn = HTTPConnection('127.0.0.1', self.port, timeout=timeout)
        try:
            conn.request(method, path, json.dumps(body) if body is not None else None, self.headers)
            with conn.getresponse() as response:
                if not 200 <= response.status < 300:
                    raise RuntimeError(f'RouterOS REST API: HTTP {response.status}')
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise RouterResponseTooLarge('Слишком большой ответ RouterOS REST API')
                return json.loads(data) if data else None
        finally:
            conn.close()

    def view(self, name, limit, offset):
        path, projection = ROUTER_VIEWS[name]
        rows = self.view_rows(path, projection)
        return {'view': name, 'rows': rows[offset:offset + limit], 'total': len(rows), 'offset': offset,
                'hasMore': offset + limit < len(rows)}

    def view_rows(self, path, projection, *, clip=True, filters=None, limit=DIAGNOSTIC_OUTPUT_LIMIT, timeout=5):
        fields = projection.split()
        query = urlencode({**(filters or {}), '.proplist': ','.join(fields)})
        data = self.request('GET', f'/rest/{path}?{query}', limit=limit, timeout=timeout)
        rows = [data] if isinstance(data, dict) else data
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не вернул данные для выбранного представления')
        items = []
        for row in rows:
            items.append({key: value[:512] if clip and isinstance(value, str) else value for key in fields
                          if isinstance(value := row.get(key), (str, bool, int, float))})
        return items

    def command_rows(self, path, arguments, fields):
        data = self.request('POST', f'/rest/{path}', {**arguments, '.proplist': ','.join(fields)})
        rows = [data] if isinstance(data, dict) else data
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не подтвердил результат диагностики')
        return [{key: value[:512] if isinstance(value, str) else value for key in fields
                 if isinstance(value := row.get(key), (str, bool, int, float))} for row in rows]

    def probe(self, address, trace):
        if trace:
            fields = ('hop', 'address', 'status', 'loss', 'sent', 'last', 'avg', 'best', 'worst')
            rows = self.command_rows('tool/traceroute', {'address': str(address), 'count': 1, 'duration': '3s',
                                                         'max-hops': 12, 'use-dns': False}, fields)
            rows = [{'hop': index, **row} for index, row in enumerate(rows, 1)]
        else:
            fields = ('seq', 'host', 'status', 'time', 'ttl', 'sent', 'received', 'packet-loss', 'min-rtt', 'avg-rtt', 'max-rtt')
            rows = self.command_rows('ping', {'address': str(address), 'count': 3, 'interval': '300ms'}, fields)
        return {'address': str(address), 'rows': rows}

    def dns_probe(self, name, server, record_type, vrf=None):
        if not isinstance(name, str) or not isinstance(server, str) or record_type not in ('A', 'AAAA'):
            raise ValueError('Укажите DNS-имя, IP-адрес DNS-сервера и тип A или AAAA')
        name = router_dns_name(name.removesuffix('.'))
        server = service_address(server)
        destination = server
        if vrf is not None:
            vrf = probe_vrf(vrf)
            resources = self.view_rows('system/resource', 'version')
            version = resources[0].get('version', '') if len(resources) == 1 else ''
            release = (re.fullmatch(r'7\.(\d{1,3})(?:\.\d{1,3})?(?: \([^()]+\))?', version)
                       if isinstance(version, str) else None)
            if not release or int(release[1]) < 21:
                raise ValueError('DNS-проба с VRF требует стабильную версию RouterOS 7.21 или новее')
            instance = self.p2_find('ip/vrf', {'name': vrf}, 'name disabled')
            if not instance or instance.get('disabled') in ('true', True):
                raise ValueError('Указанная VRF отсутствует или отключена')
            destination = f'"{server}@{vrf}"'
        family = 'ipv4' if record_type == 'A' else 'ipv6'
        # RouterOS 7.21+ accepts an explicit resolver with a VRF; never retry on main.
        script = (f':onerror e in={{ :put ("LAB-DNS=" . [:resolve domain-name="{name}" '
                  f'server={destination} server-port=53 type={family}]) }} '
                  'do={ :put ("LAB-DNS-ERROR=" . $e) }')
        start = time.monotonic()
        answer = None
        try:
            data = self.request('POST', '/rest/execute', {'script': script, 'as-string': ''},
                                timeout=15, limit=4096)
        except TimeoutError:
            status = 'probe_timeout'
        else:
            output = data.get('ret') if isinstance(data, dict) else None
            if not isinstance(output, str):
                raise RuntimeError('RouterOS не подтвердил результат DNS-пробы')
            output = output.strip()
            if output.startswith('LAB-DNS='):
                try:
                    address = ip_address(output.removeprefix('LAB-DNS='))
                except ValueError as exc:
                    raise RuntimeError('RouterOS не вернул IP-адрес DNS-записи') from exc
                if address.version != (4 if record_type == 'A' else 6):
                    raise RuntimeError('RouterOS вернул адрес другого семейства')
                status, answer = 'resolved', str(address)
            elif output.startswith('LAB-DNS-ERROR='):
                error = output.removeprefix('LAB-DNS-ERROR=').split(' (:resolve;', 1)[0].removeprefix('failure: ')
                status = {'dns name does not exist': 'not_found', 'dns server failure': 'server_failure',
                          'dns server refused query': 'refused', 'dns server not responding': 'timeout',
                          'dns server timeout': 'timeout', 'timeout': 'timeout'}.get(error.casefold(), 'resolve_failed')
            else:
                raise RuntimeError('RouterOS не выполнил DNS-пробу')
        result = {'name': name, 'server': server, 'type': record_type, 'status': status,
                  'address': answer, 'elapsedMs': round((time.monotonic() - start) * 1000)}
        if vrf is not None:
            result['vrf'] = vrf
        return result

    def route_lookup(self, address, table):
        rows = self.view_rows('routing/route', 'dst-address routing-table active gateway immediate-gw distance')
        best, matches = -1, []
        for row in rows:
            if row.get('routing-table') != table or row.get('active') not in ('true', True):
                continue
            try:
                prefix = ip_network(row['dst-address'])
            except (KeyError, ValueError):
                continue
            if prefix.prefixlen >= best and address in prefix:
                if prefix.prefixlen > best:
                    matches = []
                    best = prefix.prefixlen
                matches.append(row)
        return {'address': str(address), 'table': table, 'routes': matches}

    def port_traffic(self, mac):
        interface = self.ethernet(mac)['name']
        fields = ('name', 'rx-bits-per-second', 'tx-bits-per-second', 'rx-packets-per-second', 'tx-packets-per-second')
        return {'interface': interface, 'rows': self.command_rows('interface/monitor-traffic',
                                                                 {'interface': interface, 'once': ''}, fields)}

    def ethernet_status(self, mac):
        interface = self.ethernet(mac)['name']
        fields = ('name', 'status', 'rate', 'full-duplex', 'auto-negotiation')
        return {'interface': interface, 'rows': self.command_rows('interface/ethernet/monitor',
                                                                 {'numbers': interface, 'once': ''}, fields)}

    def torch(self, mac, seconds, protocol, limit):
        interface = self.ethernet(mac)['name']
        result = {'interface': interface, 'seconds': seconds, 'protocol': protocol}
        fields = ('.section', 'mac-protocol', 'ip-protocol', 'src-address', 'dst-address', 'src-address6',
                  'dst-address6', 'src-port', 'dst-port', 'vlan-id', 'dscp', 'rx', 'tx', 'rx-packets', 'tx-packets')
        arguments = {'interface': interface, 'duration': f'{seconds}s', '.proplist': ','.join(fields)}
        if protocol != 'any':
            arguments['ip-protocol'] = protocol
        try:
            data = self.request('POST', '/rest/tool/torch', arguments, timeout=seconds + 4, limit=512 * 1024)
        except RouterResponseTooLarge:
            return {**result, 'status': 'response_limit', 'rows': [], 'truncated': True}
        samples = [data] if isinstance(data, dict) else data
        if not isinstance(samples, list) or any(not isinstance(row, dict) for row in samples):
            raise RuntimeError('RouterOS не подтвердил результат Torch')
        rows = [{key: value[:128] for key in fields if isinstance(value := row.get(key), str)}
                for row in reversed(samples) if 'rx' in row or 'tx' in row]
        return {**result, 'status': 'complete', **diagnostic_window_rows(rows, limit)}

    def log_watch(self, seconds, topic, limit):
        # Wait in the panel so RouterOS can process other REST requests during the window.
        baseline = self.request('POST', '/rest/execute', {
            'script': ':local ids [/log find]; :put [:tostr [:pick $ids ([:len $ids] - 1)]];', 'as-string': ''},
            limit=4096)
        marker = baseline.get('ret') if isinstance(baseline, dict) else None
        if not isinstance(marker, str) or not re.fullmatch(r'(?:\*[0-9A-Fa-f]+)?', marker.strip()):
            raise RuntimeError('RouterOS не подтвердил границу наблюдения журнала')
        time.sleep(seconds)
        message = ''
        if topic in LOG_NETWORK_TOPICS:
            message = '''
                :local msg [/log get $entryId message];
                :set ($row->"message") [:pick $msg 0 256];
                :set ($row->"clipped") ([:len $msg] > 256);
            '''
        # The marker is a validated RouterOS ID. Topic and limit come from the typed MCP command.
        script = (f':local selectedTopic "{topic}"; :local rowLimit {limit}; '
                  f':local marker [:toid "{marker.strip()}"];\n') + '''
            :local ids [/log find];
            :local index ([:len $ids] - 1);
            :local scanned 0;
            :local more false;
            :local rows [:toarray ""];
            :while (($index >= 0) && ($scanned < 200) && (!$more)) do={
                :local entryId [:pick $ids $index];
                :set index ($index - 1);
                :if ($entryId = $marker) do={ :set index -1; } else={
                    :set scanned ($scanned + 1);
                    :onerror entryError in={
                        :local tags [/log get $entryId topics];
                        :local matches ($selectedTopic = "");
                        :foreach tag in=$tags do={ :if ($tag = $selectedTopic) do={ :set matches true; }; };
                        :if ($matches) do={
                            :if ([:len $rows] >= $rowLimit) do={ :set more true; } else={
                                :local row {"time"=[:tostr [/log get $entryId time]]; "topics"=$tags};
        ''' + message + '''
                                :set rows ($rows, {$row});
                            };
                        };
                    } do={ :set more true; };
                };
            };
            :if ($index >= 0) do={ :set more true; };
            :put [:serialize to=json value={"rows"=$rows; "truncated"=$more} options=json.no-string-conversion];
        '''
        data = self.request('POST', '/rest/execute', {'script': script, 'as-string': ''},
                            limit=512 * 1024)
        output = data.get('ret') if isinstance(data, dict) else None
        if not isinstance(output, str):
            raise RuntimeError('RouterOS не подтвердил чтение журнала')
        parsed = json.loads(output)
        rows = parsed.get('rows') if isinstance(parsed, dict) else None
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не вернул записи журнала')
        entries = []
        for row in rows:
            topics, at = row.get('topics'), row.get('time')
            if not isinstance(at, str) or not isinstance(topics, list) or not all(isinstance(tag, str) for tag in topics):
                raise RuntimeError('RouterOS вернул некорректную запись журнала')
            if topic and topic not in topics:
                continue
            entry = {'time': at, 'topics': topics}
            if (topic in LOG_NETWORK_TOPICS and not (set(topics) - set(LOG_TOPICS))
                    and isinstance(row.get('message'), str)):
                entry.update(message=row['message'], messageTruncated=row.get('clipped') is True)
            entries.append(entry)
        return {'seconds': seconds, 'topic': topic,
                **diagnostic_window_rows(entries, limit, truncated=parsed.get('truncated') is True)}

    def topology_network(self, macs):
        def table(path, fields):
            return self.view_rows(path, fields, clip=False, limit=2 * 1024**2)

        def enabled(row):
            return row.get('disabled') not in (True, 'true')

        def vlan_id(value):
            if not isinstance(value, (str, int)) or not str(value).isascii() or not str(value).isdigit():
                raise RuntimeError('RouterOS не подтвердил VLAN ID')
            number = int(value)
            if not 1 <= number <= 4094:
                raise RuntimeError('RouterOS не подтвердил VLAN ID')
            return number

        def index(rows, field):
            indexed = {row[field]: row for row in rows if isinstance(row.get(field), str)}
            if len(indexed) != len(rows):
                raise RuntimeError('RouterOS вернул неоднозначные идентификаторы интерфейсов')
            return indexed

        ethernet = index(table('interface/ethernet', 'name orig-mac-address'), 'orig-mac-address')
        ethernet = {mac.casefold(): row['name'] for mac, row in ethernet.items()}
        bonds = table('interface/bonding', 'name slaves disabled')
        bridges = index(table('interface/bridge', 'name vlan-filtering pvid disabled'), 'name')
        ports = index(table('interface/bridge/port', 'interface bridge pvid frame-types disabled'), 'interface')
        memberships = table('interface/bridge/vlan', 'bridge vlan-ids tagged untagged current-tagged current-untagged disabled')
        vlan_interfaces = table('interface/vlan', 'name interface vlan-id disabled')
        address_rows = []
        for path in ('ip/address', 'ipv6/address'):
            address_rows.extend(row for row in table(path, 'interface address dynamic disabled')
                                if enabled(row) and row.get('dynamic') not in (True, 'true'))

        result = {}
        for port, mac in macs.items():
            interface = ethernet.get(mac.casefold())
            if not interface:
                continue
            bond = [row['name'] for row in bonds if enabled(row) and interface in row.get('slaves', '').split(',')]
            if len(bond) > 1:
                continue
            parent = bond[0] if bond else interface
            member = ports.get(parent)
            bridge = bridges.get(member['bridge']) if member and enabled(member) else None
            if bridge and not enabled(bridge):
                bridge = None
            filtering = bridge and bridge.get('vlan-filtering') in (True, 'true')
            tagged, untagged = set(), set()
            targets = {parent: None}
            if filtering:
                pvid = vlan_id(member.get('pvid'))
                if member.get('frame-types') != 'admit-only-vlan-tagged':
                    untagged.add(pvid)
                for row in memberships:
                    if row.get('bridge') != bridge['name'] or not enabled(row):
                        continue
                    for mode, numbers in (('tagged', tagged), ('untagged', untagged)):
                        if any(parent in row.get(field, '').split(',') for field in (mode, 'current-' + mode)):
                            vlans = vlan_numbers(row.get('vlan-ids'))
                            if vlans is None:
                                raise RuntimeError('RouterOS не подтвердил запись VLAN моста')
                            numbers.update(vlans)
                if vlan_id(bridge.get('pvid')) in untagged:
                    targets[bridge['name']] = None
            elif bridge:
                targets[bridge['name']] = None

            for vlan in vlan_interfaces:
                if not enabled(vlan):
                    continue
                number = vlan_id(vlan.get('vlan-id'))
                if vlan.get('interface') == parent:
                    tagged.add(number)
                    targets[vlan['name']] = number
                elif bridge and vlan.get('interface') == bridge['name'] and (not filtering or number in tagged | untagged):
                    targets[vlan['name']] = number
            try:
                addresses = comparison_addresses([{'address': row.get('address'), 'vlan': targets[row['interface']]}
                                                  for row in address_rows if row.get('interface') in targets])
            except ValueError as exc:
                raise RuntimeError('RouterOS не подтвердил список IP-адресов порта') from exc
            result[port] = {'interface': interface, 'vlans': {'tagged': vlan_ranges(tagged), 'untagged': vlan_ranges(untagged)}
                            if not bridge or filtering else None, 'addresses': addresses}
        return {'ports': result}

    def bridge_port_vlan(self, mac, vlan):
        interface = self.ethernet(mac)['name']
        bridge_interface = interface
        path, projection = ROUTER_VIEWS['bridge-ports']
        ports = self.view_rows(path, projection, filters={'interface': interface})
        if not ports:
            bonds = [row['name'] for row in self.view_rows('interface/bonding', 'name slaves', clip=False)
                     if interface in row.get('slaves', '').split(',')]
            if len(bonds) > 1:
                raise RuntimeError('RouterOS вернул несколько bonding для одного порта')
            if bonds:
                bridge_interface = bonds[0]
                ports = self.view_rows(path, projection, filters={'interface': bridge_interface})
        result = {'interface': interface, 'bridgeInterface': bridge_interface,
                  'vlan': vlan, 'bridge': None, 'portSettings': None}
        if not ports:
            return {**result, 'status': 'not_bridged', 'rows': [], 'total': 0, 'hasMore': False}
        if len(ports) != 1 or ports[0].get('interface') != bridge_interface:
            raise RuntimeError('RouterOS не подтвердил порт моста')
        port = ports[0]
        bridge_name = port['bridge']
        bridges = self.view_rows('interface/bridge', 'name running disabled vlan-filtering',
                                 filters={'name': bridge_name})
        if len(bridges) != 1 or bridges[0].get('name') != bridge_name:
            raise RuntimeError('RouterOS не подтвердил мост порта')
        bridge = bridges[0]
        vlan_filtering = bridge.get('vlan-filtering') in (True, 'true')
        disabled = any(row.get('disabled') in (True, 'true') for row in (port, bridge))
        inactive = (port.get('inactive') in (True, 'true') or bridge.get('running') in (False, 'false'))
        path, projection = ROUTER_VIEWS['bridge-vlans']
        rows = []
        allowed = {'tagged': [], 'untagged': []}
        for row in self.view_rows(path, projection.removesuffix(' comment'), filters={'bridge': bridge_name},
                                  clip=False, limit=2 * 1024**2):
            ids = vlan_numbers(row.get('vlan-ids'))
            if row.get('bridge') != bridge_name or ids is None:
                raise RuntimeError('RouterOS не подтвердил запись VLAN моста')
            member = {key: bridge_interface in row.get(field, '').split(',')
                      for key, field in (('configuredTagged', 'tagged'), ('configuredUntagged', 'untagged'),
                                         ('currentTagged', 'current-tagged'), ('currentUntagged', 'current-untagged'))}
            if row.get('disabled') not in (True, 'true'):
                for key in allowed:
                    if member['current' + key.capitalize()] and len(allowed[key]) < 50:
                        allowed[key].append(row['vlan-ids'])
            if vlan is not None and vlan not in ids:
                continue
            if vlan is None and not any(member.values()):
                continue
            rows.append({'vlanIds': row['vlan-ids'], **member,
                         'bridgeTagged': bridge_name in row.get('current-tagged', '').split(','),
                         'bridgeUntagged': bridge_name in row.get('current-untagged', '').split(','),
                         'dynamic': row.get('dynamic') in (True, 'true'),
                         'disabled': row.get('disabled') in (True, 'true')})
        current = [row for row in rows if not row['disabled']]
        tagged = any(row['currentTagged'] for row in current)
        untagged = any(row['currentUntagged'] for row in current)
        if disabled or inactive:
            status = 'inactive'
        elif not vlan_filtering:
            status = 'filtering_disabled'
        elif vlan is None:
            status = 'summary'
        elif tagged and untagged:
            status = 'mixed_membership'
        elif tagged or untagged:
            status = 'tagged' if tagged else 'untagged'
        else:
            status = 'not_member'
        return {**result, 'bridge': {'name': bridge_name, 'vlanFiltering': vlan_filtering}, 'allowed': allowed,
                'portSettings': {'pvid': int(port['pvid']), 'frameTypes': port.get('frame-types'),
                                 'ingressFiltering': port.get('ingress-filtering') in (True, 'true'),
                                 'disabled': port.get('disabled') in (True, 'true'), 'inactive': inactive},
                'status': status, 'rows': rows[:50], 'total': len(rows), 'hasMore': len(rows) > 50}

    def manage_certificate(self, name, action):
        endpoint = '/rest/certificate'

        def find():
            records = [row for row in self.view_rows('certificate', '.id name common-name fingerprint trusted trust-store')
                       if row.get('name') == name]
            if len(records) > 1:
                raise RuntimeError('Имя сертификата неоднозначно')
            return records[0] if records else None

        certificate = find()
        if action == 'issue':
            if certificate is None:
                self.request('PUT', endpoint, {'name': name, 'common-name': name, 'key-size': 2048,
                                               'days-valid': 365, 'key-usage': 'key-cert-sign,crl-sign', 'trusted': False})
                certificate = find()
            if not certificate or certificate.get('common-name') != name:
                return {'conflict': True}
            if certificate.get('fingerprint'):
                return {'resource': 'certificate', 'certificate': certificate, 'changed': False}
            self.request('POST', f'{endpoint}/sign', {'.id': self.record_id(certificate)}, timeout=30)
            for _ in range(10):
                certificate = find()
                if certificate and certificate.get('fingerprint'):
                    break
                time.sleep(.5)
            if certificate and certificate.get('trusted') in (True, 'true'):
                self.request('POST', f'{endpoint}/set', {'.id': self.record_id(certificate), 'trusted': False})
        elif certificate is None or not certificate.get('fingerprint'):
            return {'conflict': True}
        else:
            trusted = action == 'trust'
            current_store = set(certificate.get('trust-store', '').split(','))
            if certificate.get('trusted') in (trusted, str(trusted).lower()) and (
                    not trusted or current_store == {'ipsec', 'radius'}):
                return {'resource': 'certificate', 'certificate': certificate, 'changed': False}
            values = {'trusted': trusted}
            if trusted:
                values['trust-store'] = 'ipsec,radius'
            self.request('POST', f'{endpoint}/set', {'.id': self.record_id(certificate), **values})
        updated = find()
        expected = action == 'trust'
        if (not updated or not updated.get('fingerprint')
                or updated.get('trusted') not in (expected, str(expected).lower())
                or expected and set(updated.get('trust-store', '').split(',')) != {'ipsec', 'radius'}):
            raise RuntimeError('RouterOS не подтвердил сертификат')
        return {'resource': 'certificate', 'certificate': updated, 'changed': True}

    def manage_radius(self, address, service, action, secret):
        def find():
            rows = [row for row in self.view_rows('radius', '.id address service disabled protocol')
                    if row.get('address') == address and service in row.get('service', '').split(',')]
            if len(rows) > 1 or rows and rows[0].get('service') != service:
                return {'conflict': True}
            return rows[0] if rows else None

        target = find()
        result = {'resource': 'radius-client', 'address': address, 'service': service}
        if target and target.get('conflict'):
            return target
        if action == 'add':
            if target:
                return {'conflict': True}
            self.request('POST', '/rest/radius/add', {'address': address, 'service': service, 'secret': secret,
                                                     'disabled': True})
        elif target is None:
            return {'conflict': True} if action != 'remove' else {**result, 'changed': False}
        elif action == 'remove':
            if target.get('disabled') not in (True, 'true'):
                return {'conflict': True}
            self.request('DELETE', f'/rest/radius/{self.record_id(target)}')
            if find() is not None:
                raise RuntimeError('RouterOS не подтвердил удаление клиента RADIUS')
            return {**result, 'changed': True}
        else:
            disabled = action == 'disable'
            if target.get('disabled') in (disabled, str(disabled).lower()):
                return {**result, 'disabled': disabled, 'changed': False}
            self.request('POST', '/rest/radius/set', {'.id': self.record_id(target), 'disabled': disabled})
        disabled = action != 'enable'
        updated = find()
        if not updated or updated.get('disabled') not in (disabled, str(disabled).lower()):
            raise RuntimeError('RouterOS не подтвердил состояние клиента RADIUS')
        return {**result, 'disabled': disabled, 'changed': True}

    def set_radius_aaa(self, scope, expected, enabled):
        path = 'user/aaa' if scope == 'login' else 'ppp/aaa'
        current = self.view_rows(path, 'use-radius')
        if len(current) != 1 or current[0].get('use-radius') not in (True, False, 'true', 'false'):
            raise RuntimeError('RouterOS не вернул состояние AAA')
        old = current[0]['use-radius'] in (True, 'true')
        result = {'resource': 'radius-aaa', 'scope': scope, 'enabled': enabled, 'changed': old != enabled}
        if old == enabled:
            return result
        if old != expected or enabled and not any(scope in row.get('service', '').split(',')
                                                   and row.get('disabled') in (False, 'false')
                                                   for row in self.view_rows('radius', 'service disabled')):
            return {'conflict': True}
        self.request('POST', f'/rest/{path}/set', {'use-radius': enabled})
        if self.view_rows(path, 'use-radius') not in ([{'use-radius': enabled}], [{'use-radius': str(enabled).lower()}]):
            raise RuntimeError('RouterOS не подтвердил новое состояние AAA')
        return result

    def p2_find(self, path, selector, projection):
        rows = [row for row in self.view_rows(path, '.id ' + projection, filters=selector, clip=False)
                if all(row.get(key) == value for key, value in selector.items())]
        if len(rows) > 1:
            raise RuntimeError('RouterOS вернул несколько подходящих записей')
        return rows[0] if rows else None

    def p2_object(self, path, selector, action, settings, *, switchable=True):
        projection = ' '.join(selector) + (' disabled' if switchable else '')
        target = self.p2_find(path, selector, projection)
        if action == 'add':
            if target:
                raise ValueError('Имя или ключ записи уже используется')
            body = {**selector, **settings}
            if switchable:
                body['disabled'] = True
            self.request('PUT', f'/rest/{path}', body)
        elif action == 'remove':
            if not target:
                return {'changed': False}
            if switchable and target.get('disabled') not in ('true', True):
                raise ValueError('Сначала отключите запись')
            self.request('DELETE', f'/rest/{path}/{self.record_id(target)}')
        else:
            if not target:
                raise ValueError('Запись не найдена')
            disabled = action == 'disable'
            if target.get('disabled') in (disabled, str(disabled).lower()):
                return {'changed': False, 'disabled': disabled}
            self.request('POST', f'/rest/{path}/set', {'.id': self.record_id(target), 'disabled': disabled})
        updated = self.p2_find(path, selector, projection)
        if action == 'remove' and updated or action != 'remove' and not updated:
            raise RuntimeError('RouterOS не подтвердил операцию')
        result = {'changed': True}
        if updated and switchable:
            disabled = action != 'enable'
            if updated.get('disabled') not in (disabled, str(disabled).lower()):
                raise RuntimeError('RouterOS не подтвердил состояние записи')
            result['disabled'] = disabled
        return result

    def vpn_client(self, kind, name, action, options, secret, mac):
        settings = {}
        if action == 'add':
            settings = {'user': options['user'], 'password': secret, 'add-default-route': False,
                        'profile': options.get('profile', 'default')}
            if kind == 'pppoe':
                settings.update(interface=self.ethernet(mac)['name'], **{'service-name': options.get('serviceName', ''),
                                'use-peer-dns': False, 'allow': 'chap,mschap2'})
            else:
                settings.update({'connect-to': options['server'], 'port': options.get('serverPort', 1194),
                                 'protocol': options.get('protocol', 'tcp'), 'certificate': options.get('certificate', 'none'),
                                 'verify-server-certificate': True, 'cipher': 'aes256-cbc', 'auth': 'sha256'})
        return {'kind': kind, 'name': name,
                **self.p2_object(P2_CLIENTS[kind], {'name': name}, action, settings)}

    def vpn_credential(self, kind, name, action, options, secret):
        if kind == 'ppp':
            settings = {'password': secret, 'service': options.get('service', 'pppoe'),
                        'profile': options.get('profile', 'default')}
            return {'kind': kind, 'name': name,
                    **self.p2_object('ppp/secret', {'name': name}, action, settings)}
        if kind == 'ipsec':
            return {'kind': kind, 'name': name,
                    **self.p2_object('ip/ipsec/identity', {'peer': name}, action,
                                     {'auth-method': 'pre-shared-key', 'secret': secret})}
        selector = {'interface': name, 'public-key': options['publicKey']}
        path = 'interface/wireguard/peers'
        target = self.p2_find(path, selector, 'interface public-key')
        if not target:
            raise ValueError('Пир WireGuard не найден')
        self.request('POST', f'/rest/{path}/set', {'.id': self.record_id(target), 'preshared-key': secret})
        return {'kind': kind, 'name': name, 'changed': True}

    def vpn_tunnel(self, kind, name, action, options):
        settings = {'local-address': options['local'], 'remote-address': options['remote']} if action == 'add' else {}
        if kind == 'eoip' and action == 'add':
            settings['tunnel-id'] = options['tunnelId']
        return {'kind': kind, 'name': name,
                **self.p2_object(P2_TUNNELS[kind], {'name': name}, action, settings)}

    def p2_file(self, name):
        return self.p2_find('file', {'name': name}, 'name size type')

    def p2_change_file(self, name, new_name=None):
        # /file does not provide a regular REST record ID on all supported RouterOS builds.
        if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,90}', item)
               for item in (name, new_name) if item is not None):
            raise ValueError('Недопустимое имя файла')
        find = f'[find where name="{name}"]'
        command = f'/file remove {find}' if new_name is None else f'/file set {find} name="{new_name}"'
        data = self.request('POST', '/rest/execute', {'script': command + '; :put "MCP-FILE-OK";', 'as-string': ''},
                            limit=4096)
        if not isinstance(data, dict) or data.get('ret', '').strip() != 'MCP-FILE-OK':
            raise RuntimeError('RouterOS не подтвердил операцию с файлом')

    def p2_read_file(self, name):
        file = self.p2_file(name)
        if not file or not str(file.get('size', '')).isdigit() or int(file['size']) > P2_FILE_LIMIT:
            raise ValueError('Файл недоступен или превышает лимит размера')
        rows = self.view_rows('file', 'name contents', filters={'name': name}, clip=False, limit=512 * 1024)
        if len(rows) != 1 or rows[0].get('name') != name:
            raise RuntimeError('RouterOS не подтвердил содержимое файла')
        content = rows[0].get('contents', '' if str(file['size']) == '0' else None)
        if not isinstance(content, str) or len(content.encode()) > P2_FILE_LIMIT or '\x00' in content:
            raise RuntimeError('Файл не является текстовым')
        return content

    def p2_file_action(self, name, action, content, expected):
        if action == 'add':
            if self.p2_file(name):
                raise ValueError('Файл уже существует')
            self.request('POST', '/rest/file/add', {'name': name, 'type': 'file', 'contents': content})
        actual = self.p2_read_file(name)
        digest = hashlib.sha256(actual.encode()).hexdigest()
        result = {'name': name, 'sha256': digest, 'bytes': len(actual.encode())}
        if action == 'read':
            return {**result, 'text': actual}
        if action == 'add' and actual != content:
            raise RuntimeError('RouterOS сохранил файл с другим содержимым')
        if action == 'remove':
            if digest != expected:
                raise ValueError('Хеш файла изменился, прочитайте его снова')
            self.p2_change_file(name)
            if self.p2_file(name):
                raise RuntimeError('RouterOS не подтвердил удаление файла')
        return {**result, 'changed': True}

    def configuration_rsc(self, scope, *, time_limit=None):
        deadline = time.monotonic() + time_limit if time_limit is not None else None
        lines, omitted, size = [], 0, 0
        management = self.ethernet(self.management_mac)['name'] if scope == 'network' and self.management_mac else ''
        for path, projection, required, operation in P2_EXPORTS[scope]:
            timeout = 5 if deadline is None else min(5, deadline - time.monotonic())
            if timeout <= 0:
                raise TimeoutError('RouterOS export time limit exceeded')
            for row in self.view_rows(path, projection + ' dynamic default', limit=512 * 1024, timeout=timeout):
                if (row.get('dynamic') in ('true', True) or row.get('default') in ('true', True)
                        or management and management in (row.get('name'), row.get('interface'))):
                    continue
                if not all(row.get(key) for key in required.split()) or any(
                        not re.fullmatch(r'[A-Za-z0-9._,/%%:@!+<>= -]{1,253}', str(row[field]))
                        for field in projection.split() if row.get(field) not in ('', None)):
                    omitted += 1
                    continue
                fields = [f'{field}="{row[field]}"' for field in projection.split() if row.get(field) not in ('', None)]
                if not fields:
                    continue
                line = f'/{path.replace("/", " ")} {operation} ' + ' '.join(fields) + '\n'
                size += len(line.encode())
                if size > P2_FILE_LIMIT:
                    raise ValueError('Блок конфигурации превышает лимит экспорта')
                lines.append(line)
        return {'scope': scope, 'text': ''.join(lines), 'bytes': size, 'records': len(lines), 'omitted': omitted}

    def p2_certificate(self, name, action, options, secret):
        path = 'certificate'
        fields = 'name common-name fingerprint issuer trusted trust-store private-key key-usage'
        if action == 'csr':
            request_file, generated_key = 'certificate-request.pem', 'certificate-request_key.pem'
            key_name = f'{name}-key.pem'
            if (self.p2_find(path, {'name': name}, fields) or any(self.p2_file(file) for file in
                    (request_file, generated_key, key_name))):
                raise ValueError('Шаблон или файл CSR уже существует')
            self.request('PUT', '/rest/certificate', {'name': name, 'common-name': options['commonName'],
                         'subject-alt-name': f"DNS:{options['commonName']}", 'key-size': 2048,
                         'key-usage': 'digital-signature,key-encipherment,tls-server', 'trusted': False})
            self.request('POST', '/rest/certificate/create-certificate-request',
                         {'template': name, 'key-passphrase': secret}, timeout=30)
            key = self.p2_file(generated_key)
            if not key:
                raise RuntimeError('RouterOS не подтвердил создание ключа CSR')
            self.p2_change_file(generated_key, key_name)
            csr = self.p2_read_file(request_file)
            if not re.fullmatch(r'-----BEGIN (?:NEW )?CERTIFICATE REQUEST-----\s+[A-Za-z0-9+/=\r\n]+'
                                r'-----END (?:NEW )?CERTIFICATE REQUEST-----\s*', csr):
                raise RuntimeError('RouterOS не подтвердил формат CSR')
            self.p2_change_file(request_file)
            return {'name': name, 'csr': csr, 'changed': True}
        if action == 'import':
            before = {row.get('fingerprint') for row in self.view_rows(path, 'fingerprint')}
            blocks = re.findall(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', options['pem'], re.S)
            names = [name, *(f'{name}-{index}' for index in range(2, len(blocks) + 1))]
            if any(self.p2_find(path, {'name': candidate}, fields) for candidate in names):
                raise ValueError('Имя сертификата уже занято')
            added = []
            try:
                for candidate, block in zip(names, blocks):
                    temporary = f'mcp-cert-{secrets.token_hex(8)}.crt'
                    self.request('POST', '/rest/file/add', {'name': temporary, 'type': 'file', 'contents': block + '\n'})
                    try:
                        self.request('POST', '/rest/certificate/import', {'file-name': temporary, 'name': candidate,
                                                                         'trusted': False}, timeout=15)
                    finally:
                        self.p2_change_file(temporary)
                    cert = self.p2_find(path, {'name': candidate}, fields)
                    if not cert or not cert.get('fingerprint') or cert['fingerprint'] in before:
                        raise RuntimeError('RouterOS не подтвердил импорт нового сертификата')
                    added.append(cert)
            except (RuntimeError, ValueError, OSError):
                for cert in reversed(added):
                    self.request('DELETE', f'/rest/certificate/{self.record_id(cert)}')
                raise
            return {'certificates': added, 'changed': True}
        target = self.p2_find(path, {'name': name}, fields)
        if not target or not target.get('fingerprint'):
            raise ValueError('Сертификат не найден')
        if action == 'trust':
            stores = ','.join(options['stores'])
            self.request('POST', '/rest/certificate/set', {'.id': self.record_id(target),
                                                          'trusted': bool(stores), **({'trust-store': stores} if stores else {})})
        else:
            key_name = f"{options['requestName']}-key.pem"
            key = self.p2_file(key_name)
            if not key or target.get('private-key') in ('true', True):
                raise ValueError('Нет подходящего ключа CSR или ключ уже привязан')
            self.request('POST', '/rest/certificate/import', {'file-name': key_name, 'passphrase': secret}, timeout=20)
            updated = self.p2_find(path, {'name': name}, fields)
            if not updated or updated.get('private-key') not in ('true', True):
                raise RuntimeError('RouterOS не подтвердил привязку закрытого ключа')
            self.p2_change_file(key_name)
        return {'certificate': self.p2_find(path, {'name': name}, fields), 'changed': True}

    def p2_account(self, kind, name, action, options, secret):
        if kind == 'group':
            path = 'user/group'
            if action == 'remove' and self.view_rows('user', 'group', filters={'group': name}):
                raise ValueError('Группа используется учётной записью')
            return {'name': name, **self.p2_object(path, {'name': name}, action,
                    {'policy': ','.join(options.get('policies', []))}, switchable=False)}
        if action == 'add':
            if not self.p2_find('user/group', {'name': options['group']}, 'name policy'):
                raise ValueError('Управляемая группа не найдена')
        return {'name': name, **self.p2_object('user', {'name': name}, action,
                {'password': secret, 'group': options.get('group'), 'address': options.get('address')})}

    def p2_service(self, name, expected, options):
        path = 'ip/service'
        fields = 'name certificate disabled address port'
        current = self.p2_find(path, {'name': name}, fields)
        if not current or any(current.get(key) != value for key, value in expected.items()):
            raise ValueError('Служба изменилась, прочитайте текущие параметры')
        if 'certificate' in options:
            cert = self.p2_find('certificate', {'name': options['certificate']}, 'name private-key key-usage expired')
            if (not cert or cert.get('private-key') not in (True, 'true') or cert.get('expired') in (True, 'true')
                    or 'tls-server' not in cert.get('key-usage', '').split(',')):
                raise ValueError('Выберите действующий серверный сертификат с закрытым ключом')
        self.request('POST', '/rest/ip/service/set', {'.id': self.record_id(current), **options})
        updated = self.p2_find(path, {'name': name}, fields)
        if not updated or any(str(updated.get(key)).lower() != str(value).lower() for key, value in options.items()):
            raise RuntimeError('RouterOS не подтвердил параметры службы')
        return {'service': updated, 'changed': True}

    def p2_telemetry(self, kind, name, action, options, secrets):
        if kind == 'netwatch':
            settings = netwatch_settings(options) if action == 'add' else {}
            vrf = options.get('vrf')
            if vrf and not self.p2_find('ip/vrf', {'name': vrf}, 'name'):
                raise ValueError('Выберите существующую VRF')
            return {'kind': kind, 'name': name,
                    **self.p2_object('tool/netwatch', {'name': name}, action, settings)}
        if kind == 'snmp-user':
            body = {'addresses': options.get('address'), 'security': 'private', 'read-access': True,
                    'write-access': False, 'authentication-protocol': 'SHA1', 'encryption-protocol': 'AES',
                    'authentication-password': secrets.get('auth'), 'encryption-password': secrets.get('privacy')}
            return {'kind': kind, 'name': name,
                    **self.p2_object('snmp/community', {'name': name}, action, body, switchable=False)}
        if kind == 'ipfix-target':
            return {'kind': kind, 'collector': options['host'], 'port': options['port'],
                    **self.p2_object('ip/traffic-flow/target', {'dst-address': options['host'], 'port': str(options['port'])},
                                     action, {'version': 'ipfix'}, switchable=False)}
        if kind == 'syslog':
            path = 'system/logging/action'
            action_name = 'mcp' + hashlib.sha256(name.encode()).hexdigest()[:16]
            selector = {'name': action_name}
            if action == 'add':
                result = self.p2_object(path, selector, action, {'target': 'remote', 'remote': options['host'],
                                        'remote-port': options['port']}, switchable=False)
                try:
                    self.p2_object('system/logging', {'action': action_name, 'topics': options['topic']}, 'add', {'prefix': name})
                except (RuntimeError, ValueError, OSError):
                    if not self.view_rows('system/logging', 'action', filters={'action': action_name}):
                        self.p2_object(path, selector, 'remove', {}, switchable=False)
                    raise
                return {'kind': kind, 'name': name, **result}
            if not self.p2_find(path, selector, 'name target'):
                return {'kind': kind, 'name': name, 'changed': False}
            rules = self.view_rows('system/logging', 'action prefix topics disabled', filters={'action': action_name})
            if len(rules) > 1 or any(row.get('prefix') != name for row in rules):
                raise ValueError('У назначения есть сторонние правила журналирования')
            if rules:
                topics = rules[0]['topics']
                if action == 'remove':
                    self.p2_object('system/logging', {'action': action_name, 'topics': topics}, action, {})
                else:
                    return {'kind': kind, 'name': name,
                            **self.p2_object('system/logging', {'action': action_name, 'topics': topics}, action, {})}
            if action != 'remove':
                raise ValueError('Правило журналирования не найдено')
            return {'kind': kind, 'name': name,
                    **self.p2_object(path, selector, action, {}, switchable=False)}
        path = 'snmp' if kind == 'snmp-agent' else 'ip/traffic-flow'
        state = self.view_rows(path, 'enabled')
        enabled = action == 'enable'
        if len(state) != 1 or state[0].get('enabled') not in ('true', 'false', True, False):
            raise RuntimeError('RouterOS не подтвердил состояние службы')
        if state[0]['enabled'] in (enabled, str(enabled).lower()):
            return {'kind': kind, 'enabled': enabled, 'changed': False}
        if kind == 'snmp-agent' and enabled:
            communities = self.view_rows('snmp/community', 'security addresses read-access write-access')
            if (not any(row.get('security') == 'private' and row.get('read-access') in (True, 'true') for row in communities)
                    or any(row.get('write-access') in (True, 'true') or row.get('read-access') in (True, 'true')
                           and row.get('security') != 'private' for row in communities)):
                raise ValueError('Оставьте только SNMPv3 authPriv без права записи перед включением агента')
        self.request('POST', f'/rest/{path}/set', {'enabled': enabled})
        if self.view_rows(path, 'enabled') not in ([{'enabled': enabled}], [{'enabled': str(enabled).lower()}]):
            raise RuntimeError('RouterOS не подтвердил новое состояние службы')
        return {'kind': kind, 'enabled': enabled, 'changed': True}

    def p2_apps(self, kind, name, action, options, *, limit=50, offset=0):
        packages = {row['name'] for row in self.view_rows('system/package', 'name version disabled')
                    if row.get('name') and row.get('disabled') not in ('true', True)}
        if kind == 'capabilities':
            mode = self.view_rows('system/device-mode', 'mode container')
            cloud = self.view_rows('ip/cloud', 'ddns-enabled update-time status')
            return {'containerPackage': 'container' in packages, 'deviceMode': mode, 'ipCloud': cloud,
                    'zeroTierPackage': 'zerotier' in packages}
        if 'container' not in packages:
            if action != 'list':
                raise ValueError('Установите официальный пакет container на CHR')
            return {'kind': kind, 'status': 'package_required', 'rows': []}
        path = 'container' if kind == 'container' else 'app'
        phases = ('error', 'stopping', 'starting', 'extracting', 'running', 'stopped')
        fields = ('name interface status root-dir start-on-boot ' + ' '.join(phases) if kind == 'container'
                  else 'name status running disabled')

        def display(row):
            if row and kind == 'container' and not row.get('status'):
                row['status'] = next((flag for flag in phases if row.get(flag) in (True, 'true')), 'unknown')
            return row

        if action == 'list':
            rows = self.view_rows(path, fields)
            return {'kind': kind, 'rows': [display(row) for row in rows[offset:offset + limit]], 'offset': offset, 'total': len(rows),
                    'hasMore': offset + limit < len(rows)}
        mode = self.view_rows('system/device-mode', 'container')
        if len(mode) != 1 or mode[0].get('container') not in ('true', True, 'yes'):
            raise ValueError('Контейнеры выключены в device-mode RouterOS')
        target = display(self.p2_find(path, {'name': name}, fields))
        if action == 'add':
            if target or not self.p2_file(options['file']):
                raise ValueError('Имя уже используется или локальный образ отсутствует')
            if not self.p2_find('interface/veth', {'name': options['interface']}, 'name'):
                raise ValueError('Интерфейс VETH не найден')
            self.request('POST', '/rest/container/add', {'name': name, 'file': options['file'],
                         'interface': options['interface'], 'root-dir': options['rootDir'], 'start-on-boot': False}, timeout=15)
        elif not target:
            raise ValueError('Объект не найден')
        elif action == 'remove':
            if target.get('status') not in ('stopped', 'error') or target.get('running') in ('true', True):
                raise ValueError('Перед удалением остановите контейнер')
            self.request('DELETE', f'/rest/{path}/{self.record_id(target)}')
        else:
            command = {'start': 'enable', 'stop': 'disable'}[action] if kind == 'app' else action
            self.request('POST', f'/rest/{path}/{command}', {'.id': self.record_id(target)}, timeout=15)
        updated = display(self.p2_find(path, {'name': name}, fields))
        if action == 'remove' and updated:
            raise RuntimeError('RouterOS не подтвердил удаление контейнера')
        return {'kind': kind, 'name': name, 'requested': action, 'observed': updated, 'changed': True}

    def config_snapshot(self, sections):
        result = {}
        for section in sections:
            path, _ = ROUTER_VIEWS[section]
            fields = ROUTER_CONFIG_VIEWS[section]
            rows = self.view_rows(path, fields, clip=False)
            result[section] = [{key: value for key, value in row.items() if key not in ('dynamic', 'static')}
                               for row in rows if row.get('dynamic') not in (True, 'true')
                               and ('static' not in fields.split() or row.get('static') in (True, 'true'))]
        return {'sections': result}

    @staticmethod
    def record_id(row):
        key = row.get('.id')
        if not isinstance(key, str) or not re.fullmatch(r'\*[0-9A-Fa-f]+', key):
            raise RuntimeError('RouterOS не подтвердил идентификатор записи')
        return key

    def ethernet(self, mac):
        query = urlencode({'.proplist': '.id,name,comment,orig-mac-address', 'orig-mac-address': mac.upper()})
        rows = self.request('GET', f'/rest/interface/ethernet?{query}')
        if (not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)
                or str(rows[0].get('orig-mac-address', '')).casefold() != mac.casefold()
                or not isinstance(rows[0].get('name'), str)):
            raise RuntimeError('RouterOS не подтвердил интерфейс по MAC-адресу')
        return rows[0]

    def port_comment(self, mac, change=None, expected_id=None):
        row = self.ethernet(mac)
        name, current = row['name'], row.get('comment', '')
        if not isinstance(current, str):
            raise RuntimeError('RouterOS не вернул комментарий интерфейса')
        data = {'interface': name, 'comment': current, 'recordId': self.record_id(row)}
        if expected_id is not None and data['recordId'] != expected_id:
            return {**data, 'conflict': True}
        if change is None:
            return data
        expected, desired = change
        if current == desired:
            return {**data, 'changed': False}
        if current != expected:
            return {**data, 'conflict': True}
        result = self.request('PATCH', f'/rest/interface/ethernet/{self.record_id(row)}', {'comment': desired})
        if not isinstance(result, dict) or result.get('comment', '') != desired:
            raise RuntimeError('RouterOS не подтвердил изменение комментария')
        return {**data, 'comment': desired, 'changed': True}

    def wireguard_state(self, interface, public_key, expected, disabled, dry_run):
        endpoint = '/rest/interface/wireguard'
        identity = {'name': interface}
        if public_key:
            endpoint += '/peers'
            identity = {'interface': interface, 'public-key': public_key}
        query = urlencode({**identity, '.proplist': '.id,disabled,' + ','.join(identity)})
        rows = self.request('GET', f'{endpoint}?{query}')
        if (not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)
                or any(rows[0].get(key) != value for key, value in identity.items())
                or rows[0].get('disabled') not in ('true', 'false', True, False)):
            raise RuntimeError('RouterOS не подтвердил объект WireGuard')
        row = rows[0]
        current = row['disabled'] in (True, 'true')
        values = {'resource': 'wireguard-peer' if public_key else 'wireguard-interface', 'interface': interface,
                  'before': current, 'disabled': disabled, 'dryRun': dry_run}
        if current == disabled:
            return {**values, 'changed': False, 'wouldChange': False}
        if current != expected:
            return {**values, 'conflict': True}
        if dry_run:
            return {**values, 'changed': False, 'wouldChange': True}
        updated = self.request('PATCH', f'{endpoint}/{self.record_id(row)}', {'disabled': disabled})
        if not isinstance(updated, dict) or updated.get('disabled') not in (disabled, str(disabled).lower()):
            raise RuntimeError('RouterOS не подтвердил состояние WireGuard')
        return {**values, 'changed': True, 'wouldChange': True}

    def ppp_account_state(self, name, expected, disabled, dry_run):
        endpoint = '/rest/ppp/secret'
        query = urlencode({'name': name, '.proplist': '.id,name,disabled'})

        def find():
            rows = self.request('GET', f'{endpoint}?{query}')
            if (not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)
                    or rows[0].get('name') != name or rows[0].get('disabled') not in ('true', 'false', True, False)):
                raise RuntimeError('RouterOS не подтвердил учётную запись PPP')
            return self.record_id(rows[0]), rows[0]['disabled'] in (True, 'true')

        record, current = find()
        data = {'resource': 'ppp-account', 'name': name, 'before': current, 'disabled': disabled, 'dryRun': dry_run}
        if current == disabled:
            return {**data, 'changed': False, 'wouldChange': False}
        if current != expected:
            return {**data, 'conflict': True}
        if dry_run:
            return {**data, 'changed': False, 'wouldChange': True}
        # The set command returns no credentials. Verify with a projected GET afterwards.
        self.request('POST', f'{endpoint}/set', {'.id': record, 'disabled': disabled})
        if find() != (record, disabled):
            raise RuntimeError('RouterOS не подтвердил состояние учётной записи PPP')
        return {**data, 'changed': True, 'wouldChange': True}

    def static_ipv4(self, mac, address, action, dry_run):
        name = self.ethernet(mac)['name']
        endpoint = '/rest/ip/address'
        query = urlencode({'.proplist': '.id,address,interface,dynamic,disabled', 'address': address})
        rows = self.request('GET', f'{endpoint}?{query}')
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не вернул список IPv4-адресов')
        result = {'interface': name, 'address': address, 'action': action, 'dryRun': dry_run}
        if rows and (len(rows) != 1 or rows[0].get('address') != address or rows[0].get('interface') != name
                     or rows[0].get('dynamic') not in ('false', False)
                     or action == 'add' and rows[0].get('disabled') not in ('false', False)):
            return {**result, 'conflict': True}
        would_change = bool(rows) if action == 'remove' else not rows
        if dry_run or not would_change:
            return {**result, 'changed': False, 'wouldChange': would_change}
        if action == 'add':
            created = self.request('PUT', endpoint, {'interface': name, 'address': address})
            if not isinstance(created, dict) or created.get('address') != address or created.get('interface') != name:
                raise RuntimeError('RouterOS не подтвердил добавление IPv4-адреса')
        else:
            self.request('DELETE', f'{endpoint}/{self.record_id(rows[0])}')
        return {**result, 'changed': True, 'wouldChange': True}

    def change_record(self, resource, action, values, dry_run, mac=None, *, expected_id=None, expect_absent=False):
        path, keys, fields, values = self.resource_target(resource, values, mac)
        identity = {key: values[key] for key in keys}
        if resource == 'wireguard-address':
            interfaces = self.view_rows('interface/wireguard', 'name')
            if values['interface'] not in {row.get('name') for row in interfaces}:
                return {'resource': resource, 'conflict': True}
        projection = ','.join(('.id', *keys, *fields, 'dynamic', 'builtin', 'managed'))
        if resource == 'ipsec-peer':
            projection += ',responder'
        rows = self.record_rows(resource, path, identity, {'.proplist': projection}, check_overlap=action == 'add')
        result = {'resource': resource, 'action': action, 'values': values, 'dryRun': dry_run}

        if rows and (expect_absent or len(rows) != 1 or rows[0].get('dynamic') in ('true', True)
                     or expected_id is not None and rows[0].get('.id') != expected_id
                     or resource in L2_RECORDS and any(rows[0].get(flag) in ('true', True) for flag in ('builtin', 'managed'))
                     or not self.record_matches(resource, rows[0], values)):
            return {**result, 'conflict': True}
        would_change = bool(rows) if action == 'remove' else not rows
        if (would_change and resource in L2_RECORDS and action == 'remove'
                and self.record_referenced(resource, values)
                or would_change and action == 'add' and not self.l2_target_allowed(resource, values)):
            return {**result, 'conflict': True}
        if dry_run or not would_change:
            return {**result, 'changed': False, 'wouldChange': would_change,
                    'recordId': self.record_id(rows[0]) if rows else None}
        if action == 'add':
            body = values.copy()
            if resource == 'routing-table' and body.pop('fib'):
                body['fib'] = ''
            if resource == 'wireguard-peer' and not body['endpoint-address']:
                del body['endpoint-address'], body['endpoint-port']
            self.request('PUT', f'/rest/{path}', body)
            created = self.record_rows(resource, path, identity, {'.proplist': projection})
            if (not isinstance(created, list) or len(created) != 1 or not isinstance(created[0], dict)
                    or not self.record_matches(resource, created[0], values)):
                raise RuntimeError('RouterOS не подтвердил создание записи')
            result['recordId'] = self.record_id(created[0])
        else:
            if resource not in L2_RECORDS and self.record_referenced(resource, values):
                return {**result, 'conflict': True}
            if resource == 'wireguard-interface':
                query = urlencode({'interface': values['name'], '.proplist': 'interface,dynamic'})
                peers = self.request('GET', f'/rest/interface/wireguard/peers?{query}')
                addresses = self.request('GET', f'/rest/ip/address?{query}')
                addresses6 = self.request('GET', f'/rest/ipv6/address?{query}')
                if any(not isinstance(rows, list) for rows in (peers, addresses, addresses6)):
                    raise RuntimeError('RouterOS не подтвердил зависимости интерфейса WireGuard')
                if peers or any(row.get('dynamic') not in ('true', True) for row in addresses + addresses6):
                    return {**result, 'conflict': True}
            key = self.record_id(rows[0])
            self.request('DELETE', f'/rest/{path}/{key}')
        return {**result, 'changed': True, 'wouldChange': True}

    def resource_target(self, resource, values, mac):
        path, keys, fields = ROUTER_RECORDS[resource]
        if mac is not None:
            field = 'name' if resource == 'ethernet-settings' else 'interface'
            values = {key: value for key, value in values.items() if key != 'port'}
            values[field] = self.ethernet(mac)['name']
            if resource in L2_SETTINGS and values[field].casefold() == 'lab-mgmt':
                raise RuntimeError('Интерфейс управления CHR недоступен для этой операции')
            keys = tuple(field if key == 'port' else key for key in keys)
            fields = tuple(field if key == 'port' else key for key in fields)
        return path, keys, fields, values

    def resolve_l2(self, resource, values, macs):
        if resource not in L2_RECORDS:
            return values
        resolved = values.copy()
        names = {}
        for field in L2_PORT_FIELDS.get(resource, ()):
            refs = values[field] if isinstance(values[field], list) else [values[field]]
            for ref in refs:
                if ref in names:
                    continue
                if type(ref) is int:
                    name = self.ethernet(macs[ref])['name']
                    if name.casefold() == 'lab-mgmt' or ',' in name:
                        raise RuntimeError('Не удалось однозначно определить порт данных CHR')
                    names[ref] = name
                else:
                    rows = self.view_rows('interface', 'name type', clip=False)
                    if not any(row.get('name') == ref and row.get('type') in ('bridge', 'vlan', 'bond', 'bonding')
                               for row in rows):
                        raise RuntimeError('Физический интерфейс укажите номером порта данных CHR')
                    names[ref] = ref
            resolved[field] = ','.join(names[ref] for ref in refs)
        if resource == 'interface-list':
            for field in L2_LIST_FIELDS[resource]:
                resolved[field] = ','.join(values[field])
        return resolved

    def l2_target_allowed(self, resource, values):
        if resource not in ('bridge-settings', 'bridge-vlan'):
            return True
        bridge = values['name'] if resource == 'bridge-settings' else values['bridge']
        ports = {row.get('interface') for row in self.view_rows('interface/bridge/port', 'bridge interface')
                 if row.get('bridge') == bridge}
        management = self.ethernet(self.management_mac)['name'] if self.management_mac else 'lab-mgmt'
        if management in ports:
            return False
        if resource == 'bridge-settings':
            return True
        tagged, untagged = (set(values[key].split(',')) - {''} for key in ('tagged', 'untagged'))
        return not tagged & untagged and (tagged | untagged) <= ports | {bridge}

    def record_rows(self, resource, path, identity, view, *, check_overlap=False):
        lookup = identity if resource != 'bridge-vlan' else {'bridge': identity['bridge']}
        rows = self.request('GET', f'/rest/{path}?{urlencode({**lookup, **view})}')
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не подтвердил состояние записи')
        if resource != 'bridge-vlan':
            return rows
        expected = vlan_numbers(identity['vlan-ids'])
        selected = []
        for row in rows:
            if row.get('dynamic') not in ('true', True):
                actual = vlan_numbers(row.get('vlan-ids'))
                if actual is None:
                    raise RuntimeError('RouterOS не подтвердил номера VLAN')
                if actual == expected or check_overlap and actual & expected:
                    selected.append(row)
        return selected

    @staticmethod
    def record_matches(resource, row, values):
        for key, expected in values.items():
            actual = row.get(key)
            if resource == 'bridge-vlan' and key == 'vlan-ids':
                if vlan_numbers(actual) != vlan_numbers(expected):
                    return False
                continue
            if key in L2_LIST_FIELDS.get(resource, ()):
                actual, expected = actual or '', expected or ''
                if resource != 'bonding':
                    if set(actual.split(',')) != set(expected.split(',')):
                        return False
                    continue
            if key == 'comment' and resource in (*L2_RECORDS, 'ethernet-settings'):
                actual = actual or ''
            if (resource, key) in (('ipsec-peer', 'address'), ('ipsec-policy', 'src-address'),
                                   ('ipsec-policy', 'dst-address')) and isinstance(actual, str):
                try:
                    actual = str(ip_network(actual))
                except ValueError:
                    return False
            if resource == 'ipsec-peer' and key == 'passive' and actual is None:
                actual = row.get('responder') in ('true', True)
            if resource == 'wireguard-peer' and actual in (None, '', '0', '0s', 0):
                actual = {'endpoint-address': '', 'endpoint-port': 0, 'persistent-keepalive': '0s'}.get(key, actual)
            if key == 'fib' and actual in (None, '', 'true', 'false', True, False):
                actual = actual in ('', 'true', True)
            if type(expected) is bool and actual in ('true', 'false'):
                actual = actual == 'true'
            if str(actual) != str(expected):
                return False
        return True

    def record_referenced(self, resource, values):
        references = {
            'interface-list': (('interface/list/member', 'list'), ('interface/list', 'include'),
                               ('interface/list', 'exclude'), ('interface/bridge/port', 'interface'),
                               ('interface/bridge/vlan', 'tagged'), ('interface/bridge/vlan', 'untagged'),
                               ('ip/firewall/filter', 'in-interface-list'), ('ip/firewall/filter', 'out-interface-list'),
                               ('ip/firewall/nat', 'in-interface-list'), ('ip/firewall/nat', 'out-interface-list'),
                               ('ipv6/firewall/filter', 'in-interface-list'), ('ipv6/firewall/filter', 'out-interface-list'),
                               ('ip/neighbor/discovery-settings', 'discover-interface-list'),
                               ('tool/mac-server', 'allowed-interface-list'),
                               ('tool/mac-server/mac-winbox', 'allowed-interface-list')),
            'bonding': (('interface/list/member', 'interface'), ('interface/bridge/port', 'interface'),
                        ('interface/bridge/vlan', 'tagged'), ('interface/bridge/vlan', 'untagged'),
                        ('interface/vlan', 'interface'), ('ip/dhcp-client', 'interface'), ('ipv6/dhcp-client', 'interface'),
                        ('ip/address', 'interface'), ('ipv6/address', 'interface')),
            'simple-queue': (('queue/simple', 'parent'),),
            'ipsec-profile': (('ip/ipsec/peer', 'profile'),),
            'ipsec-proposal': (('ip/ipsec/policy', 'proposal'),),
            'ipsec-peer': (('ip/ipsec/identity', 'peer'), ('ip/ipsec/policy', 'peer')),
            'ppp-profile': (('ppp/secret', 'profile'), ('interface/pppoe-client', 'profile'),
                            ('interface/pppoe-server/server', 'default-profile'),
                            ('interface/l2tp-server/server', 'default-profile'),
                            ('interface/ovpn-server/server', 'default-profile'),
                            ('interface/sstp-server/server', 'default-profile'),
                            ('interface/pptp-server/server', 'default-profile')),
            'dhcp-pool': (('ip/pool', 'next-pool'), ('ip/dhcp-server', 'address-pool'),
                          ('ppp/profile', 'local-address'), ('ppp/profile', 'remote-address'),
                          ('ip/ipsec/mode-config', 'address-pool'), ('ip/hotspot', 'address-pool')),
        }
        for menu, field in references.get(resource, ()):
            check_link_local = resource == 'bonding' and menu == 'ipv6/address'
            projection = f'{field} dynamic address' if check_link_local else field
            for row in self.view_rows(menu, projection, clip=False):
                if values['name'] not in str(row.get(field, '')).split(','):
                    continue
                # RouterOS removes its automatic link-local address with the interface.
                if check_link_local and row.get('dynamic') in ('true', True) and row.get('address', '').lower().startswith('fe80:'):
                    continue
                return True
        return False

    def transaction_record(self, resource, identity, mac, *, recreate=False):
        path, keys, fields, values = self.resource_target(resource, identity, mac)
        selectors = {key: values[key] for key in keys}
        projection = (*keys, *fields, *ROUTER_RECREATE_FIELDS.get(resource, ())) if recreate else (*keys, *fields)
        extra = ('responder',) if resource == 'ipsec-peer' else ()
        view = {} if recreate else {'.proplist': ','.join(('.id', *projection, 'dynamic', 'default', 'builtin', 'managed', *extra))}
        rows = self.record_rows(resource, path, selectors, view)
        if not rows:
            return None
        readonly = {'.id', 'dynamic', 'default', 'invalid'}
        if resource in L2_RECORDS:
            readonly.add('builtin')
        if resource == 'bridge-vlan':
            readonly.update(('.about', 'current-tagged', 'current-untagged', 'managed'))
        if recreate and resource == 'dhcp-pool':
            if rows[0].get('used') not in (0, '0'):
                return {'conflict': True}
            readonly.update(('available', 'total', 'used'))
        if (len(rows) != 1 or any(rows[0].get(flag) in (True, 'true') for flag in ('dynamic', 'default', 'builtin', 'managed'))
                or not self.record_matches(resource, rows[0], selectors)
                or recreate and rows[0].keys() - set(projection) - readonly):
            return {'conflict': True}
        config = {key: rows[0][key] for key in projection if key in rows[0]}
        if resource == 'ipsec-peer' and 'passive' not in config:
            config['passive'] = rows[0].get('responder') in ('true', True)
        return {'recordId': self.record_id(rows[0]), 'values': config}

    def apply_existing_record(self, resource, action, expected, values, mac):
        recreate = action == 'remove'
        path, keys, fields, desired = self.resource_target(resource, values, mac)
        actual = self.transaction_record(resource, values, mac, recreate=recreate)
        if actual != expected:
            return {'conflict': True}
        record_path = f'/rest/{path}/{expected["recordId"]}'
        if recreate:
            if self.record_referenced(resource, desired):
                return {'conflict': True}
            self.request('DELETE', record_path)
            if self.transaction_record(resource, values, mac, recreate=True) is not None:
                raise RuntimeError('RouterOS не подтвердил удаление')
            return {'before': actual, 'after': None}
        if not self.l2_target_allowed(resource, desired):
            return {'conflict': True}
        patch = {key: desired[key] for key in fields if not self.record_matches(resource, actual['values'], {key: desired[key]})}
        self.request('PATCH', record_path, patch)
        after = self.transaction_record(resource, values, mac)
        if (not after or after.get('recordId') != expected['recordId']
                or not self.record_matches(resource, after['values'], desired)):
            raise RuntimeError('RouterOS не подтвердил изменение записи')
        return {'before': actual, 'after': after}

    def undo_existing_record(self, resource, action, identity, receipt, mac, dry_run):
        recreate = action == 'remove'
        path, keys, fields, _ = self.resource_target(resource, identity, mac)
        current = self.transaction_record(resource, identity, mac, recreate=recreate)
        before, after = receipt['before'], receipt['after']
        if current == before:
            return True
        if current != after:
            return False
        if dry_run:
            return True
        if recreate:
            self.request('PUT', f'/rest/{path}', before['values'])
        else:
            restore = {key: before['values'].get(key, '') for key in fields
                       if before['values'].get(key) != after['values'].get(key)}
            self.request('PATCH', f'/rest/{path}/{after["recordId"]}', restore)
        restored = self.transaction_record(resource, identity, mac, recreate=recreate)
        return bool(restored and restored.get('values') == before['values']
                    and (recreate or restored['recordId'] == before['recordId']))


class RouterPolicy:
    def __init__(self, router, macs=None):
        self.router = router
        self.macs = macs or {}
        self._data_ports = None

    def table(self, resource):
        table = POLICY_TABLES[resource]
        path = table.path
        timeout = 12 if (resource in MPLS_POLICY_TABLES or resource in NETWORK_SERVICE_TABLES
                         or resource in WIFI_POLICY_TABLES) else 5
        rows = self.router.request('GET', f'/rest/{path}', timeout=timeout, limit=2 * 1024**2)
        if table.singleton:
            if not isinstance(rows, dict):
                raise RuntimeError('RouterOS не подтвердил настройки службы')
            values = {key: rows[key] for key in table.fields.split() if key in rows}
            if resource == 'wifi-capsman':
                values['interfaces'] = rows.get('interfaces') or 'all'
            if resource == 'wifi-cap-client':
                discovery = rows.get('discovery-interfaces', '')
                values.update({'caps-man-addresses': rows.get('caps-man-addresses', ''),
                               'discovery-interfaces': '' if discovery == 'none' else discovery,
                               'slaves-datapath': rows.get('slaves-datapath', '')})
            return [{'id': 'settings', 'values': values, 'readOnly': False}]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise RuntimeError('RouterOS не подтвердил таблицу политики')
        bgp_as = {}
        if resource == 'bgp-connections' and any('as' in row for row in rows):
            bgp_as = {row.get('name'): row.get('as') for row in
                      self.router.view_rows('routing/bgp/instance', 'name as', clip=False)}
        result = []
        service_runtime = NETWORK_SERVICE_RUNTIME.get(resource, '').split()
        for row in rows:
            dynamic = row.get('dynamic') in ('true', True)
            if dynamic and resource not in ('routing-tables', 'vrfs'):
                continue
            config = {key: value for key, value in row.items() if key not in POLICY_RUNTIME_FIELDS
                      and key not in service_runtime
                      and (resource not in ROUTING_POLICY_TABLES or key not in ROUTE_STATUS_FIELDS)}
            if resource == 'routing-tables':
                config['fib'] = str(row.get('fib') in ('', 'true', True)).lower()
            if resource == 'bgp-vpls':
                config.pop('current-peers', None)
            if resource in ('routes-ipv4', 'routes-ipv6') and config.get('check-gateway') == 'none':
                del config['check-gateway']
            if table.actions:
                config = {key: value for key, value in config.items()
                          if value != '' and not (key in ('disabled', 'log') and value == 'false')}
            restricted = False
            if resource in WIFI_POLICY_TABLES:
                supported = policy_fields(resource)
                # RouterOS includes inherited and inline settings under the same dotted names.
                profile_details = {key for key in config if resource == 'wifi-configurations'
                                   and key.startswith(('security.', 'channel.', 'datapath.'))}
                restricted = any(key not in supported and key not in profile_details and value != ''
                                 for key, value in config.items())
                config = {key: value for key, value in config.items() if key in supported and value != ''}
                if profile_details:
                    config['has-profile-details'] = True
            if resource in ROUTING_PROTOCOL_TABLES or resource in NETWORK_SERVICE_TABLES:
                # Only expose fields handled by transactions. Other settings, including
                # authentication, make a record read-only until their rollback is supported.
                defaults = ROUTING_PROTOCOL_DEFAULTS.get(resource, NETWORK_SERVICE_DEFAULTS.get(resource, {}))
                if resource == 'bgp-connections' and config.get('instance') in bgp_as:
                    defaults = {**defaults, 'as': bgp_as[config['instance']]}
                supported = policy_fields(resource)
                restricted = any(key not in supported and value != defaults.get(key)
                                 for key, value in config.items())
                if resource == 'ospf-interface-templates' and config.get('passive') == '':
                    config['passive'] = 'true'
                config = {key: value for key, value in config.items()
                          if key in supported and value != '' and not (key in ('disabled', 'passive') and value == 'false')}
            result.append({'id': self.router.record_id(row), 'values': config,
                           'readOnly': restricted or dynamic or any(
                               row.get(flag) in (True, 'true') for flag in ('default', 'builtin', 'managed'))})
        if len({row['id'] for row in result}) != len(result):
            raise RuntimeError('RouterOS вернул повторяющиеся ID записей')
        return result

    @staticmethod
    def fingerprint(resource, rows):
        encoded = [json.dumps((row['values'], row['readOnly']), sort_keys=True) for row in rows]
        if not POLICY_TABLES[resource].ordered:
            encoded.sort()
        return hashlib.sha256(json.dumps(encoded).encode()).hexdigest()

    def read(self, resource, limit, offset):
        rows = self.table(resource)
        return {'resource': resource, 'ordered': POLICY_TABLES[resource].ordered, 'total': len(rows),
                'rows': [{**row, 'position': index} for index, row in enumerate(rows[offset:offset+limit], offset)]}

    def data_ports(self):
        if self._data_ports is None:
            names = {row['orig-mac-address'].lower(): row['name'] for row in
                     self.router.view_rows('interface/ethernet', 'name orig-mac-address', clip=False)
                     if 'orig-mac-address' in row and 'name' in row}
            self._data_ports = {port: names[mac.lower()] for port, mac in self.macs.items()
                                if mac.lower() in names and names[mac.lower()].casefold() != 'lab-mgmt'}
        return self._data_ports

    def resolve(self, values):
        result = {}
        for key, value in values.items():
            if key in POLICY_PORTS or key in POLICY_PORT_LISTS:
                refs = value if key in POLICY_PORT_LISTS else [value]
                ports = [self.data_ports().get(ref) for ref in refs]
                if any(not port for port in ports):
                    raise ValueError('RouterOS не подтвердил порт данных по исходному MAC')
                result[POLICY_PORTS.get(key) or POLICY_PORT_LISTS[key]] = ','.join(ports)
            else:
                result[key] = value
        return result

    def protected(self, resource, values):
        table = POLICY_TABLES[resource]
        if resource == 'wifi-capsman':
            return (values.get('enabled') in ('yes', 'true', True)
                    and not set(values.get('interfaces', '').split(',')) <= set(self.data_ports().values()))
        if resource == 'wifi-cap-client':
            interfaces = {name for name in values.get('discovery-interfaces', '').split(',') if name}
            return (bool(interfaces - set(self.data_ports().values()))
                    or values.get('enabled') == 'yes' and not (interfaces or values.get('caps-man-addresses')))
        if resource == 'vrfs':
            return (values.get('name', '').casefold() == 'main'
                    or not set(values.get('interfaces', '').split(',')) <= set(self.data_ports().values()))
        if resource in ('mpls-interfaces', 'ldp-interfaces', 'ipv6-nd', 'ipv6-nd-prefixes'):
            return values.get('interface') not in self.data_ports().values()
        if resource in NETWORK_SERVICE_PORT_TABLES:
            return values.get('interface') not in self.data_ports().values()
        if resource == 'dhcp-static-leases':
            try:
                service_address(values.get('address', ''), 4)
            except ValueError:
                return True
        if resource in ('bgp-vpls', 'wifi-datapaths') and (resource == 'bgp-vpls' or 'bridge' in values):
            bridge = values.get('bridge')
            return (not bridge or bridge.casefold() == 'lab-mgmt' or any(
                row.get('bridge') == bridge and row.get('interface', '').casefold() == 'lab-mgmt'
                for row in self.router.view_rows('interface/bridge/port', 'bridge interface', clip=False)))
        if resource == 'bgp-vpn':
            return values.get('vrf', '').casefold() in ('main', 'lab-mgmt')
        if resource == 'ospf-interface-templates':
            return values.get('interfaces') not in self.data_ports().values()
        if resource == 'bgp-connections':
            try:
                local, peer = (routing_protocol_text(resource, key, values.get(key, ''))
                               for key in ('local.address', 'remote.address'))
            except ValueError:
                return True
            return local == peer or ip_address(local).version != ip_address(peer).version
        if resource == 'routing-tables':
            return values.get('name', '').casefold() in ('main', 'lab-mgmt')
        if resource == 'routing-rules':
            if values.get('interface') in self.data_ports().values():
                return False
            for key in ('src-address', 'dst-address'):
                try:
                    prefix = ip_network(values.get(key, ''), strict=False)
                except ValueError:
                    continue
                if prefix.prefixlen and not prefix.overlaps(MANAGEMENT_SUBNET):
                    return False
            return True
        if resource in ('routes-ipv4', 'routes-ipv6'):
            try:
                prefix = ip_network(values.get('dst-address', ''), strict=False)
                if prefix.overlaps(MANAGEMENT_SUBNET) and prefix.prefixlen >= MANAGEMENT_SUBNET.prefixlen:
                    return True
                routing_policy_text(resource, 'gateway', values.get('gateway', ''))
            except ValueError:
                return True
            return values.get('routing-table', '').casefold() == 'lab-mgmt'
        if resource == 'address-list-ipv4':
            try:
                return ip_network(values.get('address', ''), strict=False).overlaps(MANAGEMENT_SUBNET)
            except ValueError:
                return True
        if resource == 'simple-queues':
            for entry in values.get('target', '').split(','):
                try:
                    network = ip_network(entry, strict=False)
                except ValueError:
                    if entry not in self.data_ports().values():
                        return True
                else:
                    if not network.prefixlen or network.overlaps(MANAGEMENT_SUBNET):
                        return True
        if resource == 'queue-tree':
            root = values.get('parent', '')
            parents = {row.get('name'): row.get('parent') for row in self.router.view_rows('queue/tree', 'name parent')}
            visited = {values.get('name')}
            while root in parents and root not in visited:
                visited.add(root)
                root = parents[root]
            if root == 'global':
                return 'no-mark' in values.get('packet-mark', '').split(',')
            return root not in self.data_ports().values()
        if not table.actions or resource.endswith('ipv6'):
            return False
        dports = self.data_ports().values()
        if any(values.get(field) in dports for field in ('in-interface', 'out-interface')):
            return False
        if resource in ('filter-ipv4', 'mangle-ipv4') and values.get('chain') == 'forward':
            return False
        for field in ('src-address', 'dst-address'):
            try:
                network = ip_network(values.get(field, ''), strict=False)
                if network.version == 4 and not network.overlaps(MANAGEMENT_SUBNET):
                    return False
            except ValueError:
                continue
        return True

    def referenced(self, resource, values, removing=None, singleton_settings=None):
        name = values.get('name')
        if resource == 'dhcpv6-pools' and any(
                row.get('from-pool') == name for row in
                self.router.view_rows('ipv6/address', 'from-pool', clip=False)):
            return True
        if resource == 'dhcpv6-servers' and any(
                row.get('server') == name and row.get('dynamic') not in ('true', True) for row in
                self.router.view_rows('ipv6/dhcp-server/binding', 'server dynamic', clip=False)):
            return True
        if resource == 'ospf-areas':
            for path in ('routing/ospf/area/range', 'routing/ospf/static-neighbor'):
                if any(row.get('area') == name for row in self.router.view_rows(path, 'area', clip=False)):
                    return True
        for dependent, parents in POLICY_PARENTS.items():
            for parent, field in parents:
                if parent == resource:
                    settings = (singleton_settings or {}).get(dependent)
                    if settings is not None:
                        if settings.get(field) == name:
                            return True
                        continue
                    ignored = (removing or {}).get(dependent, ())
                    for row in self.router.view_rows(POLICY_TABLES[dependent].path, f'.id {field}', clip=False):
                        value = row.get(field)
                        references = str(value).split(',') if field == 'slave-configurations' else (value,)
                        if name in references and row.get('.id') not in ignored:
                            return True
        if resource in WIFI_INTERFACE_REFERENCES:
            field = WIFI_INTERFACE_REFERENCES[resource]
            if any(row.get(field) == name for row in self.router.view_rows('interface/wifi', field, clip=False)):
                return True
        if resource == 'vrfs':
            for dependent in ('routes-ipv4', 'routes-ipv6'):
                ignored = (removing or {}).get(dependent, ())
                if any(row.get('routing-table') == name and row.get('static') == 'true' and row.get('.id') not in ignored
                       for row in self.router.view_rows(POLICY_TABLES[dependent].path, '.id routing-table static', clip=False)):
                    return True
            for path, fields in (('routing/bgp/instance', 'vrf routing-table'),
                                 ('routing/bgp/connection', 'vrf routing-table'), ('routing/ospf/instance', 'vrf')):
                if any(name in row.values() for row in self.router.view_rows(path, fields, clip=False)):
                    return True
        if resource == 'routing-tables':
            for path, fields in (
                ('ip/route', 'routing-table gateway'), ('ipv6/route', 'routing-table gateway'),
                ('routing/rule', 'table'), ('ip/vrf', 'name'),
                ('ip/firewall/mangle', 'new-routing-mark'), ('ipv6/firewall/mangle', 'new-routing-mark'),
                ('routing/bgp/connection', 'routing-table vrf'), ('routing/bgp/template', 'routing-table vrf'),
                ('routing/ospf/instance', 'vrf'),
            ):
                for row in self.router.view_rows(path, fields, clip=False):
                    if any(value == name or value.endswith('@' + name) for value in row.values() if isinstance(value, str)):
                        return True
        if resource == 'queue-types':
            for path, field in (('queue/simple', 'queue'), ('queue/simple', 'total-queue'),
                                ('queue/tree', 'queue'), ('queue/interface', 'queue')):
                if any(name in str(row.get(field, '')).replace(',', '/').split('/')
                       for row in self.router.view_rows(path, field, clip=False)):
                    return True
        if resource in ('simple-queues', 'queue-tree'):
            return any(row.get('parent') == name for row in
                       self.router.view_rows(POLICY_TABLES[resource].path, 'parent', clip=False))
        return False

    @staticmethod
    def matches(resource, row, desired):
        for key, expected in desired.items():
            actual = row.get(key, {'disabled': 'false', 'log': 'false', 'passive': 'false',
                                   'check-gateway': 'none'}.get(key, ''))
            if actual == expected:
                continue
            if resource in ('routes-ipv4', 'routes-ipv6') and key == 'gateway':
                if actual.removesuffix('@main') == expected.removesuffix('@main'):
                    continue
            if key in ('src-address', 'dst-address', 'address', 'target', 'to-addresses',
                       'protocol', 'gateway', 'local.address', 'remote.address', 'afi'):
                try:
                    normalize = routing_policy_text if resource in ROUTING_POLICY_TABLES else policy_text
                    if normalize(resource, key, actual) == expected:
                        continue
                except ValueError:
                    pass
            if key in ('pcq-classifier', 'connection-state', 'request') and set(actual.split(',')) == set(expected.split(',')):
                continue
            if resource in WIFI_POLICY_TABLES and key in (*WIFI_LIST_FIELDS, 'interfaces', 'discovery-interfaces') and (
                    set(actual.split(',')) == set(expected.split(','))):
                continue
            if (key in (*TARGET_FIELDS, 'export.redistribute') or resource == 'vrfs' and key == 'interfaces'
                    or resource == 'bgp-connections' and key == 'afi'):
                if set(actual.split(',')) == set(expected.split(',')):
                    continue
            if (resource in ('ipv6-nd', 'ipv6-nd-prefixes') and (key.endswith('lifetime') or key == 'ra-interval')
                    or resource in NETWORK_SERVICE_TABLES and key in ('lease-time', 'cache-max-ttl')):
                try:
                    if [duration_seconds(value) for value in actual.split('-')] == [
                            duration_seconds(value) for value in expected.split('-')]:
                        continue
                except ValueError:
                    pass
            return False
        return True

    def preview(self, step, rows=None, removing=None, tables=None):
        resource, action = step['resource'], step['action']
        if rows is None:
            rows = self.table(resource)
        ids = [row['id'] for row in rows]
        identifier, anchor = step.get('recordId'), step.get('before')
        if resource == 'vrfs' and action in ('add', 'move') and anchor is None:
            anchor = next((row['id'] for row in rows if row['values'].get('name') == 'main'), None)
            if anchor is None:
                return {'conflict': True, 'detail': 'RouterOS не вернул системную VRF main'}
        if (identifier is not None and identifier not in ids or anchor is not None and anchor not in ids
                or identifier is not None and anchor == identifier):
            return {'conflict': True, 'detail': 'Запись или позиция в таблице RouterOS изменилась'}
        position = ids.index(identifier) if identifier else None
        current = rows[position] if position is not None else None
        values = self.resolve(step['values'])
        previous = current['values'] if current else {}
        desired = {**previous, **values}
        if current and current['readOnly']:
            return {'conflict': True, 'detail': 'Системная запись доступна только для чтения'}
        if current and self.protected(resource, previous) or action in ('add', 'update') and self.protected(
                resource, desired):
            return {'conflict': True, 'detail': 'Запись должна относиться к трафику вне сети управления CHR'}
        if action in ('add', 'update'):
            for parent, field in POLICY_PARENTS.get(resource, ()):
                if resource == 'dhcpv6-servers' and desired.get(field) in (None, 'static-only'):
                    continue
                if resource in WIFI_POLICY_TABLES and not desired.get(field):
                    continue
                parents = (tables or {}).get(parent)
                if parents is None:
                    parents = self.table(parent)
                wanted = desired.get(field, '').split(',') if field == 'slave-configurations' else [desired.get(field)]
                matched = [row['values'] for row in parents if row['values'].get('name') in wanted]
                if not set(wanted) <= {row.get('name') for row in matched}:
                    detail = ('Сначала создайте указанный профиль Wi-Fi' if resource in WIFI_POLICY_TABLES else
                              'Сначала создайте указанный пул DHCPv6' if resource == 'dhcpv6-servers' else
                              'Сначала создайте указанную VRF, область или экземпляр протокола')
                    return {'conflict': True, 'detail': detail}
                if resource == 'dhcpv6-servers' and field == 'address-pool' and matched[0].get('prefix-length') != '128':
                    return {'conflict': True, 'detail': 'Для выдачи адресов DHCPv6 используйте пул с длиной /128'}
            if resource == 'dhcpv6-pools' and int(desired['prefix-length']) < ip_network(desired['prefix']).prefixlen:
                return {'conflict': True, 'detail': 'Длина выдаваемого префикса меньше длины префикса пула'}
            if resource == 'dhcp-clients' and 'default-route-distance' in values and (
                    desired.get('add-default-route', 'yes') == 'no'
                    or current and 'default-route-distance' not in previous):
                return {'conflict': True, 'detail': 'Для изменения расстояния сначала включите добавление маршрута'}
            if resource == 'ntp-peers' and int(desired.get('min-poll', '6')) >= int(desired.get('max-poll', '10')):
                return {'conflict': True, 'detail': 'Минимальный интервал опроса NTP должен быть меньше максимального'}
            if resource == 'vrfs' and any(
                    row['id'] != identifier and row['values'].get('name') != 'main'
                    and set(desired['interfaces'].split(',')) & set(row['values'].get('interfaces', '').split(','))
                    for row in rows):
                return {'conflict': True, 'detail': 'Один из портов уже входит в другую VRF'}
            if resource == 'ipv6-nd-prefixes':
                try:
                    preferred = duration_seconds(desired.get('preferred-lifetime', '1w'))
                    valid = duration_seconds(desired.get('valid-lifetime', '4w2d'))
                except ValueError:
                    return {'conflict': True, 'detail': 'Укажите конечные сроки жизни префикса ND'}
                if preferred > valid:
                    return {'conflict': True, 'detail': 'Предпочтительный срок префикса превышает действительный'}
        if resource == 'routing-rules' and action in ('add', 'update'):
            if desired.get('action', '').startswith('lookup') and not desired.get('table'):
                return {'conflict': True, 'detail': 'Укажите таблицу для поиска маршрута'}
            families = {ip_network(desired[key], strict=False).version for key in ('src-address', 'dst-address')
                        if desired.get(key)}
            if len(families) > 1 or families == {4} and int(desired.get('min-prefix', '0')) > 32:
                return {'conflict': True, 'detail': 'Согласуйте семейство адресов и длину префикса правила'}
        if action == 'remove':
            recoverable = policy_fields(resource) | set(POLICY_DEFAULT_FIELDS.get(resource, '').split())
            singleton_settings = {item: records[0]['values'] for item, records in (tables or {}).items()
                                  if POLICY_TABLES[item].singleton}
            if previous.keys() - recoverable or self.referenced(resource, previous, removing, singleton_settings):
                return {'conflict': True, 'detail': 'Запись используется или содержит параметры вне обратимого удаления'}
        if action == 'add' and 'name' in values and any(row['values'].get('name') == values['name'] for row in rows):
            return {'conflict': True, 'detail': 'Запись с таким именем уже есть'}
        if action == 'update' and 'name' in values and values['name'] != previous.get('name'):
            return {'conflict': True, 'detail': 'Сохраните имя существующей записи или создайте новую'}
        if resource == 'route-filters' and action == 'update' and desired['chain'] != previous['chain']:
            return {'conflict': True, 'detail': 'Сохраните цепочку правила фильтра'}
        others = [item for item in ids if item != identifier]
        destination = others.index(anchor) if anchor is not None else len(others)
        if action in ('update', 'remove'):
            destination = position
        return {**({'anchor': anchor} if resource == 'vrfs' else {}),
                'tableState': self.fingerprint(resource, rows), 'previous': current, 'position': position,
                'newPosition': destination, 'values': values, 'wouldChange': (
                    destination != position if action == 'move' else
                    not self.matches(resource, previous, values) if action == 'update' else True)}

    @staticmethod
    def simulate(rows, step, preview, index):
        if not preview.get('wouldChange'):
            return rows
        action, position = step['action'], preview['position']
        values = preview['values']
        result = rows.copy()
        if action == 'add':
            result.insert(preview['newPosition'], {'id': f'planned-{index}', 'readOnly': False, 'values': values})
        elif action == 'remove':
            result.pop(position)
        elif action == 'update':
            row = result[position]
            result[position] = {**row, 'values': {**row['values'], **values}}
        else:
            row = result.pop(position)
            result.insert(preview['newPosition'], row)
        return result

    def apply(self, step, expected_hash):
        resource, action = step['resource'], step['action']
        table = POLICY_TABLES[resource]
        rows = self.table(resource)
        if self.fingerprint(resource, rows) != expected_hash:
            return {'conflict': True}
        preview = self.preview(step, rows)
        if preview.get('conflict') or not preview['wouldChange']:
            return {**preview, 'changed': False}
        endpoint = f'/rest/{table.path}'
        identifier, anchor = step.get('recordId'), preview.get('anchor', step.get('before'))
        position, destination = preview['position'], preview['newPosition']
        values = preview['values']
        unchanged = rows.copy()
        if identifier is not None:
            unchanged.pop(position)
        if action == 'add':
            data = self.insert(resource, values, anchor)
            identifier = self.router.record_id(data)
        elif action == 'update':
            self.patch(resource, identifier, values)
        elif action == 'remove':
            self.router.request('DELETE', f'{endpoint}/{identifier}')
        else:
            self.move(endpoint, identifier, anchor)
        after = self.table(resource)
        current = next((row for row in after if row['id'] == identifier), None)
        survivors = [row for row in after if row != current]
        if (survivors != unchanged or (current is None) != (action == 'remove')
                or current and table.ordered and after.index(current) != destination
                or current and action in ('add', 'update') and not self.matches(resource, current['values'], values)
                or action == 'move' and current != preview['previous']):
            raise RuntimeError('RouterOS не подтвердил параметры и порядок записей')
        receipt = {'before': preview['previous'], 'after': current, 'beforePosition': position,
                   'afterPosition': after.index(current) if current else None, 'beforeHash': expected_hash,
                   'afterHash': self.fingerprint(resource, after)}
        return {'changed': True, 'policyReceipt': receipt}

    def insert(self, resource, values, anchor):
        body = {**values, **({'place-before': anchor} if anchor else {})}
        if resource == 'routing-tables' and body['fib'] == 'false':
            del body['fib']
        if resource == 'ospf-interface-templates' and body.get('passive') == 'false':
            del body['passive']
        return self.router.request('PUT', f'/rest/{POLICY_TABLES[resource].path}', body)

    def patch(self, resource, identifier, values):
        endpoint = f'/rest/{POLICY_TABLES[resource].path}'
        if resource == 'wifi-cap-client' and values.get('slaves-datapath') == '':
            data = self.router.request('POST', '/rest/execute', {
                'script': '/interface wifi cap set !slaves-datapath; :put "CAP-DATAPATH-CLEARED";',
                'as-string': '',
            }, limit=4096)
            if not isinstance(data, dict) or data.get('ret', '').strip() != 'CAP-DATAPATH-CLEARED':
                raise RuntimeError('RouterOS не подтвердил сброс профиля Datapath CAP Client')
            values = {key: value for key, value in values.items() if key != 'slaves-datapath'}
        if resource == 'ospf-interface-templates' and values.get('passive') == 'false':
            self.router.request('POST', f'{endpoint}/unset', {'.id': identifier, 'value-name': 'passive'})
            values = {key: value for key, value in values.items() if key != 'passive'}
        if values:
            if POLICY_TABLES[resource].singleton:
                self.router.request('POST', f'{endpoint}/set', values)
            else:
                self.router.request('PATCH', f'{endpoint}/{identifier}', values)

    def move(self, endpoint, identifier, before):
        self.router.request('POST', f'{endpoint}/move', {'.id': identifier, **({'destination': before} if before else {})})

    def undo(self, step, receipt, dry_run, removing=None, singleton_settings=None):
        resource, action = step['resource'], step['action']
        table = POLICY_TABLES[resource]
        rows = self.table(resource)
        current = self.fingerprint(resource, rows)
        if current == receipt['beforeHash']:
            return True
        if current != receipt['afterHash']:
            return False
        endpoint = f'/rest/{table.path}'
        previous, after = receipt['before'], receipt['after']
        position = receipt['afterPosition']
        target = rows[position] if table.ordered and position is not None else None
        if after and not table.ordered:
            matches = [row for row in rows if row['values'] == after['values'] and row['readOnly'] == after['readOnly']]
            if len(matches) != 1:
                return False
            target = matches[0]
        if target and target['values'] != after['values']:
            return False
        if action == 'add' and self.referenced(resource, target['values'], removing, singleton_settings):
            return False
        if dry_run:
            return True
        if action == 'update':
            changed_fields = self.resolve(step['values']).keys()
            unsettable = (ROUTING_RULE_SELECTORS if resource == 'routing-rules' else
                          ROUTING_PROTOCOL_UNSET.get(resource, NETWORK_SERVICE_UNSET.get(resource,
                                                                                         WIFI_UNSET.get(resource, set()))))
            selectors = (unsettable & changed_fields) - previous['values'].keys()
            restore = {key: previous['values'].get(key, {
                'disabled': 'false', 'log': 'false', 'passive': 'false', 'passthrough': 'true',
                'check-gateway': 'none'}.get(key, ''))
                for key in changed_fields if key not in selectors}
            self.patch(resource, target['id'], restore)
            for key in sorted(selectors):
                self.router.request('POST', f'{endpoint}/unset', {'.id': target['id'], 'value-name': key})
        elif action == 'add':
            self.router.request('DELETE', f'{endpoint}/{target["id"]}')
        else:
            survivors = [row for row in rows if row != target]
            old_position = receipt['beforePosition']
            anchor = survivors[old_position]['id'] if table.ordered and old_position < len(survivors) else None
            if action == 'move':
                self.move(endpoint, target['id'], anchor)
            else:
                self.insert(resource, previous['values'], anchor)
        return self.fingerprint(resource, self.table(resource)) == receipt['beforeHash']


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

    def run(self, command, timeout=40, *, paged=False):
        if self.legacy:
            marker = secrets.token_hex(8).encode()
            self.socket.sendall(command.encode() + b'\r:put "' + marker + b'"\r')
            result = self.read(lambda data: marker in data.splitlines() and PROMPT.search(data), timeout)
            if marker not in result.splitlines():
                raise RuntimeError(f'{self.node}: command timed out: {command.split()[0]}')
            result = result.split(b'\n' + marker, 1)[0].split(b'\r' + marker, 1)[0]
            return result.decode(errors='replace').replace('\r', '')
        self.socket.sendall(command.encode() + b'\r')
        sent_at = -1

        def finished(data):
            nonlocal sent_at
            if paged and len(data) != sent_at and re.search(rb'-- \[Q quit[^\r\n]*\s*$', data, re.I):
                self.socket.sendall(b'd')
                sent_at = len(data)
            return b'\n' in data and PROMPT.search(data)

        result = self.read(finished, timeout)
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
        staged = self.run(':if ([:len [/file/find where name~"[.]npk$"]] > 0) do={ :put "LAB-EXISTS" }')
        if 'LAB-EXISTS' in staged.splitlines():
            raise RuntimeError('На CHR уже есть подготовленные файлы NPK. Проверьте раздел Files перед перезагрузкой')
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

    def import_script(self, source, filename, *, report_lines=False):
        file_name = f'{filename}.txt' if self.legacy else filename
        existing = f'[/file find where name={file_name}]'
        self.run(f':if ([:len {existing}] > 0) do={{ /file remove {existing} }}')
        quoted = quote_rsc_file(source)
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
            startup = filename == 'lab-start.rsc'
            command = f'/import file-name={file_name}'
            if startup and report_lines:
                result = self.run(f':onerror e in={{ {command} verbose=yes; :put "LAB-START-OK" }} '
                                  'do={ :put ("LAB-START-ERROR=" . $e) }', timeout=120, paged=True)
                success = 'LAB-START-OK' in result.splitlines()
            else:
                result = self.run(command, timeout=120)
                success = 'successfully' in result
            if not success:
                if startup:
                    raise StartupImportError(result)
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
