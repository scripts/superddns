"""desec DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

DESEC_ENDPOINT = "https://desec.io/api/v1"
DESEC_MIN_TTL = 3600
DESEC_MAX_TTL = 86400


class DeSEC(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        self.ttl = DESEC_MIN_TTL
        self.last_status = 0
        try:
            ttl = int(dns_conf.ttl)
        except (TypeError, ValueError):
            ttl = None
        if ttl is not None:
            if ttl > DESEC_MIN_TTL:
                self.ttl = ttl
            if ttl > DESEC_MAX_TTL:
                self.ttl = DESEC_MAX_TTL

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            rrsets, status, err = self._get_rrsets(domain.domain_name, domain.sub_domain, record_type)
            if err is not None:
                if status == 404:
                    log("msg.root_domain_not_found", domain.domain_name)
                else:
                    log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                continue
            if rrsets and (rrsets[0].get("records") or []) and rrsets[0]["records"][0] == ip_addr:
                log("msg.ip_unchanged", ip_addr, domain)
                continue
            if rrsets:
                self._modify(domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _get_rrsets(self, zone: str, sub_domain: str, record_type: str):
        params = UrlValues()
        params.set("subname", sub_domain)
        params.set("type", record_type)
        data, err = self._request(
            "GET", f"{DESEC_ENDPOINT}/domains/{zone}/rrsets/?{params.encode()}", None)
        return (data or []), self.last_status, err

    def _rrset(self, domain, record_type: str, ip_addr: str) -> dict:
        return {
            "subname": domain.sub_domain,
            "type": record_type,
            "records": [ip_addr],
            "ttl": self.ttl,
        }

    def _create(self, domain, record_type: str, ip_addr: str):
        _, err = self._request(
            "POST", f"{DESEC_ENDPOINT}/domains/{domain.domain_name}/rrsets/",
            self._rrset(domain, record_type, ip_addr))
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _modify(self, domain, record_type: str, ip_addr: str):
        _, err = self._request(
            "PATCH", f"{DESEC_ENDPOINT}/domains/{domain.domain_name}/rrsets/",
            [self._rrset(domain, record_type, ip_addr)])
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _request(self, method: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {
            "Authorization": "Token " + self.dns.get("secret", ""),
            "Content-Type": "application/json",
        }
        try:
            resp = self.http_client.do(method, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        if resp is not None:
            self.last_status = resp.status_code
        return get_http_response(resp, err)