"""cloudflare DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

ZONES_API = "https://api.cloudflare.com/client/v4/zones"


def _messages(data) -> str:
    msgs = (data or {}).get("messages") or (data or {}).get("Messages") or []
    parts = []
    for m in msgs:
        if isinstance(m, dict):
            parts.append(str(m.get("message", m)))
        else:
            parts.append(str(m))
    return ", ".join(parts)


def _success(data) -> bool:
    return bool((data or {}).get("success", (data or {}).get("Success", False)))


class Cloudflare(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 1
        except ValueError:
            self.ttl = 1

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            zones, err = self._get_zones(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            zone_results = (zones or {}).get("result") or (zones or {}).get("Result") or []
            if not zone_results:
                log("msg.root_domain_not_found", domain.domain_name)
                domain.update_status = UPDATED_FAILED
                return

            params = UrlValues()
            params.set("type", record_type)
            params.set("name", domain.to_ascii())
            params.set("per_page", "50")
            c = domain.get_custom_params().get("comment")
            if c:
                params.set("comment", c)

            zone_id = zone_results[0].get("id", zone_results[0].get("ID", ""))
            records, err = self._request(
                "GET", f"{ZONES_API}/{zone_id}/dns_records?{params.encode()}", None)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            if not _success(records):
                log("msg.query_domain_failed", _messages(records))
                domain.update_status = UPDATED_FAILED
                return
            result = records.get("result") or records.get("Result") or []
            if result:
                self._modify(result, zone_id, domain, ip_addr)
            else:
                self._create(zone_id, domain, record_type, ip_addr)

    def _create(self, zone_id: str, domain, record_type: str, ip_addr: str):
        record = {
            "id": "",
            "name": domain.to_ascii(),
            "type": record_type,
            "content": ip_addr,
            "proxied": domain.get_custom_params().get("proxied") == "true",
            "ttl": self.ttl,
            "comment": domain.get_custom_params().get("comment"),
        }
        data, err = self._request("POST", f"{ZONES_API}/{zone_id}/dns_records", record)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        if _success(data):
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, _messages(data))
            domain.update_status = UPDATED_FAILED

    def _modify(self, result: list, zone_id: str, domain, ip_addr: str):
        custom_params = domain.get_custom_params()
        manage_proxied = custom_params.has("proxied")
        desired_proxied = custom_params.get("proxied") == "true"

        for record in result:
            record = dict(record)
            content = record.get("content", "")
            proxied = bool(record.get("proxied", False))
            ip_changed = content != ip_addr
            proxied_changed = manage_proxied and proxied != desired_proxied
            if not ip_changed and not proxied_changed:
                log("msg.dns_record_unchanged", domain)
                continue
            if proxied_changed:
                log("msg.cloudflare_proxy_changed", proxied, desired_proxied, domain)

            record["content"] = ip_addr
            record["ttl"] = self.ttl
            if manage_proxied:
                record["proxied"] = desired_proxied
            record.setdefault("id", record.get("id", ""))
            record.setdefault("name", "")
            record.setdefault("type", "")
            record.setdefault("comment", "")

            data, err = self._request(
                "PUT", f"{ZONES_API}/{zone_id}/dns_records/{record.get('id', '')}", record)
            if err is not None:
                log("msg.update_domain_failed", domain, err)
                domain.update_status = UPDATED_FAILED
                return
            if _success(data):
                log("msg.update_domain_ok", domain, ip_addr)
                domain.update_status = UPDATED_SUCCESS
            else:
                log("msg.update_domain_failed", domain, _messages(data))
                domain.update_status = UPDATED_FAILED

    def _get_zones(self, domain):
        params = UrlValues()
        params.set("name", domain.domain_name)
        params.set("status", "active")
        params.set("per_page", "50")
        return self._request("GET", f"{ZONES_API}?{params.encode()}", None)

    def _request(self, method: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {
            "Authorization": "Bearer " + self.dns.get("secret", ""),
            "Content-Type": "application/json",
        }
        try:
            resp = self.http_client.do(method, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)