"""dnsla DNS provider."""

import base64
import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.messages import log, log_str

RECORD_LIST = "http://api.dns.la/api/recordList"
RECORD_MODIFY = "http://api.dns.la/api/record"
RECORD_CREATE = "http://api.dns.la/api/record"


class Dnsla(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 0

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            body, err = self._get_record_list(domain, record_type)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            try:
                data = json.loads(body)
            except ValueError as e:
                log("%s", str(e))
                domain.update_status = UPDATED_FAILED
                return
            d = data.get("data") or {}
            total = d.get("total") or 0
            results = d.get("results") or []
            if total > 0:
                record_selected = results[0]
                params = domain.get_custom_params()
                if params.has("id"):
                    for r in results:
                        if str(r.get("id", "")) == params.get("id"):
                            record_selected = r
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        record_type_int = 28 if record_type == "AAAA" else 1
        payload = {
            "Domain": domain.domain_name,
            "Host": domain.get_sub_domain(),
            "Type": record_type_int,
            "Data": ip_addr,
            "TTL": self.ttl,
        }
        body, err = self._request("POST", RECORD_CREATE, json.dumps(payload).encode("utf-8"))
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        self._handle_status(body, domain, ip_addr, "msg.action_add")

    def _modify(self, record: dict, domain, record_type: str, ip_addr: str):
        if record.get("data") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        record_type_int = 28 if record_type == "AAAA" else 1
        payload = {
            "Id": str(record.get("id", "")),
            "Host": domain.get_sub_domain(),
            "Type": record_type_int,
            "Data": ip_addr,
            "TTL": self.ttl,
        }
        body, err = self._request("PUT", RECORD_MODIFY, json.dumps(payload).encode("utf-8"))
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        self._handle_status(body, domain, ip_addr, "msg.action_update")

    def _handle_status(self, body, domain, ip_addr, action):
        try:
            data = json.loads(body)
        except ValueError as e:
            log("%s", str(e))
            domain.update_status = UPDATED_FAILED
            return
        if data.get("code") == 200:
            log("msg.resolve_ok_with_action", log_str(action), domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.resolve_failed_with_action", log_str(action), domain, data.get("msg", ""))
            domain.update_status = UPDATED_FAILED

    def _auth_token(self) -> str:
        raw = (self.dns.get("id", "") + ":" + self.dns.get("secret", "")).encode("utf-8")
        return "Basic " + base64.b64encode(raw).decode("ascii")

    def _request(self, method: str, api_addr: str, values: bytes):
        headers = {
            "Authorization": self._auth_token(),
            "Content-Type": "application/json;charset=utf-8",
        }
        try:
            resp = self.http_client.do(method, api_addr, data=values, headers=headers)
        except Exception as e:  # noqa: BLE001
            return None, Exception(log_str("msg.dnsla_request_failed", e))
        body = resp.content
        if resp.status_code != 200:
            return None, Exception(log_str("msg.dnsla_request_status", resp.status_code,
                                        body.decode("utf-8", "replace")))
        return body, None

    def _get_record_list(self, domain, typ: str):
        record_type_int = "28" if typ == "AAAA" else "1"
        params = domain.get_custom_params()
        params.set("domain", domain.domain_name)
        params.set("host", domain.get_sub_domain())
        params.set("type", record_type_int)
        params.set("pageIndex", "1")
        params.set("pageSize", "999")
        url = RECORD_LIST + "?" + params.encode()
        headers = {"Authorization": self._auth_token()}
        try:
            resp = self.http_client.get(url, headers=headers)
        except Exception as e:  # noqa: BLE001
            return None, Exception(log_str("msg.dnsla_list_failed", e))
        body = resp.content
        if resp.status_code != 200:
            return None, Exception(log_str("msg.dnsla_list_status", resp.status_code,
                                        body.decode("utf-8", "replace")))
        return body, None