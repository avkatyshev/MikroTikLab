# RouterOS 7.25.2. Use on a clean lab router.
/system/identity/set name=R3

# Core link MTU
/interface/ethernet/set ether1 mtu=1600
/interface/ethernet/set ether2 mtu=1600
/interface/ethernet/set ether3 mtu=1600

# OSPF underlay
/interface/bridge/add name=lo-core protocol-mode=none
/ip/address/add address=10.255.0.3/32 interface=lo-core
/ip/address/add address=10.0.23.2/30 interface=ether1
/ip/address/add address=10.0.34.1/30 interface=ether2
/ip/address/add address=10.0.35.1/30 interface=ether3
/routing/ospf/instance/add name=ospf-core version=2 router-id=10.255.0.3 disabled=no
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-core disabled=no
/routing/ospf/interface-template/add area=backbone interfaces=lo-core passive
/routing/ospf/interface-template/add area=backbone interfaces=ether1 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=ether3 type=ptp

# MPLS transport and LDP
/mpls/interface/add interface=ether1 mpls-mtu=1600
/mpls/interface/add interface=ether2 mpls-mtu=1600
/mpls/interface/add interface=ether3 mpls-mtu=1600
/mpls/ldp/add afi=ip lsr-id=10.255.0.3 transport-addresses=10.255.0.3 disabled=no
/mpls/ldp/interface/add interface=ether1 accept-dynamic-neighbors=yes
/mpls/ldp/interface/add interface=ether2 accept-dynamic-neighbors=yes
/mpls/ldp/interface/add interface=ether3 accept-dynamic-neighbors=yes

# MP-iBGP for VPLS and IPv4 L3VPN
/routing/bgp/instance/add name=core as=65000 router-id=10.255.0.3 cluster-id=10.255.0.254
/routing/bgp/connection/add name=to-PE-R1 instance=core local.address=10.255.0.3 local.role=ibgp-rr connect=no listen=yes remote.address=10.255.0.1/32 remote.as=65000 afi=l2vpn,vpnv4
/routing/bgp/connection/add name=to-PE-R4 instance=core local.address=10.255.0.3 local.role=ibgp-rr connect=no listen=yes remote.address=10.255.0.4/32 remote.as=65000 afi=l2vpn,vpnv4
/routing/bgp/connection/add name=to-PE-R6 instance=core local.address=10.255.0.3 local.role=ibgp-rr connect=no listen=yes remote.address=10.255.0.6/32 remote.as=65000 afi=l2vpn,vpnv4
