"""config configuration."""

import ipaddress
import os
import re
import subprocess
import sys
import threading

import yaml

from myddns.config.net_interface import get_net_interface
from myddns.config.password_validator import validate as validate_password
from myddns.util.bcrypt_util import hash_password, is_hashed_password
from myddns.util.crypto import open_str, seal_config
from myddns.util.http_client_util import create_bound_no_proxy_http_client, create_http_client_with_interface
from myddns.util.messages import log, log_str, init_log_lang
from myddns.util.user import get_config_file_path

# Ipv4Reg / Ipv6Reg — same regexes as the Go source
IPV4_REG = re.compile(r"((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])")
IPV6_REG = re.compile(r"([0-9A-Fa-f:.]{2,})")


class DnsConfig:
    """DnsConfig model.

    ipv4/ipv6 are dicts with keys: enable, get_type, url, net_interface, cmd,
    domains, ipv6_reg (ipv6 only).
    dns: dict with name/id/secret/ext_param.
    """

    def __init__(self, name="", ipv4=None, ipv6=None, dns=None, ttl="", http_interface="",
                 created_at="", updated_at="", creds=None):
        self.name = name
        self.ipv4 = {
            "enable": False, "get_type": "url", "url": "", "net_interface": "",
            "cmd": "", "domains": [],
        }
        if ipv4:
            self.ipv4.update(ipv4)
        self.ipv6 = {
            "enable": False, "get_type": "url", "url": "", "net_interface": "",
            "cmd": "", "ipv6_reg": "", "domains": [],
        }
        if ipv6:
            self.ipv6.update(ipv6)
        self.dns = {"name": "", "id": "", "secret": "", "ext_param": ""}
        if dns:
            self.dns.update(dns)
        self.ttl = ttl
        self.http_interface = http_interface
        self.created_at = created_at or ""
        self.updated_at = updated_at or ""
        # Credentials stored per provider: {provider: {"id":..., "secret":..., "extparam":...}}
        self.creds = dict(creds) if creds else {}

    # -- YAML mapping (yaml.v3 lowercases whole field names) ---------------
    def to_dict(self) -> dict:
        d = {}
        if self.name:
            d["name"] = self.name
        v4 = {"enable": bool(self.ipv4.get("enable")), "gettype": self.ipv4.get("get_type", ""),
              "url": self.ipv4.get("url", ""), "netinterface": self.ipv4.get("net_interface", ""),
              "cmd": self.ipv4.get("cmd", ""), "domains": self.ipv4.get("domains") or None}
        v6 = {"enable": bool(self.ipv6.get("enable")), "gettype": self.ipv6.get("get_type", ""),
              "url": self.ipv6.get("url", ""), "netinterface": self.ipv6.get("net_interface", ""),
              "cmd": self.ipv6.get("cmd", ""), "ipv6reg": self.ipv6.get("ipv6_reg", ""),
              "domains": self.ipv6.get("domains") or None}
        d["ipv4"] = v4
        d["ipv6"] = v6
        dns = {"name": self.dns.get("name", ""), "id": self.dns.get("id", ""),
               "secret": self.dns.get("secret", "")}
        if self.dns.get("ext_param"):
            dns["extparam"] = self.dns["ext_param"]
        if self.creds:
            creds = {}
            for provider, item in self.creds.items():
                if not isinstance(item, dict):
                    continue
                cred = {
                    "id": item.get("id", "") or "",
                    "secret": item.get("secret", "") or "",
                }
                if item.get("extparam"):
                    cred["extparam"] = item["extparam"]
                if cred["id"] or cred["secret"] or cred.get("extparam"):
                    creds[provider] = cred
            if creds:
                dns["creds"] = creds
        d["dns"] = dns
        if self.ttl:
            d["ttl"] = self.ttl
        if self.http_interface:
            d["httpinterface"] = self.http_interface
        if self.created_at:
            d["createdat"] = self.created_at
        if self.updated_at:
            d["updatedat"] = self.updated_at
        return d

    @staticmethod
    def from_dict(d: dict) -> "DnsConfig":
        d = d or {}
        v4 = d.get("ipv4") or {}
        v6 = d.get("ipv6") or {}
        dns = d.get("dns") or {}
        return DnsConfig(
            name=d.get("name", "") or "",
            ipv4={
                "enable": bool(v4.get("enable", False)),
                "get_type": v4.get("gettype", "") or "",
                "url": v4.get("url", "") or "",
                "net_interface": v4.get("netinterface", "") or "",
                "cmd": v4.get("cmd", "") or "",
                "domains": v4.get("domains") or [],
            },
            ipv6={
                "enable": bool(v6.get("enable", False)),
                "get_type": v6.get("gettype", "") or "",
                "url": v6.get("url", "") or "",
                "net_interface": v6.get("netinterface", "") or "",
                "cmd": v6.get("cmd", "") or "",
                "ipv6_reg": v6.get("ipv6reg", "") or "",
                "domains": v6.get("domains") or [],
            },
            dns={
                "name": dns.get("name", "") or "",
                "id": open_str(dns.get("id", "") or "", "dns.id"),
                "secret": open_str(dns.get("secret", "") or "", "dns.secret"),
                "ext_param": open_str(dns.get("extparam", "") or "", "dns.extparam"),
            },
            ttl=str(d.get("ttl", "") or ""),
            http_interface=d.get("httpinterface", "") or "",
            created_at=d.get("createdat", "") or "",
            updated_at=d.get("updatedat", "") or "",
            creds={
                str(p): {
                    "id": open_str((item or {}).get("id", "") or "", f"dns.creds.{p}.id"),
                    "secret": open_str((item or {}).get("secret", "") or "", f"dns.creds.{p}.secret"),
                    "extparam": open_str((item or {}).get("extparam", "") or "", f"dns.creds.{p}.extparam"),
                }
                for p, item in (dns.get("creds") or {}).items()
                if isinstance(item, dict)
            },
        )

    # -- IP acquisition ------------------------
    def _get_ipv4_addr_from_interface(self) -> str:
        ipv4, _, err = get_net_interface()
        if err is not None:
            log("msg.nic_ipv4_failed")
            return ""
        for ni in ipv4:
            if ni["name"] == self.ipv4.get("net_interface") and ni["address"]:
                return ni["address"][0]
        log("msg.nic_ipv4_failed_name", self.ipv4.get("net_interface"))
        return ""

    def _get_ipv4_addr_from_url(self) -> str:
        client = create_bound_no_proxy_http_client("tcp4", self.http_interface)
        urls = (self.ipv4.get("url") or "").split(",")
        for url in urls:
            url = url.strip()
            try:
                resp = client.get(url)
            except Exception as e:  # noqa: BLE001
                log("msg.get_ipv4_by_api_failed", url)
                log("msg.exception", e)
                continue
            body = resp.content.decode("utf-8", "replace")
            m = IPV4_REG.search(body)
            result = m.group(0) if m else ""
            if not result:
                log("msg.ipv4_result_failed", url, body)
            return result
        return ""

    def _get_ipv6_addr_from_interface(self) -> str:
        _, ipv6, err = get_net_interface()
        if err is not None:
            log("msg.nic_ipv6_failed")
            return ""
        ipv6_reg = self.ipv6.get("ipv6_reg", "")
        for ni in ipv6:
            if ni["name"] == self.ipv6.get("net_interface") and ni["address"]:
                addrs = ni["address"]
                if ipv6_reg:
                    # @N — match Nth IPv6
                    if re.search(r"@\d", ipv6_reg):
                        try:
                            num = int(ipv6_reg[1:])
                        except ValueError:
                            num = None
                        if num is not None:
                            if num > 0:
                                if num <= len(addrs):
                                    return addrs[num - 1]
                                log("msg.ipv6_index_not_found", num)
                                return addrs[0]
                            log("msg.ipv6_reg_invalid", ipv6_reg)
                            return ""
                    # regex match
                    log("msg.ipv6_reg_using", ipv6_reg)
                    try:
                        comp = re.compile(ipv6_reg)
                        for a in addrs:
                            if comp.search(a):
                                log("msg.ipv6_matched", a)
                                return a
                    except re.error:
                        pass
                    log("msg.ipv6_no_match")
                return addrs[0]
        log("msg.nic_ipv6_failed_name", self.ipv6.get("net_interface"))
        return ""

    def _get_ipv6_addr_from_url(self) -> str:
        client = create_bound_no_proxy_http_client("tcp6", self.http_interface)
        urls = (self.ipv6.get("url") or "").split(",")
        for url in urls:
            url = url.strip()
            try:
                resp = client.get(url)
            except Exception as e:  # noqa: BLE001
                log("msg.get_ipv6_by_api_failed", url)
                log("msg.exception", e)
                continue
            body = resp.content.decode("utf-8", "replace")
            result = find_ipv6_in_text(body)
            if not result:
                log("msg.ipv6_result_failed", url, body)
            return result
        return ""

    def _get_addr_from_cmd(self, addr_type: str) -> str:
        if addr_type == "IPv4":
            cmd = self.ipv4.get("cmd", "")
        else:
            cmd = self.ipv6.get("cmd", "")
        if not cmd:
            return ""
        import shutil
        if sys.platform == "win32":
            argv = ["powershell", "-Command", cmd]
        else:
            if shutil.which("bash"):
                argv = ["bash", "-c", cmd]
            else:
                argv = ["sh", "-c", cmd]
        try:
            proc = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
            out = proc.stdout.decode("utf-8", "replace")
            if proc.returncode != 0:
                log("msg.cmd_result_failed_status",
                    addr_type, " ".join(argv), out, f"exit status {proc.returncode}")
                return ""
        except (OSError, subprocess.SubprocessError) as e:
            log("msg.cmd_result_failed_status",
                addr_type, " ".join(argv), "", str(e))
            return ""
        if addr_type == "IPv4":
            m = IPV4_REG.search(out)
            result = m.group(0) if m else ""
        else:
            result = find_ipv6_in_text(out)
        if not result:
            log("msg.cmd_result_failed_stdout", addr_type, " ".join(argv), out)
        return result

    def get_ipv4_addr(self) -> str:
        get_type = self.ipv4.get("get_type")
        if get_type == "netInterface":
            return self._get_ipv4_addr_from_interface()
        if get_type == "url":
            return self._get_ipv4_addr_from_url()
        if get_type == "cmd":
            return self._get_addr_from_cmd("IPv4")
        print("IPv4's get IP method is unknown")
        return ""

    def get_ipv6_addr(self) -> str:
        get_type = self.ipv6.get("get_type")
        if get_type == "netInterface":
            return self._get_ipv6_addr_from_interface()
        if get_type == "url":
            return self._get_ipv6_addr_from_url()
        if get_type == "cmd":
            return self._get_addr_from_cmd("IPv6")
        print("IPv6's get IP method is unknown")
        return ""

    def get_http_client(self):
        return create_http_client_with_interface(self.http_interface)


def find_ipv6_in_text(text: str) -> str:
    for m in IPV6_REG.finditer(text):
        candidate = m.group(0)
        try:
            ip = ipaddress.ip_address(candidate)
        except ValueError:
            continue
        # net.ParseIP(...).To4() == nil → must be IPv6 (not v4-mapped)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is None:
            return candidate
    return ""


class Config:
    """Config model (embeds User and Webhook)."""

    def __init__(self):
        self.dns_conf = []          # list[DnsConfig]
        self.username = ""
        self.password = ""
        self.webhook_url = ""
        self.webhook_request_body = ""
        self.webhook_headers = ""
        self.not_allow_wan_access = False
        self.lang = ""

    def to_dict(self) -> dict:
        # Go embedded structs (User, Webhook) are inlined by yaml.v3
        d = {"dnsconf": [c.to_dict() for c in self.dns_conf]}
        d["username"] = self.username
        d["password"] = self.password
        d["webhookurl"] = self.webhook_url
        d["webhookrequestbody"] = self.webhook_request_body
        d["webhookheaders"] = self.webhook_headers
        d["notallowwanaccess"] = self.not_allow_wan_access
        if self.lang:
            d["lang"] = self.lang
        return d

    @staticmethod
    def from_dict(d: dict) -> "Config":
        c = Config()
        d = d or {}
        c.dns_conf = [DnsConfig.from_dict(x) for x in (d.get("dnsconf") or [])]
        c.username = d.get("username", "") or ""
        c.password = d.get("password", "") or ""
        c.webhook_url = open_str(d.get("webhookurl", "") or "", "webhookurl")
        c.webhook_request_body = open_str(d.get("webhookrequestbody", "") or "", "webhookrequestbody")
        c.webhook_headers = open_str(d.get("webhookheaders", "") or "", "webhookheaders")
        c.not_allow_wan_access = bool(d.get("notallowwanaccess", False))
        c.lang = d.get("lang", "") or ""
        return c

    def compatible_config(self):
        # hash plaintext password
        if self.password and not is_hashed_password(self.password):
            try:
                self.password = hash_password(self.password)
                self.save_config()
            except Exception:  # noqa: BLE001
                pass
        # compat with pre-v5.0.0 config (single DnsConfig at top level)
        if self.dns_conf:
            return
        path = get_config_file_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "rb") as f:
                data = yaml.safe_load(f) or {}
        except Exception:  # noqa: BLE001
            return
        dns_conf = DnsConfig.from_dict(data)
        if dns_conf.dns.get("name"):
            with _cache_lock:
                global _cache_config
                self.dns_conf.append(dns_conf)
                _cache_config = self

    def save_config(self):
        global _cache_config, _cache_err
        with _cache_lock:
            try:
                data = seal_config(self.to_dict())
                byt = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
            except Exception as e:  # noqa: BLE001
                log("msg.crypto_encrypt_failed", str(e))
                return e
            path = get_config_file_path()
            try:
                # 0600
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(byt)
                if sys.platform != "win32":
                    os.chmod(path, 0o600)
            except OSError as e:
                print(e)
                return e
            log("msg.config_saved", path)
            _cache_config = None
            _cache_err = None
            return None

    def reset_password(self, new_password: str):
        init_log_lang(self.lang)
        try:
            hashed_pwd = self.check_password(new_password)
        except ValueError as e:
            log("%s", str(e))
            return
        self.password = hashed_pwd
        self.save_config()
        log("msg.password_reset_ok", self.username)

    def check_password(self, new_password: str) -> str:
        min_entropy_bits = 30.0
        if self.not_allow_wan_access:
            min_entropy_bits = 25.0
        try:
            validate_password(new_password, min_entropy_bits)
        except ValueError:
            raise ValueError(log_str("msg.password_insecure")) from None
        try:
            return hash_password(new_password)
        except Exception as e:  # noqa: BLE001
            raise ValueError(log_str("msg.exception", str(e))) from None


# -- config cache -----------------------------------------------------------
_cache_lock = threading.RLock()
_cache_config = None
_cache_err = None


def get_config_cached():
    """Returns (Config, err). Mirrors GetConfigCached."""
    global _cache_config, _cache_err
    with _cache_lock:
        if _cache_config is not None:
            return _cache_config, _cache_err
        conf = Config()
        _cache_config = conf
        path = get_config_file_path()
        if not os.path.exists(path):
            _cache_err = FileNotFoundError(f"stat {path}: no such file or directory")
            return conf, _cache_err
        try:
            with open(path, "rb") as f:
                byt = f.read()
        except OSError as e:
            log("msg.exception", e)
            _cache_err = e
            return conf, e
        try:
            data = yaml.safe_load(byt) or {}
            if not isinstance(data, dict):
                raise ValueError("yaml: invalid config format")
            conf = Config.from_dict(data)
        except Exception as e:  # noqa: BLE001
            log("msg.exception", e)
            _cache_config = Config()
            _cache_err = e
            return _cache_config, e
        _cache_config = conf
        if conf.username == "" and conf.password == "":
            conf.not_allow_wan_access = True
        _cache_err = None
        return conf, None


def clear_config_cache():
    global _cache_config, _cache_err
    with _cache_lock:
        _cache_config = None
        _cache_err = None