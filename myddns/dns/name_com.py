"""name_com DNS provider."""

import base64
import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

LIST_RECORDS = "https://api.name.com/core/v1/domains/%s/records"
CREATE_RECORD = "https://api.name.com/core/v1/domains/%s/records"
UPDATE_RECORD = "https://api.name.com/core/v1/domains/%s/records/%d"


class NameCom(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache, default_ttl="300")

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            resp, err = self._get_record_list(domain)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            records = []
            if (resp or {}).get("totalCount", 0) > 0:
                for r in resp.get("records") or []:
                    if r.get("type") == record_type and r.get("host") == domain.sub_domain:
                        records.append(r)
            if records:
                for r in records:
                    err = self._update(r, domain, ip_addr, record_type)
                    if err is not None:
                        domain.update_status = UPDATED_FAILED
                        return
            else:
                err = self._create(domain, record_type, ip_addr)
                if err is not None:
                    domain.update_status = UPDATED_FAILED
                    return

    def _get_record_list(self, domain):
        url = LIST_RECORDS % domain.domain_name
        return self._request("GET", url, None)

    def _create(self, domain, record_type: str, ip_addr: str):
        try:
            i = int(self.ttl)
        except ValueError as e:
            return e
        req = {"ttl": i, "type": record_type, "answer": ip_addr, "host": domain.sub_domain}
        url = CREATE_RECORD % domain.domain_name
        _, err = self._request("POST", url, req)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            return err
        log("msg.add_domain_ok", domain, ip_addr)
        domain.update_status = UPDATED_SUCCESS
        return None

    def _update(self, record: dict, domain, ip_addr: str, record_type: str):
        if record.get("answer") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return None
        record = dict(record)
        record["answer"] = ip_addr
        record["type"] = record_type
        record.setdefault("ttl", 0)
        record.setdefault("domainName", "")
        record.setdefault("fqdn", "")
        record.setdefault("host", "")
        record.setdefault("id", 0)
        record.setdefault("priority", 0)
        url = UPDATE_RECORD % (domain.domain_name, record.get("id", 0))
        _, err = self._request("PUT", url, record)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            return err
        log("msg.update_domain_ok", domain, ip_addr)
        domain.update_status = UPDATED_SUCCESS
        return None

    def _request(self, action: str, url: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        auth = base64.b64encode(
            (self.dns.get("id", "") + ":" + self.dns.get("secret", "")).encode("utf-8")).decode("ascii")
        headers = {"Authorization": "Basic " + auth}
        if action.upper() in ("POST", "PUT"):
            headers["Content-Type"] = "application/json"
        try:
            resp = self.http_client.do(action, url, data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)