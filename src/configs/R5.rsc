# RouterOS 7.25.2. Use on a clean lab router.
/system/identity/set name=R5

# Core link MTU
/interface/ethernet/set ether1 mtu=1600
/interface/ethernet/set ether2 mtu=1600
/interface/ethernet/set ether3 mtu=1600

# OSPF underlay
/interface/bridge/add name=lo-core protocol-mode=none
/ip/address/add address=10.255.0.5/32 interface=lo-core
/ip/address/add address=10.0.25.2/30 interface=ether1
/ip/address/add address=10.0.35.2/30 interface=ether2
/ip/address/add address=10.0.56.1/30 interface=ether3
/routing/ospf/instance/add name=ospf-core version=2 router-id=10.255.0.5 disabled=no
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-core disabled=no
/routing/ospf/interface-template/add area=backbone interfaces=lo-core passive
/routing/ospf/interface-template/add area=backbone interfaces=ether1 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=ether3 type=ptp

# MPLS transport and LDP
/mpls/interface/add interface=ether1 mpls-mtu=1600
/mpls/interface/add interface=ether2 mpls-mtu=1600
/mpls/interface/add interface=ether3 mpls-mtu=1600
/mpls/ldp/add afi=ip lsr-id=10.255.0.5 transport-addresses=10.255.0.5 disabled=no
/mpls/ldp/interface/add interface=ether1 accept-dynamic-neighbors=yes
/mpls/ldp/interface/add interface=ether2 accept-dynamic-neighbors=yes
/mpls/ldp/interface/add interface=ether3 accept-dynamic-neighbors=yes
