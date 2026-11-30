"""Common provider base — mirrors the Init pattern shared by all providers."""

from myddns.config.domains import Domains


class BaseProvider:
    default_ttl = "600"

    def init_common(self, dns_conf, ipv4cache, ipv6cache, default_ttl=None):
        self.dns = dns_conf.dns
        self.domains = Domains()
        self.domains.ipv4_cache = ipv4cache
        self.domains.ipv6_cache = ipv6cache
        self.domains.get_new_ip(dns_conf)
        ttl = dns_conf.ttl
        if not ttl:
            self.ttl = default_ttl if default_ttl is not None else self.default_ttl
        else:
            self.ttl = ttl
        self.http_client = dns_conf.get_http_client()