# RouterOS lab CE. ether1 is L2, ether2 is L3, and ce-lan simulates a LAN.
/system/identity/set name=CE1
/interface/bridge/add name=ce-lan protocol-mode=none
/ip/address/add address=192.0.2.11/24 interface=ether1
/ip/address/add address=172.20.1.2/30 interface=ether2
/ip/address/add address=192.168.11.1/24 interface=ce-lan

# Advertise local connected and OSPF routes only within the assigned site block.
/routing/filter/rule/add chain=cust-a-from-pe rule="if (dst in 192.168.0.0/16 && dst-len in 22-32) { accept; }"
/routing/filter/rule/add chain=cust-a-local-lans rule="if (dst in 192.168.8.0/22 && dst-len in 22-32) { accept; }"
/routing/bgp/instance/add name=cust-a-pe as=65100 router-id=192.168.11.1
/routing/bgp/connection/add name=to-R1 instance=cust-a-pe afi=ip local.role=ebgp local.address=172.20.1.2 remote.address=172.20.1.1/32 remote.as=65000 connect=yes listen=no input.filter=cust-a-from-pe output.filter-chain=cust-a-local-lans output.redistribute=connected,ospf
