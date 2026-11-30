"""CLI entry point.

Usage: python -m myddns [flags]   (or: python myddns/main.py [flags])
"""

import argparse
import os
import sys
import threading
import time

import myddns
from myddns import service
from myddns.config import config as _config
from myddns.util import net_resolver
from myddns.util.docker_util import is_run_in_docker
from myddns.util.http_client_util import set_insecure_skip_verify
from myddns.util.ip_cache import IPCACHE_TIMES_ENV
from myddns.util.messages import init_log_lang, log, log_str
from myddns.util.osutil import start_detached_process
from myddns.util.termux import is_termux
from myddns.util.user import CONFIG_FILE_PATH_ENV, get_config_file_path_default
from myddns.web import basic as web_basic

version = myddns.__version__


def _parse_listen(listen: str):
    """Mirror net.ResolveTCPAddr('tcp', listen) validation."""
    if listen.startswith("["):
        idx = listen.rfind("]")
        if idx == -1:
            raise ValueError(f"address {listen}: missing ']' in address")
        host = listen[1:idx]
        rest = listen[idx + 1:]
        if not rest.startswith(":"):
            raise ValueError(f"address {listen}: missing port in address")
        port = rest[1:]
    else:
        idx = listen.rfind(":")
        if idx == -1:
            raise ValueError(f"address {listen}: missing port in address")
        host, port = listen[:idx], listen[idx + 1:]
    try:
        port_num = int(port)
    except ValueError:
        raise ValueError(f"address {listen}: invalid port") from None
    if not (0 <= port_num <= 65535):
        raise ValueError(f"address {listen}: invalid port")
    return host or "0.0.0.0", port_num


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="myddns", add_help=True, allow_abbrev=False)
    p.add_argument("-v", action="store_true", help="myddns version")
    p.add_argument("-u", action="store_true", help="Upgrade myddns to the latest version")
    p.add_argument("-l", default=":9876", metavar="ADDR", help="Listen address")
    p.add_argument("-f", type=int, default=300, metavar="SECONDS", help="Update frequency(seconds)")
    p.add_argument("-cacheTimes", type=int, default=5, help="Cache times")
    p.add_argument("-s", default="", metavar="TYPE", help="Service management (install|uninstall|restart)")
    p.add_argument("-c", default=get_config_file_path_default(), metavar="PATH",
                   help="Custom configuration file path")
    p.add_argument("-noweb", action="store_true", help="No web service")
    p.add_argument("-skipVerify", action="store_true", help="Skip certificate verification")
    p.add_argument("-dns", default="", metavar="SERVER", help="Custom DNS server address, example: 8.8.8.8")
    p.add_argument("-resetPassword", default="", metavar="PWD", help="Reset password to the one entered")
    p.add_argument("-d", action="store_true", help="Run in background (daemon/detached)")
    return p


def _run_as_daemon():
    exe = sys.executable
    script = os.path.abspath(__file__)
    args = [exe, script]
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        if argv[i] == "-d":
            i += 1
            continue
        args.append(argv[i])
        i += 1
    start_detached_process(exe, args)


def _run_web_server(listen: str):
    from werkzeug.serving import make_server
    from myddns.web.app import create_app

    host, port = _parse_listen(listen)
    app = create_app()
    log("msg.listening", listen)
    try:
        srv = make_server(host, port, app, threaded=True)
    except OSError as e:
        raise RuntimeError(log_str("msg.listen_port_failed", e)) from e
    srv.serve_forever()


def run(args):
    from myddns.dns import index as dns_index

    # compatible with older config files
    conf, _ = _config.get_config_cached()
    conf.compatible_config()
    init_log_lang(conf.lang)

    if not args.noweb:
        def _web():
            try:
                _run_web_server(args.l)
            except Exception as e:  # noqa: BLE001
                print(e)
                time.sleep(60)
                os._exit(1)
        threading.Thread(target=_web, daemon=True).start()

    # backup DNS
    net_resolver.init_backup_dns(args.dns, conf.lang)

    # wait for network
    net_resolver.wait_internet(dns_index.ADDRESSES)

    # timer loop
    dns_index.run_timer(args.f)


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.v:
        print(version)
        return
    if args.u:
        from myddns.util.update import self_update
        self_update(version)
        return

    if args.d and os.environ.get("MYDDNS_DAEMON") != "1":
        try:
            _run_as_daemon()
        except Exception as e:  # noqa: BLE001
            print(f"Daemonize failed: {e}")
            sys.exit(1)
        return

    # android (Termux) timezone fix
    if is_termux():
        from myddns.util.android_time import fix_timezone
        fix_timezone()

    # validate listen address
    try:
        _parse_listen(args.l)
    except ValueError as e:
        print(f"Parse listen address failed! Exception: {e}")
        sys.exit(1)

    # version env
    os.environ[web_basic.VERSION_ENV] = version

    # config file path
    if args.c != "":
        os.environ[CONFIG_FILE_PATH_ENV] = os.path.abspath(args.c)

    # reset password
    if args.resetPassword != "":
        conf, err = _config.get_config_cached()
        if err is None:
            conf.reset_password(args.resetPassword)
        else:
            log("msg.config_file_missing", args.c)
        return

    if args.skipVerify:
        set_insecure_skip_verify()
    if args.dns != "":
        net_resolver.set_dns(args.dns)
    os.environ[IPCACHE_TIMES_ENV] = str(args.cacheTimes)

    svc_args = ["-l", args.l, "-f", str(args.f), "-cacheTimes", str(args.cacheTimes), "-c", args.c]
    if args.noweb:
        svc_args.append("-noweb")
    if args.skipVerify:
        svc_args.append("-skipVerify")
    if args.dns != "":
        svc_args += ["-dns", args.dns]

    if args.s == "install":
        service.install(svc_args)
    elif args.s == "uninstall":
        service.uninstall()
    elif args.s == "restart":
        st = service.status()
        if st == service.STATUS_RUNNING:
            if service.restart():
                log("msg.service_restarted")
        elif st == service.STATUS_STOPPED:
            if service.start():
                log("msg.service_started")
        else:
            log("msg.service_not_installed")
    else:
        if is_run_in_docker() or os.environ.get("MYDDNS_DAEMON") == "1":
            run(args)
        else:
            st = service.status()
            if st == service.STATUS_UNKNOWN:
                if service.platform_name() == "windows-service":
                    log("msg.service_install_hint")
                else:
                    log("msg.service_install_hint_sudo")
            run(args)


if __name__ == "__main__":
    if __package__ in (None, ""):
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    main()