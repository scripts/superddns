"""Dynamic DNS update records: one entry per domain update, stored as JSONL."""

import io
import json
import os
import threading
import time

from myddns.util.user import get_config_file_path

MAX_RECORDS = 2000
_FILE_NAME = "supperddns_updates.jsonl"

_lock = threading.Lock()
_records = []
_loaded_path = ""


def log_path() -> str:
    base = os.path.dirname(os.path.abspath(get_config_file_path())) or "."
    return os.path.join(base, _FILE_NAME)


def _ensure_loaded():
    global _loaded_path
    path = log_path()
    if _loaded_path == path:
        return
    _records.clear()
    lines = []
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()[-MAX_RECORDS:]
    except OSError:
        lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            _records.append(item)
    _loaded_path = path


def _rewrite(path):
    try:
        with io.open(path, "w", encoding="utf-8") as f:
            for item in _records:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
    except OSError:
        pass


def record(**fields) -> dict:
    """Append one update record (flushed to disk, survives restarts)."""
    entry = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "time": time.time()}
    entry.update(fields)
    with _lock:
        _ensure_loaded()
        _records.append(entry)
        overflow = len(_records) - MAX_RECORDS
        if overflow > 0:
            del _records[:overflow]
        path = log_path()
        try:
            with io.open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            return entry
        if overflow > 0:
            _rewrite(path)
    return entry


def list_records(limit=300, status_code=None, provider=None, keyword=None, changed_only=False) -> list:
    """Return records newest first, filterable by result, provider or keyword."""
    with _lock:
        _ensure_loaded()
        items = list(_records)
    if status_code:
        items = [i for i in items if i.get("status_code") == status_code]
    if provider:
        items = [i for i in items if i.get("provider") == provider]
    if changed_only:
        items = [i for i in items if i.get("status_code") in ("success", "failed")]
    if keyword:
        kw = keyword.lower()
        items = [
            i for i in items
            if kw in str(i.get("domain", "")).lower()
            or kw in str(i.get("config", "")).lower()
            or kw in str(i.get("provider", "")).lower()
        ]
    items.reverse()
    try:
        limit = max(1, int(limit))
    except (TypeError, ValueError):
        limit = 300
    return items[:limit]


def providers() -> list:
    """Providers seen so far, used by the dashboard filter."""
    with _lock:
        _ensure_loaded()
        names = sorted({str(i.get("provider", "")) for i in _records if i.get("provider")})
    return names


def summary() -> dict:
    with _lock:
        _ensure_loaded()
        items = list(_records)
    counts = {"total": len(items), "success": 0, "failed": 0, "nothing": 0}
    for i in items:
        code = i.get("status_code", "")
        if code == "success":
            counts["success"] += 1
        elif code == "failed":
            counts["failed"] += 1
        else:
            counts["nothing"] += 1
    return counts


def clear():
    with _lock:
        _records.clear()
        try:
            os.remove(log_path())
        except OSError:
            pass
