"""godaddy DNS provider (v3 API, Personal Access Token)."""

import json
from urllib.parse import quote

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.messages import log, log_str

GODADDY_V3_BASE = "https://api.godaddy.com/v3/domains/zones"


class GoDaddyDNS(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.last_ipv4 = ipv4cache.addr
        self.last_ipv6 = ipv6cache.addr
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 600
        secret = self.dns.get("secret", "")
        if secret and not secret.startswith("gd_"):
            log("msg.godaddy_token_hint")
        self.header = {
            "Authorization": "Bearer " + secret,
            "Content-Type": "application/json",
        }

    def add_update_domain_records(self):
        ipv4_addr, ipv4_domains = self.domains.get_new_ip_result("A")
        if ipv4_addr:
            self._update_domain_record("A", ipv4_addr, ipv4_domains)
        ipv6_addr, ipv6_domains = self.domains.get_new_ip_result("AAAA")
        if ipv6_addr:
            self._update_domain_record("AAAA", ipv6_addr, ipv6_domains)
        return self.domains

    def _update_domain_record(self, record_type: str, ip_addr: str, domains: list):
        if not ip_addr:
            return
        if record_type == "A":
            if self.last_ipv4 == ip_addr:
                log("msg.ipv4_unchanged_skip", "godaddy")
                return
        else:
            if self.last_ipv6 == ip_addr:
                log("msg.ipv6_unchanged_skip", "godaddy")
                return
        for domain in domains:
            err = self._replace_record(record_type, ip_addr, domain)
            if err is None:
                log("msg.update_domain_ok", domain, ip_addr)
                domain.update_status = UPDATED_SUCCESS
            else:
                log("msg.update_domain_failed", domain, err)
                domain.update_status = UPDATED_FAILED

    def _replace_record(self, record_type: str, ip_addr: str, domain):
        current, err = self._get_records(record_type, domain)
        if err is not None:
            return err
        if len(current) == 1 and current[0].get("data") == ip_addr:
            log("msg.godaddy_up_to_date", domain, ip_addr)
            return None
        for rec in current:
            rid = rec.get("recordId", "")
            if not rid:
                return Exception(f"GoDaddy record {rec.get('name', '')} has no recordId, cannot delete it")
            err = self._delete_record(domain, rid)
            if err is not None:
                return err
        return self._create_record(record_type, ip_addr, domain)

    def _list_path(self, domain) -> str:
        return f"{GODADDY_V3_BASE}/{domain.domain_name}/dns-records"

    def _do(self, method: str, url: str, body: bytes = None):
        try:
            resp = self.http_client.do(method, url, data=body, headers=dict(self.header))
        except Exception as e:  # noqa: BLE001
            return None, 0, e
        return resp.content, resp.status_code, None

    def _get_records(self, record_type: str, domain):
        u = (self._list_path(domain) + "?type=" + quote(record_type, safe="-_.")
             + "&name=" + quote(domain.get_sub_domain(), safe="-_.") + "&page=1&pageSize=100")
        body, status, err = self._do("GET", u)
        if err is not None:
            return None, err
        if status == 404:
            return [], None
        if status >= 300:
            return None, Exception(log_str("msg.http_response", body.decode("utf-8", "replace"), status))
        if not body:
            return [], None
        try:
            data = json.loads(body)
        except ValueError as e:
            return None, e
        if isinstance(data, dict) and data.get("items") is not None:
            return data["items"], None
        if isinstance(data, list):
            return data, None
        return None, Exception("json: cannot unmarshal object into godaddyRecords")

    def _delete_record(self, domain, record_id: str):
        body, status, err = self._do("DELETE", f"{self._list_path(domain)}/{record_id}")
        if err is not None:
            return err
        if status == 404:
            return None
        if status >= 300:
            return Exception(log_str("msg.http_response", body.decode("utf-8", "replace"), status))
        return None

    def _create_record(self, record_type: str, ip_addr: str, domain):
        record = {
            "data": ip_addr,
            "name": domain.get_sub_domain(),
            "ttl": self.ttl,
            "type": record_type,
        }
        buffer = json.dumps(record, separators=(",", ":")).encode("utf-8")
        body, status, err = self._do("POST", self._list_path(domain), buffer)
        if err is not None:
            return err
        if status >= 300:
            return Exception(log_str("msg.http_response", body.decode("utf-8", "replace"), status))
        return None