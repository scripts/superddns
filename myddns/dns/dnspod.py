"""dnspod DNS provider."""

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log

RECORD_LIST_API = "https://dnsapi.cn/Record.List"
RECORD_MODIFY_URL = "https://dnsapi.cn/Record.Modify"
RECORD_CREATE_API = "https://dnsapi.cn/Record.Create"


def _status(data) -> tuple:
    st = (data or {}).get("Status") or (data or {}).get("status") or {}
    return str(st.get("Code", st.get("code", "")) or ""), st.get("Message", st.get("message", "")) or ""


class Dnspod(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            data, err = self._get_record_list(domain, record_type)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            records = (data or {}).get("Records") or (data or {}).get("records") or []
            if records:
                record_selected = records[0]
                params = domain.get_custom_params()
                if params.has("record_id"):
                    for r in records:
                        if str(r.get("id", r.get("ID", ""))) == params.get("record_id"):
                            record_selected = r
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _base_params(self, domain, record_type: str, ip_addr: str):
        params = domain.get_custom_params()
        params.set("login_token", self.dns.get("id", "") + "," + self.dns.get("secret", ""))
        params.set("domain", domain.domain_name)
        params.set("sub_domain", domain.get_sub_domain())
        params.set("record_type", record_type)
        params.set("value", ip_addr)
        params.set("ttl", self.ttl)
        params.set("format", "json")
        return params

    def _create(self, domain, record_type: str, ip_addr: str):
        params = self._base_params(domain, record_type, ip_addr)
        if not params.has("record_line"):
            params.set("record_line", "msg.default")
        data, err = self._request(RECORD_CREATE_API, params)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _status(data)
        if code == "1":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, record_type: str, ip_addr: str):
        value = record.get("value", record.get("Value", ""))
        if value == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        params = self._base_params(domain, record_type, ip_addr)
        params.set("record_id", str(record.get("id", record.get("ID", ""))))
        if not params.has("record_line"):
            params.set("record_line", "msg.default")
        data, err = self._request(RECORD_MODIFY_URL, params)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _status(data)
        if code == "1":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _get_record_list(self, domain, typ: str):
        params = domain.get_custom_params()
        params.set("login_token", self.dns.get("id", "") + "," + self.dns.get("secret", ""))
        params.set("domain", domain.domain_name)
        params.set("record_type", typ)
        params.set("sub_domain", domain.get_sub_domain())
        params.set("format", "json")
        return self._request(RECORD_LIST_API, params)

    def _request(self, api_addr: str, values):
        try:
            resp = self.http_client.post_form(api_addr, values)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)