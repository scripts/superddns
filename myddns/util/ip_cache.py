"""ip_cache utilities."""

import os

IPCACHE_TIMES_ENV = "DDNS_IP_CACHE_TIMES"


class _ForceCompare:
    """Mutable global equivalent of util.ForceCompareGlobal."""

    def __init__(self):
        self.value = True

    def __bool__(self):
        return self.value


force_compare = _ForceCompare()


class IpCache:
    """Last IP cache."""

    __slots__ = ("addr", "times", "times_failed_ip")

    def __init__(self, addr: str = "", times: int = 0, times_failed_ip: int = 0):
        self.addr = addr
        self.times = times
        self.times_failed_ip = times_failed_ip

    def check(self, new_addr: str) -> bool:
        if new_addr == "":
            return True
        # address changed, or retry counter exhausted
        if self.addr != new_addr or self.times <= 1:
            try:
                cache_times = int(os.environ.get(IPCACHE_TIMES_ENV, ""))
            except (TypeError, ValueError):
                cache_times = 5
            self.addr = new_addr
            self.times = cache_times + 1
            return True
        self.addr = new_addr
        self.times -= 1
        return False

    def reset(self):
        self.addr = ""
        self.times = 0
        self.times_failed_ip = 0