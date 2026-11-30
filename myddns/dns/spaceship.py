"""spaceship DNS provider."""

import json

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS
from myddns.dns.base import BaseProvider
from myddns.util.aliyun_signer import UrlValues
from myddns.util.messages import log

SPACESHIP_API = "https://spaceship.dev/api/v1/dns/records"
MAX_RECORDS = 500


class Spaceship(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 600
        self.header = {
            "X-API-Key": dns_conf.dns.get("id", ""),
            "X-API-Secret": dns_conf.dns.get("secret", ""),
            "Content-Type": "application/json",
        }

    def add_update_domain_records(self):
        for record_type in ("A", "AAAA"):
            ip, domains = self.domains.get_new_ip_result(record_type)
            if not ip:
                continue
            for domain in domains:
                has_updated, err = self._update_record(record_type, ip, domain)
                if err is not None:
                    log("msg.update_domain_failed", domain, err)
                    domain.update_status = UPDATED_FAILED
                    continue
                if not has_updated:
                    log("msg.ip_unchanged", ip, domain)
                else:
                    log("msg.update_domain_ok", domain, ip)
                    domain.update_status = UPDATED_SUCCESS
        return self.domains

    def _request(self, domain, method: str, query: UrlValues, payload: bytes):
        url = f"{SPACESHIP_API}/{domain.domain_name}"
        if query and len(query):
            url += "?" + query.encode()
        try:
            resp = self.http_client.do(method, url, data=payload, headers=dict(self.header))
        except Exception as e:  # noqa: BLE001
            return None, e
        response = resp.content
        if resp.status_code not in (200, 204):
            try:
                e = json.loads(response)
            except ValueError as err:
                return response, err
            return response, Exception("request error: %s" % e.get("detail", ""))
        return response, None

    def _create_record(self, record_type: str, ip: str, domain):
        payload = {
            "force": True,
            "items": [{"type": record_type, "address": ip, "name": domain.sub_domain, "ttl": self.ttl}],
        }
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        _, err = self._request(domain, "PUT", UrlValues(), data)
        return err

    def _get_records(self, record_type: str, domain):
        query = UrlValues({"take": [str(MAX_RECORDS)], "skip": ["0"]})
        resp, err = self._request(domain, "GET", query, b"")
        if err is not None:
            return None, err
        try:
            response = json.loads(resp)
        except ValueError as e:
            return None, e
        total = response.get("total", 0)
        if total > MAX_RECORDS:
            return None, Exception(f"could not fetch all {total} records in a one request")
        ips = []
        for item in response.get("items") or []:
            if item.get("type") == record_type and item.get("name") == domain.sub_domain:
                ips.append(item.get("address"))
        return ips, None

    def _delete_records(self, record_type: str, domain, ips: list):
        if not ips:
            return None
        if len(ips) > MAX_RECORDS:
            return Exception(f"could not delete all {len(ips)} records in a one request")
        payload = [{"type": record_type, "address": ip, "name": domain.sub_domain} for ip in ips]
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        _, err = self._request(domain, "DELETE", UrlValues(), data)
        return err

    def _update_record(self, record_type: str, ip: str, domain):
        ips, err = self._get_records(record_type, domain)
        if err is not None:
            return False, err
        if len(ips) == 1 and ips[0] == ip:
            return False, None
        err = self._delete_records(record_type, domain, ips)
        if err is not None:
            return False, err
        err = self._create_record(record_type, ip, domain)
        return True, err