"""traffic_route DNS provider (Volcengine DNS)."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS, UPDATED_NOTHING
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log
from myddns.util.traffic_route_signer import traffic_route_signer


def _meta_error(data) -> tuple:
    err = (((data or {}).get("ResponseMetadata") or {}).get("Error")) or {}
    return err.get("Code", "") or "", err.get("Message", "") or ""


class TrafficRoute(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 600

    def add_update_domain_records(self):
        self._add_update_domain_records("A")
        self._add_update_domain_records("AAAA")
        return self.domains

    def _add_update_domain_records(self, record_type: str):
        ip_addr, domains = self.domains.get_new_ip_result(record_type)
        if not ip_addr:
            return
        for domain in domains:
            zone_id = self._get_zid(domain)
            record_resp, _ = self._request("GET", "ListRecords", {
                "ZID": [str(zone_id)],
                "Type": [record_type],
                "Host": [domain.get_sub_domain()],
                "SearchMode": ["exact"],
                "PageNumber": ["1"],
                "PageSize": ["500"],
            })
            records = ((record_resp or {}).get("Result") or {}).get("Records") or []
            found = False
            for record in records:
                if record.get("Type") == record_type and record.get("Host") == domain.get_sub_domain():
                    self._modify(record, domain, ip_addr)
                    found = True
                    break
            if not found:
                self._create(zone_id, domain, record_type, ip_addr)

    def _get_zid(self, domain) -> int:
        data, err = self._request("GET", "ListZones", {"Key": [domain.domain_name]})
        if err is not None:
            log("msg.query_domain_failed", err)
            domain.update_status = UPDATED_FAILED
            return 0
        zones = ((data or {}).get("Result") or {}).get("Zones") or []
        if not zones:
            log("msg.domain_not_in_provider", domain.domain_name)
            domain.update_status = UPDATED_FAILED
            return 0
        for zone in zones:
            if zone.get("ZoneName") == domain.domain_name:
                return zone.get("ZID", 0)
        return 0

    def _create(self, zone_id: int, domain, record_type: str, ip_addr: str):
        record = {
            "ZID": zone_id,
            "RecordID": "",
            "Host": domain.get_sub_domain(),
            "Type": record_type,
            "Value": ip_addr,
            "TTL": self.ttl,
            "Line": "default",
        }
        data, err = self._request("POST", "CreateRecord", record)
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _meta_error(data)
        if code == "":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, ip_addr: str):
        if record.get("Value") == ip_addr:
            log("msg.ip_unchanged_domain", ip_addr, domain)
            domain.update_status = UPDATED_NOTHING
            return
        record = dict(record)
        record["Value"] = ip_addr
        record["TTL"] = self.ttl
        data, err = self._request("POST", "UpdateRecord", record)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _meta_error(data)
        if code == "":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _request(self, method: str, action: str, data):
        if isinstance(data, dict) and all(isinstance(v, (list, tuple)) for v in data.values()):
            query_params, json_str = data, b""
        else:
            query_params = {}
            json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8") if data is not None else b""
        url, headers, body = traffic_route_signer(
            method, query_params, {}, self.dns.get("id", ""), self.dns.get("secret", ""), action, json_str)
        try:
            resp = self.http_client.do(method, url, data=body, headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)