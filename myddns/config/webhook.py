"""webhook configuration."""

import json
import time
from urllib.parse import urlsplit, urlunsplit

from myddns.config.domains import UPDATED_NOTHING, UPDATED_FAILED, UPDATED_SUCCESS
from myddns.util.aliyun_signer import parse_query
from myddns.util.http_client_util import create_http_client, get_http_response_org
from myddns.util.messages import log, log_str
from myddns.util.string_util import split_lines

_updated_failed_times = 0


def has_json_prefix(s: str) -> bool:
    return s.startswith("{") or s.startswith("[")


def exec_webhook(domains, conf):
    """Returns (v4_status, v6_status)."""
    global _updated_failed_times
    v4_status = get_domains_status(domains.ipv4_domains)
    v6_status = get_domains_status(domains.ipv6_domains)

    if conf.webhook_url and (v4_status != UPDATED_NOTHING or v6_status != UPDATED_NOTHING):
        if v4_status == UPDATED_FAILED or v6_status == UPDATED_FAILED:
            _updated_failed_times += 1
            if _updated_failed_times != 3:
                log("msg.webhook_wait_third", _updated_failed_times)
                return v4_status, v6_status
        else:
            _updated_failed_times = 0

        method = "GET"
        post_para = ""
        timestamp = str(int(time.time()))
        content_type = "application/x-www-form-urlencoded"
        if conf.webhook_request_body:
            method = "POST"
            post_para = replace_para(domains, conf.webhook_request_body, v4_status, v6_status, timestamp)
            try:
                json.loads(post_para)
                content_type = "application/json"
            except ValueError:
                if has_json_prefix(post_para):
                    log("msg.webhook_body_invalid")
        request_url = replace_para(domains, conf.webhook_url, v4_status, v6_status, timestamp)
        try:
            u = urlsplit(request_url)
        except ValueError:
            log("msg.webhook_url_invalid")
            return v4_status, v6_status
        if not u.scheme or not u.netloc and "://" in request_url:
            log("msg.webhook_url_invalid")
            return v4_status, v6_status

        q = parse_query(u.query)
        request_url = urlunsplit((u.scheme, u.netloc, u.path, q.encode(), u.fragment))

        headers = extract_headers(conf.webhook_headers)
        headers["content-type"] = content_type

        client = create_http_client()
        try:
            resp = client.do(method, request_url, data=post_para.encode("utf-8") if post_para else None,
                             headers=headers)
            err = None
        except Exception as e:  # noqa: BLE001
            resp, err = None, e
        body, err = get_http_response_org(resp, err)
        if err is None:
            log("msg.webhook_ok", body.decode("utf-8", "replace"))
        else:
            log("msg.webhook_failed", err)
    return v4_status, v6_status


def get_domains_status(domains) -> str:
    success_num = 0
    for d in domains:
        if d.update_status == UPDATED_FAILED:
            return UPDATED_FAILED
        if d.update_status == UPDATED_SUCCESS:
            success_num += 1
    if success_num > 0:
        return UPDATED_SUCCESS
    return UPDATED_NOTHING


def replace_para(domains, org_para: str, ipv4_result: str, ipv6_result: str, timestamp: str) -> str:
    return (
        org_para
        .replace("#{ipv4Addr}", domains.ipv4_addr)
        .replace("#{ipv4Result}", log_str(ipv4_result))
        .replace("#{ipv4Domains}", get_domains_str(domains.ipv4_domains))
        .replace("#{ipv6Addr}", domains.ipv6_addr)
        .replace("#{ipv6Result}", log_str(ipv6_result))
        .replace("#{ipv6Domains}", get_domains_str(domains.ipv6_domains))
        .replace("#{timestamp}", timestamp)
    )


def get_domains_str(domains) -> str:
    return ",".join(d.string() for d in domains)


def extract_headers(s: str) -> dict:
    lines = split_lines(s)
    headers = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split(":", 1)
        if len(parts) != 2:
            log("msg.webhook_header_invalid", line)
            continue
        headers[parts[0].strip()] = parts[1].strip()
    return headers