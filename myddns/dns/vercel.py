"""vercel DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS, UPDATED_NOTHING
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log


class Vercel(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            ttl = int(dns_conf.ttl)
        except (TypeError, ValueError):
            ttl = 60
        self.ttl = max(ttl, 60)

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        ip_addr = ip_addr.lower()
        for domain in domains:
            records, err = self._list_existing_records(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                continue
            target_record = None
            for record in records:
                if record.get("name") == domain.sub_domain:
                    target_record = record
                    break
            if target_record is None:
                err = self._create_record(domain, record_type, ip_addr)
            else:
                if str(target_record.get("value", "")).lower() == ip_addr:
                    log("msg.ip_unchanged", ip_addr, domain)
                    domain.update_status = UPDATED_NOTHING
                    continue
                err = self._update_record(target_record, record_type, ip_addr)
            operation = "msg.action_update" if target_record is not None else "msg.action_add"
            if err is None:
                log(operation + "msg.domain_resolve_ok", domain, ip_addr)
                domain.update_status = UPDATED_SUCCESS
            else:
                log(operation + "msg.domain_resolve_failed_2", domain, err)
                domain.update_status = UPDATED_FAILED

    def _list_existing_records(self, domain):
        data, err = self._request("GET", "https://api.vercel.com/v4/domains/" + domain.domain_name + "/records", None, True)
        if err is not None:
            return [], err
        return (data or {}).get("records") or [], None

    def _create_record(self, domain, record_type: str, record_value: str):
        _, err = self._request("POST", "https://api.vercel.com/v2/domains/" + domain.domain_name + "/records", {
            "name": domain.sub_domain,
            "type": record_type,
            "value": record_value,
            "ttl": self.ttl,
            "comment": "Created by myddns",
        }, False)
        return err

    def _update_record(self, record: dict, record_type: str, record_value: str):
        _, err = self._request("PATCH", "https://api.vercel.com/v1/domains/records/" + record.get("id", ""), {
            "type": record_type,
            "value": record_value,
            "ttl": self.ttl,
        }, False)
        return err

    def _request(self, method: str, api: str, data, want_result: bool):
        payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8") if data is not None else None
        ext = self.dns.get("ext_param", "")
        if ext:
            api = api + ("&teamId=" if "?" in api else "?teamId=") + ext
        headers = {
            "Authorization": "Bearer " + self.dns.get("secret", ""),
            "Content-Type": "application/json",
        }
        try:
            resp = self.http_client.do(method, api, data=payload, headers=headers)
        except Exception as e:  # noqa: BLE001
            return None, e
        if resp.status_code != 200:
            return None, Exception(f"Vercel API returned status code {resp.status_code}")
        if want_result:
            return get_http_response(resp, None)
        return None, None