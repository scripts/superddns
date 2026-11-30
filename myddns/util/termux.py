"""termux utilities."""

import os


def is_termux() -> bool:
    return os.environ.get("PREFIX", "") == "/data/data/com.termux/files/usr"