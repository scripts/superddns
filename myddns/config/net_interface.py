"""netInterface configuration."""

import ipaddress
import socket

import psutil

_IPV6_UNICAST = ipaddress.ip_network("2000::/3")


def get_net_interface():
    """Returns (ipv4_interfaces, ipv6_interfaces, err).

    Each interface: {"name": str, "address": [str, ...]}
    Only UP interfaces; IPv4 any global unicast, IPv6 within 2000::/3.
    """
    ipv4_interfaces = []
    ipv6_interfaces = []
    try:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
    except Exception as e:  # noqa: BLE001
        print("net.Interfaces failed, err:", str(e))
        return ipv4_interfaces, ipv6_interfaces, e

    for name, items in addrs.items():
        st = stats.get(name)
        if st is None or not st.isup:
            continue
        ipv4 = []
        ipv6 = []
        for a in items:
            ipstr = (a.address or "").split("%")[0]
            try:
                ip = ipaddress.ip_address(ipstr)
            except ValueError:
                continue
            if ip.is_unspecified or ip.is_multicast:
                continue
            if isinstance(ip, ipaddress.IPv4Address):
                ipv4.append(ipstr)
            elif ip in _IPV6_UNICAST:
                ipv6.append(ipstr)
        if ipv4:
            ipv4_interfaces.append({"name": name, "address": ipv4})
        if ipv6:
            ipv6_interfaces.append({"name": name, "address": ipv6})
    return ipv4_interfaces, ipv6_interfaces, None