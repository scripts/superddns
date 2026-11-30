"""messages utilities: key based i18n logging with Go-style format verbs.

All human readable text lives in myddns/i18n/messages.py (CATALOG).
Code passes ASCII keys such as ``msg.ip_unchanged``.
"""

import logging
import sys
import threading

from myddns.i18n.messages import CATALOG

_tls = threading.local()

_LANG_EN = "en"
_LANG_ZH = "zh"
_log_lang = _LANG_EN


def _go_quote(v) -> str:
    """Approximation of Go's %q verb."""
    s = str(v)
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return '"' + out + '"'


def _go_format(fmt: str, args) -> str:
    """Go-style Sprintf supporting %s %d %v %q %% (positional)."""
    if not args:
        return fmt
    out = []
    i = 0
    argi = 0
    n = len(fmt)
    while i < n:
        c = fmt[i]
        if c == "%" and i + 1 < n:
            v = fmt[i + 1]
            if v == "%":
                out.append("%")
                i += 2
                continue
            if v in ("s", "d", "v", "q"):
                if argi < len(args):
                    a = args[argi]
                    argi += 1
                    if v == "d":
                        try:
                            out.append(str(int(a)))
                        except (TypeError, ValueError):
                            out.append("%!d(" + str(a) + ")")
                    elif v == "q":
                        out.append(_go_quote(a))
                    elif v == "v":
                        if isinstance(a, bool):
                            out.append("true" if a else "false")
                        else:
                            out.append(str(a))
                    else:
                        out.append(str(a))
                else:
                    out.append("%!" + v + "(MISSING)")
                i += 2
                continue
        out.append(c)
        i += 1
    # extra args, like Go: %!(EXTRA ...)
    if argi < len(args):
        out.append("%!(EXTRA " + ", ".join(str(a) for a in args[argi:]) + ")")
    return "".join(out)


class MemoryLogs:
    """Ring buffer that keeps the last N log lines for the web log panel."""

    def __init__(self, max_num: int = 50):
        self.max_num = max_num
        self.logs = []

    def write(self, line: str):
        self.logs.append(line)
        if len(self.logs) > self.max_num:
            self.logs = self.logs[-self.max_num:]

    def clear(self):
        self.logs = []


mlogs = MemoryLogs(50)

_logger = logging.getLogger("myddns")
_logger.setLevel(logging.INFO)
_logger.propagate = False


class _Handler(logging.Handler):
    def emit(self, record):
        msg = record.getMessage()
        import time
        t = time.localtime()
        stamp = "%04d/%02d/%02d %02d:%02d:%02d " % (
            t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec)
        line = stamp + msg + "\n"
        mlogs.write(line)
        sys.stdout.write(line)
        sys.stdout.flush()


if not _logger.handlers:
    _logger.addHandler(_Handler())


def log_str(key: str, *args) -> str:
    """Format a message by key; unknown keys are returned unchanged (safe fallback)."""
    entry = CATALOG.get(key)
    if entry is None:
        return _go_format(key, args)
    fmt = entry.get("en", key) if _log_lang == _LANG_EN else entry.get("zh", key)
    return _go_format(fmt, args)


def capture_start():
    """Start collecting log lines of the current run (thread local)."""
    _tls.buf = []


def capture_take() -> list:
    buf = getattr(_tls, "buf", None)
    _tls.buf = None
    return buf or []


def _capture(line: str):
    buf = getattr(_tls, "buf", None)
    if buf is not None and len(buf) < 200:
        buf.append(line)


def log_raw(line: str):
    """Write a raw line (no translation) to both memory logs and stdout."""
    _capture(line)
    _logger.info("%s", line)


def log(key: str, *args):
    line = log_str(key, *args)
    _capture(line)
    _logger.info("%s", line)


def init_log_lang(lang: str) -> str:
    """Normalize log language. Returns 'en' or 'zh'."""
    global _log_lang
    new_lang = _LANG_EN
    if lang and lang.startswith("zh"):
        new_lang = _LANG_ZH
    _log_lang = new_lang
    return _log_lang


def get_log_lang() -> str:
    return _log_lang
