# RouterOS 7.25.2. Use on a clean lab router.
/system/identity/set name=R4

# Core link MTU
/interface/ethernet/set ether1 mtu=1600

# OSPF underlay
/interface/bridge/add name=lo-core protocol-mode=none
/ip/address/add address=10.255.0.4/32 interface=lo-core
/ip/address/add address=10.0.34.2/30 interface=ether1
/routing/ospf/instance/add name=ospf-core version=2 router-id=10.255.0.4 disabled=no
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-core disabled=no
/routing/ospf/interface-template/add area=backbone interfaces=lo-core passive
/routing/ospf/interface-template/add area=backbone interfaces=ether1 type=ptp

# MPLS transport and LDP
/mpls/interface/add interface=ether1 mpls-mtu=1600
/mpls/ldp/add afi=ip lsr-id=10.255.0.4 transport-addresses=10.255.0.4 disabled=no
/mpls/ldp/interface/add interface=ether1 accept-dynamic-neighbors=yes

# MP-iBGP for VPLS and IPv4 L3VPN
/routing/bgp/instance/add name=core as=65000 router-id=10.255.0.4
/routing/bgp/connection/add name=to-RR-R2 instance=core local.address=10.255.0.4 local.role=ibgp connect=yes listen=no remote.address=10.255.0.2/32 remote.as=65000 afi=l2vpn,vpnv4
/routing/bgp/connection/add name=to-RR-R3 instance=core local.address=10.255.0.4 local.role=ibgp connect=yes listen=no remote.address=10.255.0.3/32 remote.as=65000 afi=l2vpn,vpnv4

# One transparent Ethernet service. ether2 is the attachment circuit.
/interface/bridge/add name=br-cust-a-l2 protocol-mode=none
/interface/bridge/port/add bridge=br-cust-a-l2 interface=ether2
/routing/bgp/vpls/add name=cust-a-l2 disabled=no rd=10.255.0.4:100 site-id=4 import-route-targets=65000:100 export-route-targets=65000:100 pw-type=vpls pw-l2mtu=1504 pw-control-word=enabled bridge=br-cust-a-l2 bridge-horizon=100

# Routed IPv4 L3VPN. ether3 is a dedicated CE link in cust-a-l3.
/ip/vrf/add name=cust-a-l3 interfaces=ether3 place-before=[/ip/vrf/find where name=main]
:for i from=1 to=30 do={ :if ([:len [/routing/table/find where name="cust-a-l3"]] = 0) do={ :delay 100ms } }
/ip/address/add address=172.20.4.1/30 interface=ether3

# eBGP towards the CE and VPNv4 export from the customer VRF.
/routing/filter/rule/add chain=cust-a-from-ce rule="if (dst in 192.168.44.0/22 && dst-len in 22-32) { set bgp-large-communities 65000:200:2; accept; }"
/routing/filter/rule/add chain=cust-a-to-ce rule="if (dst in 192.168.0.0/16 && dst-len in 22-32) { accept; }"
/routing/bgp/instance/add name=cust-a-ce as=65000 router-id=10.255.0.4 vrf=cust-a-l3 routing-table=cust-a-l3
/routing/bgp/connection/add name=to-CE2 instance=cust-a-ce vrf=cust-a-l3 routing-table=cust-a-l3 afi=ip local.role=ebgp local.address=172.20.4.1 remote.address=172.20.4.2/32 remote.as=65100 output.as-override=yes connect=no listen=yes input.filter=cust-a-from-ce output.filter-chain=cust-a-to-ce output.redistribute=bgp-mpls-vpn
/routing/bgp/vpn/add name=cust-a-l3 instance=core vrf=cust-a-l3 route-distinguisher=10.255.0.4:200 label-allocation-policy=per-vrf import.route-targets=65000:200 export.route-targets=65000:200 export.redistribute=bgp export.filter-chain=cust-a-from-ce disabled=no
