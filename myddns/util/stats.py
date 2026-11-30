"""Statistics & admin audit store (extension over myddns).

Records three event streams, persisted as JSON next to the config file:
- probes:   each DNS update run (provider, IPs, success/failed/nothing counts)
- switches: DNS provider changes made via config save
- audits:   admin operations (login / logout / save / setLang / webhookTest)
"""

import json
import os
import threading
import time

from myddns.util.user import get_config_file_path

_lock = threading.RLock()
_store = None

MAX_PROBES = 1000
MAX_SWITCHES = 200
MAX_AUDITS = 500


def _stats_path() -> str:
    return os.path.join(os.path.dirname(get_config_file_path()) or ".", "myddns_stats.json")


def _load():
    global _store
    if _store is not None:
        return _store
    _store = {"probes": [], "switches": [], "audits": []}
    try:
        with open(_stats_path(), encoding="utf-8") as f:
            data = json.load(f)
        for k in _store:
            if isinstance(data.get(k), list):
                _store[k] = data[k]
    except (OSError, ValueError):
        pass
    return _store


def _save():
    try:
        path = _stats_path()
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_store, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        pass


def _append(kind: str, event: dict, cap: int):
    with _lock:
        store = _load()
        event["ts"] = int(time.time())
        store[kind].append(event)
        if len(store[kind]) > cap:
            store[kind] = store[kind][-cap:]
        _save()


def record_probe(provider: str, ipv4: str, ipv6: str,
                 success: int, failed: int, nothing: int):
    _append("probes", {
        "provider": provider or "alidns",
        "ipv4": ipv4 or "",
        "ipv6": ipv6 or "",
        "success": success,
        "failed": failed,
        "nothing": nothing,
    }, MAX_PROBES)


def record_switch(from_provider: str, to_provider: str, username: str):
    _append("switches", {
        "from": from_provider or "",
        "to": to_provider or "",
        "username": username or "",
    }, MAX_SWITCHES)


def record_audit(action: str, username: str, ip: str, detail: str = ""):
    _append("audits", {
        "action": action,
        "username": username or "",
        "ip": ip or "",
        "detail": detail or "",
    }, MAX_AUDITS)


def get_stats() -> dict:
    with _lock:
        store = _load()
        probes = store["probes"]
        by_provider = {}
        totals = {"success": 0, "failed": 0, "nothing": 0}
        for p in probes:
            by_provider[p["provider"]] = by_provider.get(p["provider"], 0) + 1
            for k in totals:
                totals[k] += p.get(k, 0)
        last = probes[-1] if probes else None
        return {
            "probes": probes,
            "switches": store["switches"],
            "summary": {
                "probe_count": len(probes),
                "switch_count": len(store["switches"]),
                "totals": totals,
                "by_provider": by_provider,
                "last": last,
            },
        }


def get_audit_logs(limit: int = 200) -> list:
    with _lock:
        store = _load()
        return list(reversed(store["audits"][-limit:]))


def clear_audit_logs():
    with _lock:
        store = _load()
        store["audits"] = []
        _save()