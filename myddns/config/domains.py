"""domains configuration."""

from urllib.parse import urlsplit, parse_qsl

from publicsuffixlist import PublicSuffixList

from myddns.util.aliyun_signer import UrlValues, parse_query
from myddns.util.ip_cache import IpCache
from myddns.util.messages import log

# Update status (updateStatusType)
UPDATED_NOTHING = "unchanged"
UPDATED_FAILED = "failed"
UPDATED_SUCCESS = "success"

_psl = None


def get_psl() -> PublicSuffixList:
    global _psl
    if _psl is None:
        _psl = PublicSuffixList()
    return _psl


class Domain:
    __slots__ = ("domain_name", "sub_domain", "custom_params", "update_status")

    def __init__(self, domain_name: str = "", sub_domain: str = "", custom_params: str = "",
                 update_status: str = UPDATED_NOTHING):
        self.domain_name = domain_name
        self.sub_domain = sub_domain
        self.custom_params = custom_params
        self.update_status = update_status

    def __str__(self):
        return self.string()

    def string(self) -> str:
        if self.sub_domain:
            return self.sub_domain + "." + self.domain_name
        return self.domain_name

    def get_full_domain(self) -> str:
        if self.sub_domain:
            return self.sub_domain + "." + self.domain_name
        return "@" + "." + self.domain_name

    def get_sub_domain(self) -> str:
        if self.sub_domain:
            return self.sub_domain
        return "@"

    def get_custom_params(self) -> UrlValues:
        if self.custom_params:
            return parse_query(self.custom_params)
        return UrlValues()

    def to_ascii(self) -> str:
        return domain_to_ascii(self.string())


def _encode_label(mapped: str) -> str:
    """ASCII labels pass through unchanged (checks off); non-ASCII -> punycode."""
    if all(ord(c) < 128 for c in mapped):
        return mapped
    try:
        return "xn--" + mapped.encode("punycode").decode("ascii")
    except Exception:  # noqa: BLE001
        return mapped


def domain_to_ascii(s: str) -> str:
    """Non-transitional UTS46 with checks off; partial results on errors.

    Mirrors x/net/idna profile: MapForLookup, StrictDomainName(false),
    ValidateLabels(false).
    """
    import idna as _idna
    if not s:
        return ""
    out = []
    for label in s.split("."):
        try:
            mapped = _idna.uts46_remap(label, std3_rules=False, transitional=False)
        except Exception:  # noqa: BLE001
            mapped = label.lower()
        if mapped.startswith("xn--"):
            try:
                decoded = mapped[4:].encode("ascii").decode("punycode")
            except Exception:  # noqa: BLE001
                out.append(mapped)
                continue
            if decoded == "":
                out.append("")
                continue
            out.append(_encode_label(decoded))
            continue
        out.append(_encode_label(mapped))
    return ".".join(out)


class Domains:
    """Domains model."""

    def __init__(self):
        self.ipv4_addr = ""
        self.ipv4_cache = IpCache()
        self.ipv4_domains = []
        self.ipv6_addr = ""
        self.ipv6_cache = IpCache()
        self.ipv6_domains = []

    def get_new_ip(self, dns_conf):
        self.ipv4_domains = check_parse_domains(dns_conf.ipv4.get("domains", []))
        self.ipv6_domains = check_parse_domains(dns_conf.ipv6.get("domains", []))

        if dns_conf.ipv4.get("enable") and len(self.ipv4_domains) > 0:
            ipv4_addr = dns_conf.get_ipv4_addr()
            if ipv4_addr:
                self.ipv4_addr = ipv4_addr
                self.ipv4_cache.times_failed_ip = 0
            else:
                self.ipv4_cache.times_failed_ip += 1
                if self.ipv4_cache.times_failed_ip == 3:
                    self.ipv4_domains[0].update_status = UPDATED_FAILED
                log("msg.ipv4_missing_skip")

        if dns_conf.ipv6.get("enable") and len(self.ipv6_domains) > 0:
            ipv6_addr = dns_conf.get_ipv6_addr()
            if ipv6_addr:
                self.ipv6_addr = ipv6_addr
                self.ipv6_cache.times_failed_ip = 0
            else:
                self.ipv6_cache.times_failed_ip += 1
                if self.ipv6_cache.times_failed_ip == 3:
                    self.ipv6_domains[0].update_status = UPDATED_FAILED
                log("msg.ipv6_missing_skip")

    def get_new_ip_result(self, record_type: str):
        if record_type == "AAAA":
            if self.ipv6_cache.check(self.ipv6_addr):
                return self.ipv6_addr, self.ipv6_domains
            log("msg.ipv6_unchanged_compare", self.ipv6_cache.times)
            return "", self.ipv6_domains
        if self.ipv4_cache.check(self.ipv4_addr):
            return self.ipv4_addr, self.ipv4_domains
        log("msg.ipv4_unchanged_compare", self.ipv4_cache.times)
        return "", self.ipv4_domains

    def get_all_new_ip_result(self, multi_record_type: str) -> dict:
        ipv4_addr, ipv4_domains = self.get_new_ip_result("A")
        ipv6_addr, ipv6_domains = self.get_new_ip_result("AAAA")
        if not ipv4_addr and not ipv6_addr:
            return {}
        results = {}
        _tuple_append(results, ipv4_addr, ipv4_domains, multi_record_type,
                      DomainTuple(record_type="A", ipv4_addr=self.ipv4_addr, ipv6_addr=self.ipv6_addr))
        _tuple_append(results, ipv6_addr, ipv6_domains, multi_record_type,
                      DomainTuple(record_type="AAAA", ipv4_addr=self.ipv4_addr, ipv6_addr=self.ipv6_addr))
        return results


class DomainTuple:
    __slots__ = ("record_type", "primary", "domains", "ip_addrs", "ipv4_addr", "ipv6_addr")

    def __init__(self, record_type: str = "", primary=None, domains=None, ip_addrs=None,
                 ipv4_addr: str = "", ipv6_addr: str = ""):
        self.record_type = record_type
        self.primary = primary
        self.domains = domains or []
        self.ip_addrs = ip_addrs or []
        self.ipv4_addr = ipv4_addr
        self.ipv6_addr = ipv6_addr

    def set_update_status(self, status: str):
        if self.primary.update_status == status:
            return
        for d in self.domains:
            d.update_status = status

    def get_ip_addr_pool(self, separator: str) -> str:
        s = self.primary.get_custom_params().get("IpAddrPool")
        if s:
            return s.replace("{ipv4Addr}", self.ipv4_addr).replace("{ipv6Addr}", self.ipv6_addr)
        if self.record_type == "A":
            return self.ipv4_addr
        if self.record_type == "AAAA":
            return self.ipv6_addr
        return self.ipv4_addr + separator + self.ipv6_addr


def _tuple_append(domains: dict, ip_addr: str, ret_domains: list, multi_record_type: str, template: DomainTuple):
    if not ip_addr:
        return
    for domain in ret_domains:
        domain_str = domain.string()
        if domain_str in domains:
            t = domains[domain_str]
            if t.record_type != template.record_type:
                t.record_type = multi_record_type
            t.primary = domain
            t.domains.append(domain)
            t.ip_addrs.append(ip_addr)
        else:
            t = DomainTuple(record_type=template.record_type,
                            ipv4_addr=template.ipv4_addr, ipv6_addr=template.ipv6_addr)
            domains[domain_str] = t
            t.primary = domain
            t.domains = [domain]
            t.ip_addrs = [ip_addr]


def check_parse_domains(domain_arr) -> list:
    domains = []
    psl = get_psl()
    for domain_str in domain_arr or []:
        domain_str = (domain_str or "").strip()
        if not domain_str:
            continue
        domain = Domain()

        # qp: extract custom params, e.g. baidu.com?q=1 => [baidu.com, q=1]
        qp = domain_str.split("?")
        domain_str = qp[0]

        # dp: sub:root format, e.g. www:example.cn.eu.org
        dp = domain_str.split(":")

        if len(dp) == 1:
            try:
                domain_name = psl.privatesuffix(domain_str)
            except Exception:  # noqa: BLE001
                domain_name = None
            if not domain_name:
                log("msg.domain_invalid", domain_str)
                log("msg.exception", "publicsuffix: cannot derive eTLD+1 for domain " + domain_str)
                continue
            domain.domain_name = domain_name
            domain_len = len(domain_str) - len(domain_name) - 1
            if domain_len > 0:
                domain.sub_domain = domain_str[:domain_len]
        elif len(dp) == 2:
            sp = dp[1].split(".")
            if len(sp) <= 1:
                log("msg.domain_invalid", domain_str)
                continue
            domain.domain_name = dp[1]
            domain.sub_domain = dp[0]
        else:
            log("msg.domain_invalid", domain_str)
            continue

        if len(qp) == 2:
            # url.Parse("https://baidu.com?" + qp[1]).Query().Encode()
            try:
                pairs = parse_qsl(qp[1], keep_blank_values=True)
            except Exception:  # noqa: BLE001
                log("msg.domain_resolve_failed", domain_str)
                continue
            vals = UrlValues()
            for k, v in pairs:
                vals.add(k, v)
            domain.custom_params = vals.encode()
        domains.append(domain)
    return domains