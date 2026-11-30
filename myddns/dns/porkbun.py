"""porkbun DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

PORKBUN_ENDPOINT = "https://api.porkbun.com/api/json/v3/dns"


class Porkbun(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _api_key(self) -> dict:
        return {"apikey": self.dns.get("id", ""), "secretapikey": self.dns.get("secret", "")}

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            data, err = self._request(
                PORKBUN_ENDPOINT + f"/retrieveByNameType/{domain.domain_name}/{record_type}/{domain.sub_domain}",
                self._api_key())
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            if (data or {}).get("status") == "SUCCESS":
                records = data.get("records") or []
                if records:
                    self._modify(records, domain, record_type, ip_addr)
                else:
                    self._create(domain, record_type, ip_addr)
            else:
                log("msg.root_domain_not_found", domain.domain_name)
                domain.update_status = UPDATED_FAILED

    def _create(self, domain, record_type: str, ip_addr: str):
        body = self._api_key()
        body.update({"name": domain.sub_domain, "type": record_type, "content": ip_addr, "ttl": self.ttl})
        data, err = self._request(PORKBUN_ENDPOINT + f"/create/{domain.domain_name}", body)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if (data or {}).get("status") == "SUCCESS":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, (data or {}).get("status", ""))
            domain.update_status = UPDATED_FAILED

    def _modify(self, records: list, domain, record_type: str, ip_addr: str):
        if records and records[0].get("content") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        body = self._api_key()
        body.update({"name": None, "type": None, "content": ip_addr, "ttl": self.ttl})
        data, err = self._request(
            PORKBUN_ENDPOINT + f"/editByNameType/{domain.domain_name}/{record_type}/{domain.sub_domain}",
            body)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if (data or {}).get("status") == "SUCCESS":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, (data or {}).get("status", ""))
            domain.update_status = UPDATED_FAILED

    def _request(self, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {"Content-Type": "application/json"}
        try:
            resp = self.http_client.do("POST", url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)