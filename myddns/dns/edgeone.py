"""edgeone DNS provider."""

import json

import idna as _idna

from myddns.config.domains import UPDATED_FAILED, UPDATED_SUCCESS, DomainTuple
from myddns.dns.base import BaseProvider
from myddns.util.http_client_util import get_http_response
from myddns.util.messages import log, log_str
from myddns.util.tencent_cloud_signer import tencent_cloud_signer, EDGEONE

EDGEONE_ENDPOINT = "https://teo.tencentcloudapi.com"
EDGEONE_VERSION = "2022-09-01"
EDGEONE_ORIGIN_RECORD_TYPE = "IP_DOMAIN"


def _to_ascii_strict(d: str) -> str:
    try:
        return _idna.encode(d).decode("ascii").rstrip(".")
    except Exception:  # noqa: BLE001
        return ""


def _resp(data) -> dict:
    return (data or {}).get("Response") or {}


def _err_code_message(data) -> tuple:
    err = _resp(data).get("Error") or {}
    return err.get("Code", "") or "", err.get("Message", "") or ""


def _clean_record(record: dict) -> dict:
    """EdgeOneRecord JSON: Weight/RecordId/Status omitempty."""
    out = {
        "ZoneId": record.get("ZoneId", ""),
        "Name": record.get("Name", ""),
        "Type": record.get("Type", ""),
        "Content": record.get("Content", ""),
        "Location": record.get("Location", ""),
        "TTL": record.get("TTL", 0),
    }
    if record.get("Weight"):
        out["Weight"] = record["Weight"]
    if record.get("RecordId"):
        out["RecordId"] = record["RecordId"]
    if record.get("Status"):
        out["Status"] = record["Status"]
    return out


class EdgeOne(BaseProvider):
    def init(self, dns_conf, ipv4cache, ipv6cache):
        self.init_common(dns_conf, ipv4cache, ipv6cache)
        try:
            self.ttl = int(dns_conf.ttl) if dns_conf.ttl else 600
        except ValueError:
            self.ttl = 600

    def add_update_domain_records(self):
        ipv4_addr, ipv4_domains = self.domains.get_new_ip_result("A")
        ipv6_addr, ipv6_domains = self.domains.get_new_ip_result("AAAA")
        self._add_update_origin_groups(
            _build_domain_tuples(self.domains, ipv4_addr, ipv4_domains, ipv6_addr, ipv6_domains))
        self._add_update_domain_records("A", ipv4_addr, ipv4_domains)
        self._add_update_domain_records("AAAA", ipv6_addr, ipv6_domains)
        return self.domains

    def _add_update_domain_records(self, record_type: str, ip_addr: str, domains: list):
        if not ip_addr:
            return
        for domain in domains:
            if self._is_origin_group_domain(domain):
                continue
            zone_result, err = self._get_zone(domain.domain_name)
            resp = _resp(zone_result)
            zones = resp.get("Zones") or []
            if err is not None or (resp.get("TotalCount") or 0) <= 0 or zones[0].get("ZoneName") != domain.domain_name:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            zone_id = zones[0].get("ZoneId", "")
            record_result, err = self._get_record_list(domain, record_type, zone_id)
            if err is not None:
                log("msg.query_domain_failed", err)
                domain.update_status = UPDATED_FAILED
                return
            params = domain.get_custom_params()
            if params.has("RecordId"):
                def is_valid(r):
                    return r.get("RecordId") == params.get("RecordId")
            else:
                def is_valid(r):
                    return r.get("Status") == "enable" or (r.get("Status") == "disable" and r.get("Content") == ip_addr)
            record_selected = None
            for r in _resp(record_result).get("DnsRecords") or []:
                if is_valid(r):
                    record_selected = r
                    break
            if record_selected is not None:
                self._modify(record_selected, domain, record_type, ip_addr, zone_id)
            else:
                self._create(domain, record_type, ip_addr, zone_id)

    def _full_domain(self, domain) -> str:
        d = domain.domain_name
        if domain.sub_domain and domain.sub_domain != "@":
            d = domain.sub_domain + "." + domain.domain_name
        return d

    def _create(self, domain, record_type: str, ip_addr: str, zone_id: str):
        record = {
            "ZoneId": zone_id,
            "Name": _to_ascii_strict(self._full_domain(domain)),
            "Type": record_type,
            "Content": ip_addr,
            "Location": self._get_location(domain),
            "TTL": self.ttl,
        }
        data, err = self._request("CreateDnsRecord", _clean_record(record))
        if err is not None:
            log("msg.add_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _err_code_message(data)
        if code == "":
            log("msg.add_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.add_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _modify(self, record: dict, domain, record_type: str, ip_addr: str, zone_id: str):
        if record.get("Content") == ip_addr:
            log("msg.ip_unchanged", ip_addr, domain)
            return
        record = dict(record)
        record["ZoneId"] = zone_id
        record["Name"] = _to_ascii_strict(self._full_domain(domain))
        record["Type"] = record_type
        record["Content"] = ip_addr
        record["Location"] = self._get_location(domain)
        record["TTL"] = self.ttl
        payload = {"ZoneId": zone_id, "DnsRecords": [_clean_record(record)]}
        data, err = self._request("ModifyDnsRecords", payload)
        if err is not None:
            log("msg.update_domain_failed", domain, err)
            domain.update_status = UPDATED_FAILED
            return
        code, message = _err_code_message(data)
        if code == "":
            log("msg.update_domain_ok", domain, ip_addr)
            domain.update_status = UPDATED_SUCCESS
        else:
            log("msg.update_domain_failed", domain, message)
            domain.update_status = UPDATED_FAILED

    def _get_zone(self, domain_name: str):
        record = {"Filters": [{"Name": "zone-name", "Values": [_to_ascii_strict(domain_name)]}]}
        return self._request("DescribeZones", record)

    def _get_record_list(self, domain, record_type: str, zone_id: str):
        record = {
            "ZoneId": zone_id,
            "Filters": [
                {"Name": "name", "Values": [_to_ascii_strict(self._full_domain(domain))]},
                {"Name": "type", "Values": [record_type]},
            ],
        }
        return self._request("DescribeDnsRecords", record)

    def _get_location(self, domain) -> str:
        params = domain.get_custom_params()
        if params.has("Location"):
            return params.get("Location")
        return "Default"

    # -- origin group ----------------------------------
    def _is_origin_group_domain(self, domain) -> bool:
        if domain is None:
            return False
        params = domain.get_custom_params()
        return params.has("GroupId") or params.has("OriginGroupName")

    def _add_update_origin_groups(self, domain_cache: dict):
        for dt in domain_cache.values():
            if dt is None or dt.primary is None or not self._is_origin_group_domain(dt.primary):
                continue
            zone_id, err = self._get_zone_id(dt.primary)
            if err is not None:
                log("msg.edgeone_site_query_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                continue
            records, err = self._get_desired_origin_records(dt)
            if err is not None:
                log("msg.edgeone_group_build_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                continue
            origin_group, err = self._get_origin_group(dt.primary, zone_id)
            if err is not None:
                log("msg.edgeone_group_query_failed", err)
                dt.set_update_status(UPDATED_FAILED)
                continue
            self._modify_origin_group(origin_group, dt, zone_id, records)

    def _get_zone_id(self, domain):
        params = domain.get_custom_params()
        if params.has("ZoneId"):
            return params.get("ZoneId"), None
        zone_result, err = self._get_zone(domain.domain_name)
        if err is not None:
            return "", err
        resp = _resp(zone_result)
        if (resp.get("TotalCount") or 0) <= 0:
            return "", Exception(log_str("msg.edgeone_site_not_found", domain.domain_name))
        for zone in resp.get("Zones") or []:
            if zone.get("ZoneName") == domain.domain_name:
                return zone.get("ZoneId", ""), None
        return "", Exception(log_str("msg.edgeone_site_not_found", domain.domain_name))

    def _get_desired_origin_records(self, dt):
        domain = dt.primary
        domain_name = domain.string()
        weight = self._get_origin_weight(domain)
        records = []
        if self._has_domain(self.domains.ipv4_domains, domain_name):
            if not self.domains.ipv4_addr:
                return None, Exception(log_str("msg.edgeone_no_ipv4", domain))
            records.append({"Record": self.domains.ipv4_addr, "Type": EDGEONE_ORIGIN_RECORD_TYPE, "Weight": weight})
        if self._has_domain(self.domains.ipv6_domains, domain_name):
            if not self.domains.ipv6_addr:
                return None, Exception(log_str("msg.edgeone_no_ipv6", domain))
            records.append({"Record": self.domains.ipv6_addr, "Type": EDGEONE_ORIGIN_RECORD_TYPE, "Weight": weight})
        if not records:
            return None, Exception(log_str("msg.edgeone_no_origin_record", domain))
        return records, None

    @staticmethod
    def _has_domain(domains, full_domain: str) -> bool:
        return any(d is not None and d.string() == full_domain for d in domains)

    @staticmethod
    def _get_origin_weight(domain) -> int:
        weight = 100
        if domain is None:
            return weight
        s = domain.get_custom_params().get("Weight")
        if s:
            try:
                v = int(s)
                if v > 0:
                    weight = v
            except ValueError:
                pass
        return weight

    def _get_origin_group(self, domain, zone_id: str):
        params = domain.get_custom_params()
        record = {"ZoneId": zone_id}
        if params.has("GroupId"):
            record["Filters"] = [{"Name": "origin-group-id", "Values": [params.get("GroupId")]}]
        elif params.has("OriginGroupName"):
            record["Filters"] = [{"Name": "origin-group-name", "Values": [params.get("OriginGroupName")]}]
        else:
            return {}, Exception("msg.edgeone_groupid_required")
        data, err = self._request("DescribeOriginGroup", record)
        if err is not None:
            return {}, err
        code, message = _err_code_message(data)
        if code:
            return {}, Exception(message)
        resp = _resp(data)
        groups = resp.get("OriginGroups") or []
        if (resp.get("TotalCount") or 0) <= 0 or not groups:
            return {}, Exception(log_str("msg.edgeone_group_not_found", domain))
        if params.has("GroupId"):
            group_id = params.get("GroupId")
            for group in groups:
                if group.get("GroupId") == group_id:
                    return group, None
            return {}, Exception(log_str("msg.edgeone_group_id_not_found", group_id))
        group_name = params.get("OriginGroupName")
        for group in groups:
            if group.get("Name") == group_name:
                return group, None
        if len(groups) == 1:
            return groups[0], None
        return {}, Exception("msg.edgeone_group_ambiguous")

    def _modify_origin_group(self, origin_group: dict, dt, zone_id: str, records: list):
        if _same_origin_records(origin_group.get("Records") or [], records):
            log("msg.edgeone_ip_unchanged",
                ",".join(_origin_record_values(records)), origin_group.get("Name", ""))
            return
        payload = {
            "ZoneId": zone_id,
            "GroupId": origin_group.get("GroupId", ""),
            "Records": records,
        }
        data, err = self._request("ModifyOriginGroup", payload)
        if err is not None:
            log("msg.edgeone_update_failed", origin_group.get("Name", ""), err)
            dt.set_update_status(UPDATED_FAILED)
            return
        code, message = _err_code_message(data)
        if code == "":
            log("msg.edgeone_update_ok",
                origin_group.get("Name", ""), ",".join(_origin_record_values(records)))
            dt.set_update_status(UPDATED_SUCCESS)
        else:
            log("msg.edgeone_update_failed", origin_group.get("Name", ""), message)
            dt.set_update_status(UPDATED_FAILED)

    def _request(self, action: str, data):
        json_str = json.dumps(data, separators=(",", ":"), ensure_ascii=False) if data is not None else ""
        headers = {"Content-Type": "application/json", "X-TC-Version": EDGEONE_VERSION}
        tencent_cloud_signer(self.dns.get("id", ""), self.dns.get("secret", ""), headers,
                             action, json_str, EDGEONE)
        try:
            resp = self.http_client.do("POST", EDGEONE_ENDPOINT,
                                       data=json_str.encode("utf-8"), headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        return get_http_response(resp, err)


def _build_domain_tuples(domains, ipv4_addr, ipv4_domains, ipv6_addr, ipv6_domains) -> dict:
    if not ipv4_addr and not ipv6_addr:
        return {}
    results = {}
    _append_tuples(results, ipv4_addr, ipv4_domains,
                   DomainTuple(record_type="A", ipv4_addr=domains.ipv4_addr, ipv6_addr=domains.ipv6_addr))
    _append_tuples(results, ipv6_addr, ipv6_domains,
                   DomainTuple(record_type="AAAA", ipv4_addr=domains.ipv4_addr, ipv6_addr=domains.ipv6_addr))
    return results


def _append_tuples(results: dict, ip_addr: str, domains: list, template: DomainTuple):
    if not ip_addr:
        return
    for domain in domains:
        if domain is None:
            continue
        domain_str = domain.string()
        if domain_str in results:
            t = results[domain_str]
            if t.record_type != template.record_type:
                t.record_type = "A/AAAA"
            t.primary = domain
            t.domains.append(domain)
            t.ip_addrs.append(ip_addr)
            continue
        t = DomainTuple(record_type=template.record_type,
                        ipv4_addr=template.ipv4_addr, ipv6_addr=template.ipv6_addr)
        t.primary = domain
        t.domains = [domain]
        t.ip_addrs = [ip_addr]
        results[domain_str] = t


def _origin_record_keys(records) -> list:
    return sorted("%s|%s|%d" % (r.get("Record", ""), r.get("Type", ""), r.get("Weight", 0) or 0)
                  for r in records)


def _origin_record_values(records) -> list:
    return sorted(r.get("Record", "") for r in records)


def _same_origin_records(current, desired) -> bool:
    if len(current) != len(desired):
        return False
    return _origin_record_keys(current) == _origin_record_keys(desired)