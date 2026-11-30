"""callback DNS provider."""

import json
import time

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response_org
from myddns.util.messages import log


def multi_replace(s: str, mapping: dict) -> str:
    """Single-pass replacement like strings.NewReplacer (no re-replacement)."""
    keys = list(mapping.keys())
    out = []
    i = 0
    n = len(s)
    while i < n:
        matched = False
        for k in keys:
            if k and s.startswith(k, i):
                out.append(mapping[k])
                i += len(k)
                matched = True
                break
        if not matched:
            out.append(s[i])
            i += 1
    return "".join(out)


class Callback(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.last_ipv4 = ipv4cache.addr
        self.last_ipv6 = ipv6cache.addr
        self.ipv4_enable = bool(dns_conf.ipv4.get("enable"))
        self.ipv6_enable = bool(dns_conf.ipv6.get("enable"))
        self.init_common(dns_conf, ipv4cache, ipv6cache)

    def add_update_domain_records(self):
        if self.ipv4_enable:
            self._add_update_domain_records("A")
        if self.ipv6_enable:
            self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        if record_type == "A":
            if self.last_ipv4 == ip_addr:
                log("msg.ipv4_unchanged_skip", "Callback")
                return
        else:
            if self.last_ipv6 == ip_addr:
                log("msg.ipv6_unchanged_skip", "Callback")
                return

        for domain in domains:
            method = "GET"
            post_para = ""
            content_type = "application/x-www-form-urlencoded"
            if self.dns.get("secret"):
                method = "POST"
                post_para = self._replace_para(self.dns["secret"], ip_addr, domain, record_type, self.ttl)
                try:
                    json.loads(post_para)
                    content_type = "application/json"
                except ValueError:
                    pass
            request_url = self._replace_para(self.dns.get("id", ""), ip_addr, domain, record_type, self.ttl)
            if "://" not in request_url and not request_url.startswith("http"):
                log("msg.callback_url_invalid")
                return
            headers = {"content-type": content_type}
            try:
                resp = self.http_client.do(method, request_url,
                                           data=post_para.encode("utf-8") if post_para else None,
                                           headers=headers)
                err = None
            except Exception as e:  # noqa: BLE001
                resp, err = None, e
            body, err = get_http_response_org(resp, err)
            if err is None:
                log("msg.callback_ok", domain, ip_addr,
                    body.decode("utf-8", "replace"))
                domain.update_status = UPDATED_SUCCESS
            else:
                log("msg.callback_failed_v", err)
                domain.update_status = UPDATED_FAILED

    def _replace_para(self, org_para: str, ip_addr: str, domain, record_type: str, ttl: str) -> str:
        params = {
            "ip": ip_addr,
            "domain": domain.string(),
            "recordType": record_type,
            "ttl": ttl,
            "ipv4Addr": self.domains.ipv4_addr,
            "ipv6Addr": self.domains.ipv6_addr,
            "timestamp": str(int(time.time())),
        }
        custom = domain.get_custom_params()
        for k in custom.keys():
            vals = custom.values(k)
            if len(vals) == 1:
                params[k] = vals[0]
        mapping = {"#{%s}" % k: v for k, v in params.items()}
        return multi_replace(org_para, mapping)