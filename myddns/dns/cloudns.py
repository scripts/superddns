"""cloudns DNS provider."""

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

CLOUDNS_ENDPOINT = "https://api.cloudns.net/dns/"


class ClouDNS(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache, default_ttl="3600")

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            params = UrlValues()
            params.set("auth-id", self.dns.get("id", ""))
            params.set("auth-password", self.dns.get("secret", ""))
            params.set("domain-name", domain.domain_name)
            params.set("host", domain.get_sub_domain())
            params.set("type", record_type)
            records, err = self._request("records.json", params)
            if err is not None:
                log("msg.query_domain_exception", domain, err)
                domain.update_status = UPDATED_FAILED
                return
            record_selected = None
            if isinstance(records, dict) and records:
                for r in records.values():
                    if isinstance(r, dict) and r.get("type") == record_type and r.get("host") == domain.get_sub_domain():
                        record_selected = r
                        break
            if record_selected is not None:
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        params = UrlValues()
        params.set("auth-id", self.dns.get("id", ""))
        params.set("auth-password", self.dns.get("secret", ""))
        params.set("domain-name", domain.domain_name)
        params.set("host", domain.get_sub_domain())
        params.set("type", record_type)
        params.set("record", ip_addr)
        params.set("ttl", str(self.ttl))
        result, err = self._request("add-record.json", params)
        if err is not None:
            log("msg.cloudns_add_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        result = result or {}
        if result.get("status") == "Success":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, result.get("statusDescription", ""))
            domain.update_status = UPDATED_FAILED

    def _modify(self, record_selected: dict, domain, record_type: str, ip_addr: str):
        if record_selected.get("record") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        params = UrlValues()
        params.set("auth-id", self.dns.get("id", ""))
        params.set("auth-password", self.dns.get("secret", ""))
        params.set("domain-name", domain.domain_name)
        params.set("record-id", str(record_selected.get("id", "")))
        params.set("host", domain.get_sub_domain())
        params.set("record", ip_addr)
        params.set("ttl", str(self.ttl))
        result, err = self._request("modify-record.json", params)
        if err is not None:
            log("msg.cloudns_update_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        result = result or {}
        if result.get("status") == "Success":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, result.get("statusDescription", ""))
            domain.update_status = UPDATED_FAILED

    def _request(self, action: str, params):
        try:
            resp = self.http_client.post_form(CLOUDNS_ENDPOINT + action, params)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)