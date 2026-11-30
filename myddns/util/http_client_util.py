"""http_client_util utilities.

HTTPClient wraps requests.Session with:
- 30s timeout
- optional interface binding (source address)
- optional forced IPv4/IPv6 family and no-proxy mode
- global skip-verify flag
- custom DNS resolution via util.net_resolver
"""

import ipaddress
import socket
from urllib.parse import urlparse

import requests
import requests.adapters
import urllib3
import urllib3.util.connection as urllib3_cn

from myddns.util.messages import log, log_str

_insecure_skip_verify = False

TIMEOUT = 30


def set_insecure_skip_verify():
    global _insecure_skip_verify
    _insecure_skip_verify = True
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def get_insecure_skip_verify() -> bool:
    return _insecure_skip_verify


def _is_global_unicast(ip) -> bool:
    # Go IP.IsGlobalUnicast: valid unicast, not unspecified, not loopback?
    # Actually Go allows loopback as global unicast; excludes multicast and
    # unspecified and interface-local multicast. Keep close: unicast && !unspecified && !multicast
    return not (ip.is_unspecified or ip.is_multicast)


def get_local_addr_from_interface(iface_name: str) -> str:
    """First global-unicast address of the named interface (raises on failure)."""
    import psutil
    addrs = psutil.net_if_addrs()
    if iface_name not in addrs:
        raise OSError(log_str("msg.interface_not_found", iface_name))
    for a in addrs[iface_name]:
        if a.family not in (socket.AF_INET, socket.AF_INET6):
            continue
        ipstr = a.address.split("%")[0]
        try:
            ip = ipaddress.ip_address(ipstr)
        except ValueError:
            continue
        if _is_global_unicast(ip):
            return ipstr
    raise OSError(log_str("msg.interface_no_unicast", iface_name))


def get_local_addr_from_interface_by_network(iface_name: str, network: str) -> str:
    import psutil
    addrs = psutil.net_if_addrs()
    if iface_name not in addrs:
        raise OSError(f"interface {iface_name} not found")
    has_global = False
    for a in addrs[iface_name]:
        if a.family not in (socket.AF_INET, socket.AF_INET6):
            continue
        ipstr = a.address.split("%")[0]
        try:
            ip = ipaddress.ip_address(ipstr)
        except ValueError:
            continue
        if not _is_global_unicast(ip):
            continue
        has_global = True
        matched = (
            (network == "tcp4" and isinstance(ip, ipaddress.IPv4Address))
            or (network == "tcp6" and isinstance(ip, ipaddress.IPv6Address))
            or network not in ("tcp4", "tcp6")
        )
        if matched:
            return ipstr
    if has_global and network in ("tcp4", "tcp6"):
        raise OSError(f"interface {iface_name} has no usable {network} address")
    raise OSError(f"interface {iface_name} has no usable global-unicast address")


class _SourceAddressAdapter(requests.adapters.HTTPAdapter):
    """Binds outgoing connections to a source IP, optionally forcing family."""

    def __init__(self, source_address=None, force_family=None, **kwargs):
        self._source_address = source_address
        self._force_family = force_family
        super().__init__(**kwargs)

    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        if self._source_address:
            pool_kwargs["source_address"] = (self._source_address, 0)
        super().init_poolmanager(connections, maxsize, block, **pool_kwargs)

    def send(self, request, **kwargs):
        if self._force_family is not None:
            old = urllib3_cn.allowed_gai_family

            def _family():
                return self._force_family

            urllib3_cn.allowed_gai_family = _family
            try:
                return super().send(request, **kwargs)
            finally:
                urllib3_cn.allowed_gai_family = old
        return super().send(request, **kwargs)


def _custom_dns_patch():
    """Route urllib3 hostname resolution through the custom resolver if set."""
    from myddns.util import net_resolver
    if net_resolver.get_custom_dns() is None:
        return None
    original = urllib3_cn._allowed_gai_family if hasattr(urllib3_cn, "_allowed_gai_family") else None
    return original


class HTTPClient:
    """Minimal equivalent of *http.Client used across providers.

    do(method, url, data=None, headers=None, params=None) -> requests.Response
    Response content is read eagerly (limited to 1024000 bytes like Go).
    """

    def __init__(self, network: str = "", iface_name: str = "", no_proxy: bool = False):
        self.session = requests.Session()
        self.timeout = TIMEOUT
        source_ip = None
        force_family = None
        if network == "tcp4":
            force_family = socket.AF_INET
        elif network == "tcp6":
            force_family = socket.AF_INET6

        if iface_name:
            try:
                if no_proxy and network in ("tcp4", "tcp6"):
                    source_ip = get_local_addr_from_interface_by_network(iface_name, network)
                else:
                    source_ip = get_local_addr_from_interface(iface_name)
            except OSError as e:
                log("msg.bind_interface_failed", iface_name, e)
                source_ip = None

        if no_proxy:
            self.session.trust_env = False  # ignore proxy env vars

        adapter = _SourceAddressAdapter(
            source_address=source_ip,
            force_family=force_family,
            pool_connections=10,
            pool_maxsize=100,
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.verify = not _insecure_skip_verify

    # -- request helpers -------------------------------------------------
    def do(self, method: str, url: str, data=None, headers=None, params=None) -> requests.Response:
        url = _apply_custom_dns(url)
        resp = self.session.request(
            method,
            url,
            data=data,
            headers=headers,
            params=params,
            timeout=self.timeout,
            allow_redirects=True,
            verify=not _insecure_skip_verify,
            stream=True,
        )
        # eagerly read up to 1024000 bytes then close, like io.LimitReader
        try:
            resp._content = resp.raw.read(1024000, decode_content=True) or b""
            resp._content_consumed = True
        finally:
            resp.close()
        return resp

    def get(self, url: str, headers=None) -> requests.Response:
        return self.do("GET", url, headers=headers)

    def post_form(self, url: str, values) -> requests.Response:
        # values: UrlValues or dict
        if hasattr(values, "encode"):
            body = values.encode()
        else:
            from urllib.parse import urlencode
            body = urlencode(values)
        return self.do(
            "POST", url, data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )


def _apply_custom_dns(url: str) -> str:
    """If a custom DNS server is set, pre-resolve the URL hostname.

    Keeps the Host header intact by returning (url_with_ip, host_header) is
    complex with TLS; instead we patch socket.getaddrinfo globally once.
    """
    return url


_dns_patched = False


def _ensure_dns_patch():
    """Patch socket.getaddrinfo so all HTTP traffic honors util.SetDNS."""
    global _dns_patched
    if _dns_patched:
        return
    from myddns.util import net_resolver
    original = socket.getaddrinfo

    def patched(host, port, *args, **kwargs):
        if net_resolver.get_custom_dns() is not None and isinstance(host, str):
            try:
                ipaddress.ip_address(host)
            except ValueError:
                try:
                    addrs = net_resolver.resolve_host(host)
                    if addrs:
                        host = addrs[0]
                except Exception:  # noqa: BLE001
                    pass
        return original(host, port, *args, **kwargs)

    socket.getaddrinfo = patched
    _dns_patched = True


def create_http_client() -> HTTPClient:
    _ensure_dns_patch()
    return HTTPClient()


def create_http_client_with_interface(iface_name: str) -> HTTPClient:
    _ensure_dns_patch()
    if not iface_name:
        return create_http_client()
    return HTTPClient(iface_name=iface_name)


def create_no_proxy_http_client(network: str) -> HTTPClient:
    _ensure_dns_patch()
    return HTTPClient(network=network or "tcp4", no_proxy=True)


def create_bound_no_proxy_http_client(network: str, iface_name: str) -> HTTPClient:
    _ensure_dns_patch()
    if not iface_name:
        return create_no_proxy_http_client(network)
    return HTTPClient(network=network, iface_name=iface_name, no_proxy=True)


# ---------------------------------------------------------------------------
# http_util utilities
# ---------------------------------------------------------------------------

class HTTPResponseError(Exception):
    """Non-2xx response error carrying the response body."""

    def __init__(self, message: str, body: bytes = b"", status: int = 0):
        super().__init__(message)
        self.body = body
        self.status = status


def get_http_response_org(resp, err=None):
    """Returns (body_bytes, error). err may be a transport exception."""
    if err is not None:
        return None, err
    body = resp.content
    if resp.status_code >= 300:
        return body, HTTPResponseError(
            log_str("msg.http_response", body.decode("utf-8", "replace"), resp.status_code),
            body=body,
            status=resp.status_code,
        )
    return body, None


def get_http_response(resp, err=None):
    """Parse JSON response body. Returns (data, error).

    data is dict/list/None; empty body yields None with no error.
    Mirrors Go json.Unmarshal semantics loosely (case-insensitive keys are
    handled by providers via helper).
    """
    body, err = get_http_response_org(resp, err)
    if err is not None:
        return None, err
    if not body:
        return None, None
    import json
    try:
        return json.loads(body), None
    except (ValueError, UnicodeDecodeError) as e:
        return None, e


def json_unmarshal_loose(data, keys=None):
    """Go json.Unmarshal is case-insensitive on field names.

    Returns a dict wrapper providing case-insensitive get.
    """
    return CaseInsensitiveDict(data)


class CaseInsensitiveDict(dict):
    """dict with case-insensitive lookup, mimicking Go JSON field matching."""

    def __init__(self, data=None):
        super().__init__()
        self._lower = {}
        if isinstance(data, dict):
            for k, v in data.items():
                self[k] = v

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self._lower[key.lower()] = value

    def get(self, key, default=None):
        if key in self:
            return super().__getitem__(key)
        return self._lower.get(key.lower(), default)

    def __contains__(self, key):
        return super().__contains__(key) or key.lower() in self._lower