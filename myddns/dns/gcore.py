"""gcore DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

GCORE_API_ENDPOINT = "https://api.gcore.com/dns/v2"


class Gcore(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 120
        except ValueError:
            self.ttl = 120

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            zone_info, err = self._get_zone_by_domain(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                continue
            if zone_info is None:
                log("msg.root_domain_not_found", domain.domain_name)
                domain.update_status = UPDATED_FAILED
                continue
            existing, err = self._get_rrset(zone_info["name"], domain.get_sub_domain(), record_type)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                continue
            if existing is not None:
                self._update_record(zone_info["name"], domain, record_type, ip_addr, existing)
            else:
                self._create_record(zone_info["name"], domain, record_type, ip_addr)

    def _get_zone_by_domain(self, domain):
        params = UrlValues()
        params.set("name", domain.domain_name)
        data, err = self._request("GET", f"{GCORE_API_ENDPOINT}/zones?{params.encode()}", None)
        if err is not None:
            return None, err
        zones = (data or {}).get("zones") or []
        if zones:
            return zones[0], None
        return None, None

    def _get_rrset(self, zone_name: str, record_name: str, record_type: str):
        data, err = self._request("GET", f"{GCORE_API_ENDPOINT}/zones/{zone_name}/rrsets", None)
        if err is not None:
            return None, err
        if record_name and record_name != "@":
            full_record_name = record_name + "." + zone_name
        else:
            full_record_name = zone_name
        for rrset in (data or {}).get("rrsets") or []:
            if rrset.get("name") == full_record_name and rrset.get("type") == record_type:
                return rrset, None
        return None, None

    def _record_name(self, zone_name: str, domain) -> str:
        record_name = domain.get_sub_domain()
        if record_name in ("", "@"):
            return zone_name
        return record_name + "." + zone_name

    def _input_rrset(self, ip_addr: str) -> dict:
        return {
            "ttl": self.ttl,
            "resource_records": [{"content": [ip_addr], "enabled": True}],
        }

    def _create_record(self, zone_name: str, domain, record_type: str, ip_addr: str):
        record_name = self._record_name(zone_name, domain)
        _, err = self._request(
            "POST", f"{GCORE_API_ENDPOINT}/zones/{zone_name}/{record_name}/{record_type}",
            self._input_rrset(ip_addr))
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        log("msg.add_domain_ok", domain, ip_addr)
        domain.update_status = UPDATED_SUCCESS

    def _update_record(self, zone_name: str, domain, record_type: str, ip_addr: str, existing: dict):
        rrs = existing.get("resource_records") or []
        if rrs and (rrs[0].get("content") or []):
            if rrs[0]["content"][0] == ip_addr:
                log("msg.ip_unchanged", ip_addr, domain)
                return
        record_name = self._record_name(zone_name, domain)
        _, err = self._request(
            "PUT", f"{GCORE_API_ENDPOINT}/zones/{zone_name}/{record_name}/{record_type}",
            self._input_rrset(ip_addr))
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        log("msg.update_domain_ok", domain, ip_addr)
        domain.update_status = UPDATED_SUCCESS

    def _request(self, method: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {
            "Authorization": "APIKey " + self.dns.get("secret", ""),
            "Content-Type": "application/json",
        }
        try:
            resp = self.http_client.do(method, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)