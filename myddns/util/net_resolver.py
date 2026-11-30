"""net_resolver utilities.

Custom DNS resolution is implemented with dnspython. HTTP clients route
hostname resolution through resolve_host() so -dns applies everywhere,
mirroring Go's dialer.Resolver behavior.
"""

import socket
import time
from urllib.parse import urlparse

import dns.resolver

from myddns.util.messages import log

BACKUP_DNS = ["1.1.1.1", "8.8.8.8", "9.9.9.9", "223.5.5.5"]

_custom_dns = None  # (server_ip, port, protocol)
_resolver = None


def init_backup_dns(custom_dns: str, lang: str):
    global BACKUP_DNS
    if custom_dns:
        BACKUP_DNS = [custom_dns]
        return
    if lang == "zh":
        BACKUP_DNS = ["223.5.5.5", "114.114.114.114", "119.29.29.29"]


def set_dns(dns_server: str):
    """Set custom DNS. Accepts '8.8.8.8', '8.8.8.8:53', 'tcp://8.8.8.8'."""
    global _custom_dns, _resolver
    s = dns_server
    if "://" not in s:
        s = "udp://" + s
    parsed = urlparse(s)
    protocol = "tcp" if (parsed.scheme or "").lower() == "tcp" else "udp"
    host = parsed.hostname or ""
    port = parsed.port or 53
    _custom_dns = (host, port, protocol)
    r = dns.resolver.Resolver(configure=False)
    r.nameservers = [host]
    r.port = port
    r.timeout = 5
    r.lifetime = 10
    _resolver = r


def get_custom_dns():
    return _custom_dns


def resolve_host(name: str) -> list:
    """Resolve a hostname honoring the custom DNS server, like dialer.Resolver."""
    # literal IP?
    try:
        import ipaddress
        ipaddress.ip_address(name)
        return [name]
    except ValueError:
        pass
    if _resolver is not None:
        addrs = []
        errors = []
        for rdtype in ("A", "AAAA"):
            try:
                ans = _resolver.resolve(name, rdtype)
                addrs.extend(rr.address for rr in ans)
            except Exception as e:  # noqa: BLE001
                errors.append(e)
        if addrs:
            return addrs
        raise OSError(f"lookup {name}: {errors[0] if errors else 'no answer'}")
    infos = socket.getaddrinfo(name, None)
    return list({info[4][0] for info in infos})


def lookup_host(url: str):
    """Resolve hostname of a URL. Raises on error."""
    from myddns.util.string_util import to_hostname
    name = to_hostname(url)
    # strip port if present (Go LookupHost fails on host:port, keep simple)
    resolve_host(name)


def _is_dns_err(e: Exception) -> bool:
    msg = str(e)
    return "[::1]:53: read: connection refused" in msg or "Connection refused" in msg


def wait_internet(addresses: list):
    """Block until Internet is connected."""
    delay = 5
    retry_times = 0
    failed = False
    while True:
        for addr in addresses:
            try:
                lookup_host(addr)
                if failed:
                    log("msg.network_connected")
                return
            except Exception as e:  # noqa: BLE001
                err = e
            failed = True
            log("msg.waiting_network", err)
            log("msg.retry_after", "5s")
            if _is_dns_err(err) or retry_times > 0:
                server = BACKUP_DNS[retry_times % len(BACKUP_DNS)]
                log("msg.local_dns_failed", server)
                set_dns(server)
                retry_times += 1
            time.sleep(delay)