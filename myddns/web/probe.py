"""probeIp web handler: test a public-IP API endpoint on demand."""

import json
import time
from urllib.parse import urlsplit

from flask import Response, request

from myddns.config.config import IPV4_REG, find_ipv6_in_text
from myddns.util.http_client_util import create_bound_no_proxy_http_client
from myddns.util.messages import log, log_str
from myddns.util.net import is_blocked_outbound_target

PROBE_TIMEOUT = 10
MAX_BODY_BYTES = 64 * 1024


def _classify(e):
    """Map low level exceptions to front end error codes."""
    s = str(e).lower()
    if isinstance(e, TimeoutError) or "timed out" in s or "timeout" in s:
        return "timeout"
    if "refused" in s or "max retries" in s or "actively refused" in s:
        return "refused"
    if "getaddrinfo" in s or "name or service not known" in s or "no such host" in s \
            or "name resolution" in s or "nodename nor servname" in s:
        return "dns"
    if "ssl" in s or "certificate" in s or "tls" in s:
        return "tls"
    return "other"


def _json(payload):
    return Response(json.dumps(payload, ensure_ascii=False), mimetype="application/json")


def probe_ip():
    try:
        data = json.loads(request.get_data(as_text=True) or "")
        if not isinstance(data, dict):
            raise ValueError("invalid JSON")
    except Exception:  # noqa: BLE001
        return _json({"ok": False, "error": log_str("msg.json_parse_failed")})

    url = (data.get("Url", "") or "").strip()
    family = (data.get("Family", "") or "ipv4").strip().lower()
    iface = (data.get("Interface", "") or "").strip()
    if family not in ("ipv4", "ipv6"):
        family = "ipv4"

    if not url.lower().startswith(("http://", "https://")):
        return _json({"ok": False, "error": log_str("msg.probe_url_invalid")})

    host = (urlsplit(url).hostname or "").strip()
    if not host or is_blocked_outbound_target(host):
        return _json({"ok": False, "url": url, "error": log_str("msg.probe_target_blocked")})

    network = "tcp6" if family == "ipv6" else "tcp4"
    started = time.perf_counter()
    try:
        client = create_bound_no_proxy_http_client(network, iface)
        client.timeout = PROBE_TIMEOUT
        resp = client.get(url)
    except Exception as e:  # noqa: BLE001
        log("msg.probe_failed", family.upper(), url)
        log("msg.exception", e)
        return _json({
            "ok": False,
            "url": url,
            "family": family,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "errorCode": _classify(e),
            "error": str(e)[:200],
        })

    latency = int((time.perf_counter() - started) * 1000)
    if resp.status_code >= 400:
        return _json({"ok": False, "url": url, "family": family, "latencyMs": latency,
                      "errorCode": "http", "error": "HTTP %d" % resp.status_code})

    body = resp.content[:MAX_BODY_BYTES].decode("utf-8", "replace").strip()
    if family == "ipv4":
        m = IPV4_REG.search(body)
        ip = m.group(0) if m else ""
    else:
        ip = find_ipv6_in_text(body)

    if not ip:
        return _json({
            "ok": False, "url": url, "family": family, "latencyMs": latency,
            "errorCode": "noip",
            "error": log_str("msg.probe_no_ip", family.upper()),
        })

    return _json({"ok": True, "url": url, "family": family, "ip": ip, "latencyMs": latency})
