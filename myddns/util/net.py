"""net utilities: private-network check and request IP string."""

import ipaddress


def _parse_ip(s: str):
    try:
        ip = ipaddress.ip_address(s)
    except ValueError:
        return None
    # Go net.ParseIP accepts IPv4-mapped IPv6 and treats them as IPv4
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def _is_loopback(ip) -> bool:
    return ip.is_loopback


def _is_private(ip) -> bool:
    # Go ip.IsPrivate: 10/8, 172.16/12, 192.168/16, fc00::/7
    if isinstance(ip, ipaddress.IPv4Address):
        return (
            ip in ipaddress.ip_network("10.0.0.0/8")
            or ip in ipaddress.ip_network("172.16.0.0/12")
            or ip in ipaddress.ip_network("192.168.0.0/16")
        )
    return ip in ipaddress.ip_network("fc00::/7")


def _is_link_local_unicast(ip) -> bool:
    # Go: 169.254/16, fe80::/10
    if isinstance(ip, ipaddress.IPv4Address):
        return ip in ipaddress.ip_network("169.254.0.0/16")
    return ip in ipaddress.ip_network("fe80::/10")


def is_private_network(remote_addr: str) -> bool:
    if remote_addr.startswith("["):  # ipv6
        idx = remote_addr.rfind("]")
        if idx != -1:
            remote_addr = remote_addr[1:idx]
        else:
            return False
    else:  # ipv4 (strip optional port)
        idx = remote_addr.rfind(":")
        if idx != -1:
            remote_addr = remote_addr[:idx]

    ip = _parse_ip(remote_addr)
    if ip is not None:
        return _is_loopback(ip) or _is_private(ip) or _is_link_local_unicast(ip)
    return False


def is_blocked_outbound_target(host: str) -> bool:
    """True when host is an IP literal that must not be fetched (loopback, private,
    link-local, reserved, multicast or unspecified). Hostnames are not resolved here."""
    ip = _parse_ip(host or "")
    if ip is None:
        return False
    return (ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_reserved
            or ip.is_multicast or ip.is_unspecified
            or _is_private(ip) or _is_link_local_unicast(ip))


def get_request_ip_str(headers: dict, remote_addr: str) -> str:
    """Extract request IP string; headers is a case-insensitive mapping."""
    addr = "Remote: " + remote_addr
    real_ip = headers.get("X-Real-IP", "")
    if real_ip:
        addr += " ,Real-IP: " + real_ip
    forwarded = headers.get("X-Forwarded-For", "")
    if forwarded:
        addr += " ,Forwarded-For: " + forwarded
    return addr