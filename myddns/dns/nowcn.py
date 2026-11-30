"""nowcn DNS provider (shared base for nowcn/eranet/tnethk family)."""

import base64
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.messages import log, log_str
from myddns.util.string_util import percent_encode


def _record_id_str(v) -> str:
    """nowcnID: accepts number or string, normalizes to int string."""
    if v is None:
        return "0"
    s = str(v).strip('"')
    if s == "" or s == "null":
        return "0"
    try:
        return str(int(s))
    except ValueError:
        return s


class NowcnFamily(BaseProvider):
    base_url = "https://api.now.cn"
    # eranet: no lastURL diagnostics in messages
    diagnostics = True

    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        self.last_url = ""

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
            records = (data or {}).get("Data") or (data or {}).get("data") or []
            if records:
                record_selected = records[0]
                params = domain.get_custom_params()
                if params.has("Id"):
                    for r in records:
                        if _record_id_str(r.get("id")) == params.get("Id"):
                            record_selected = r
                self._modify(record_selected, domain, record_type, ip_addr)
            else:
                self._create(domain, record_type, ip_addr)

    def _create(self, domain, record_type: str, ip_addr: str):
        param = {
            "Domain": domain.domain_name,
            "Host": domain.get_sub_domain(),
            "Type": record_type,
            "Value": ip_addr,
            "Ttl": self.ttl,
        }
        res, err = self._request("/api/Dns/AddDomainRecord", param, "GET")
        if err is not None:
            log("msg.add_domain_failed", domain, str(err))
            domain.update_status = UPDATED_FAILED
            return
        try:
            result = json.loads(res)
        except ValueError as e:
            if self.diagnostics:
                log("msg.nowcn_add_failed",
                    domain, str(e), self.last_url, res.decode("utf-8", "replace"))
            else:
                log("msg.add_domain_failed", domain, str(e))
            domain.update_status = UPDATED_FAILED
            return
        error = result.get("error", "") or ""
        if error:
            log("msg.add_domain_failed", domain, error)
            domain.update_status = UPDATED_FAILED
        else:
            domain.update_status = UPDATED_SUCCESS

    def _modify(self, record: dict, domain, record_type: str, ip_addr: str):
        value = record.get("Value", record.get("value", ""))
        if value == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        param = {
            "Id": _record_id_str(record.get("id")),
            "Domain": domain.domain_name,
            "Host": domain.get_sub_domain(),
            "Type": record_type,
            "Value": ip_addr,
            "Ttl": self.ttl,
        }
        res, err = self._request("/api/Dns/UpdateDomainRecord", param, "GET")
        if err is not None:
            log("msg.update_domain_failed", domain, str(err))
            domain.update_status = UPDATED_FAILED
            return
        try:
            result = json.loads(res)
        except ValueError as e:
            if self.diagnostics:
                log("msg.nowcn_update_failed",
                    domain, str(e), self.last_url, res.decode("utf-8", "replace"))
            else:
                log("msg.update_domain_failed", domain, str(e))
            domain.update_status = UPDATED_FAILED
            return
        error = result.get("error", "") or ""
        if error:
            log("msg.update_domain_failed", domain, error)
            domain.update_status = UPDATED_FAILED
        else:
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS

    def _get_record_list(self, domain, typ: str):
        param = {
            "Domain": domain.domain_name,
            "Type": typ,
            "Host": domain.get_sub_domain(),
        }
        res, err = self._request("/api/Dns/DescribeRecordIndex", param, "GET")
        if err is not None:
            return {}, err
        try:
            return json.loads(res), None
        except ValueError as e:
            if self.diagnostics:
                return {}, Exception(log_str("msg.nowcn_parse_failed", 
                    str(e), self.last_url, res.decode("utf-8", "replace")))
            return {}, e

    def _sign(self, params: dict, method: str) -> str:
        params["AccessInstanceID"] = self.dns.get("id", "")
        params["SignatureMethod"] = "HMAC-SHA1"
        params["SignatureNonce"] = str(time.time_ns())
        params["Timestamp"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        keys = sorted(k for k in params if k != "Signature")
        canonicalized_query = "&".join(
            percent_encode(k) + "=" + percent_encode(params[k]) for k in keys)
        string_to_sign = method + "&" + percent_encode("/") + "&" + percent_encode(canonicalized_query)
        key = (self.dns.get("secret", "") + "&").encode("utf-8")
        signature = base64.b64encode(
            hmac.new(key, string_to_sign.encode("utf-8"), hashlib.sha1).digest()).decode("ascii")
        params["Signature"] = signature
        keys = sorted(keys + ["Signature"])
        return "&".join(percent_encode(k) + "=" + percent_encode(params[k]) for k in keys)

    def _request(self, api_path: str, params: dict, method: str):
        query_string = self._sign(params, method)
        full_url = self.base_url + api_path + "?" + query_string
        self.last_url = full_url
        try:
            resp = self.http_client.do(method, full_url, headers={"Accept": "application/json"})
        except Exception as e:  # noqa: BLE001
            return None, Exception(log_str("msg.nowcn_request_failed", e))
        body = resp.content
        if resp.status_code != 200:
            if self.diagnostics:
                return None, Exception(log_str("msg.nowcn_api_failed_url", 
                    full_url, resp.status_code, body.decode("utf-8", "replace")))
            return None, Exception(log_str("msg.nowcn_api_failed", 
                resp.status_code, body.decode("utf-8", "replace")))
        return body, None


class Nowcn(NowcnFamily):
    base_url = "https://api.now.cn"
    diagnostics = True