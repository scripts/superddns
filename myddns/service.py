"""Service management (install / uninstall / restart / status).

Linux: systemd unit (fallback: SysV init script), mirroring kardianos/service.
Windows: scheduled task auto-starting at boot (Python has no built-in SCM
service host; the task provides equivalent auto-start/restart semantics).
"""

import os
import shutil
import subprocess
import sys

from myddns.util.messages import log

SERVICE_NAME = "myddns"
DESCRIPTION = ("Simple and easy to use DDNS. Automatically update domain name resolution to public IP "
               "(Support Aliyun, Tencent Cloud, Dnspod, Cloudflare, Callback, Huawei Cloud, Baidu Cloud, "
               "Porkbun, GoDaddy...)")

STATUS_UNKNOWN = 0
STATUS_RUNNING = 1
STATUS_STOPPED = 2


def _main_script() -> str:
    import myddns
    return os.path.join(os.path.dirname(os.path.abspath(myddns.__file__)), "main.py")


def _service_args(args) -> str:
    return " ".join('"%s"' % a if " " in str(a) else str(a) for a in args)


def _is_windows() -> bool:
    return sys.platform == "win32"


def _has_systemd() -> bool:
    return shutil.which("systemctl") is not None and os.path.isdir("/run/systemd/system")


def _run(cmd: list):
    """Run a command, decode output with the locale encoding (Windows GBK safe)."""
    import locale
    r = subprocess.run(cmd, capture_output=True)
    enc = locale.getpreferredencoding(False) or "utf-8"
    return (r.returncode,
            (r.stdout or b"").decode(enc, "replace"),
            (r.stderr or b"").decode(enc, "replace"))


def platform_name() -> str:
    if _is_windows():
        return "windows-service"
    if _has_systemd():
        return "linux-systemd"
    return "unix-systemv"


# -- status ------------------------------------------------------------------

def status() -> int:
    try:
        if _is_windows():
            rc, out, _ = _run(["schtasks", "/query", "/tn", SERVICE_NAME])
            if rc != 0:
                return STATUS_UNKNOWN
            out = out.lower()
            if "running" in out or "msg.service_running" in out:
                return STATUS_RUNNING
            return STATUS_STOPPED
        if _has_systemd():
            unit = SERVICE_NAME + ".service"
            rc, _, _ = _run(["systemctl", "cat", unit])
            if rc != 0:
                return STATUS_UNKNOWN
            rc, out, _ = _run(["systemctl", "is-active", unit])
            return STATUS_RUNNING if out.strip() == "active" else STATUS_STOPPED
        if os.path.exists(f"/etc/init.d/{SERVICE_NAME}"):
            r = subprocess.run([f"/etc/init.d/{SERVICE_NAME}", "status"], capture_output=True)
            return STATUS_RUNNING if r.returncode == 0 else STATUS_STOPPED
        return STATUS_UNKNOWN
    except Exception:  # noqa: BLE001
        return STATUS_UNKNOWN


# -- install -----------------------------------------------------------------

def install(args: list) -> bool:
    st = status()
    if st != STATUS_UNKNOWN:
        log("msg.service_already_installed")
        return True
    try:
        if _is_windows():
            cmd = _service_args([sys.executable, _main_script()] + list(args))
            rc, out, errout = _run(
                ["schtasks", "/create", "/tn", SERVICE_NAME, "/tr", cmd,
                 "/sc", "onstart", "/ru", "SYSTEM", "/f"])
            if rc != 0:
                raise RuntimeError((errout or out).strip())
            _run(["schtasks", "/run", "/tn", SERVICE_NAME])
        elif _has_systemd():
            unit_path = f"/etc/systemd/system/{SERVICE_NAME}.service"
            exec_start = _service_args([sys.executable, _main_script()] + list(args))
            unit = (
                "[Unit]\n"
                f"Description={DESCRIPTION}\n"
                "Requires=network.target\n"
                "After=network-online.target\n\n"
                "[Service]\n"
                "Type=simple\n"
                f"ExecStart={exec_start}\n"
                "Restart=always\n\n"
                "[Install]\n"
                "WantedBy=multi-user.target\n"
            )
            with open(unit_path, "w", encoding="utf-8") as f:
                f.write(unit)
            subprocess.run(["systemctl", "daemon-reload"], check=True, capture_output=True)
            subprocess.run(["systemctl", "enable", SERVICE_NAME], check=True, capture_output=True)
            subprocess.run(["systemctl", "start", SERVICE_NAME], check=True, capture_output=True)
        else:
            _install_sysv(args)
        log("msg.service_installed")
        return True
    except Exception as e:  # noqa: BLE001
        log("msg.service_install_failed", e)
        return False


def _install_sysv(args: list):
    cmd = _service_args([sys.executable, _main_script()] + list(args))
    script = SYSV_SCRIPT.replace("{{.Description}}", DESCRIPTION).replace("{{CMD}}", cmd)
    path = f"/etc/init.d/{SERVICE_NAME}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(script)
    os.chmod(path, 0o755)
    subprocess.run([path, "enable"], capture_output=True)
    subprocess.run([path, "start"], capture_output=True)


# -- uninstall ---------------------------------------------------------------

def uninstall():
    stop()
    try:
        if _is_windows():
            rc, out, errout = _run(["schtasks", "/delete", "/tn", SERVICE_NAME, "/f"])
            if rc != 0:
                raise RuntimeError((errout or out).strip())
        elif _has_systemd():
            subprocess.run(["systemctl", "disable", SERVICE_NAME], capture_output=True)
            unit_path = f"/etc/systemd/system/{SERVICE_NAME}.service"
            if os.path.exists(unit_path):
                os.remove(unit_path)
            subprocess.run(["systemctl", "daemon-reload"], capture_output=True)
        else:
            path = f"/etc/init.d/{SERVICE_NAME}"
            if os.path.exists(path):
                subprocess.run([path, "stop"], capture_output=True)
                os.remove(path)
        log("msg.service_uninstalled")
    except Exception as e:  # noqa: BLE001
        log("msg.service_uninstall_failed", e)


# -- start / stop / restart ----------------------------------------------------

def start() -> bool:
    try:
        if _is_windows():
            rc, _, _ = _run(["schtasks", "/run", "/tn", SERVICE_NAME])
            return rc == 0
        if _has_systemd():
            r = subprocess.run(["systemctl", "start", SERVICE_NAME], capture_output=True)
            return r.returncode == 0
        r = subprocess.run([f"/etc/init.d/{SERVICE_NAME}", "start"], capture_output=True)
        return r.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def stop() -> bool:
    try:
        if _is_windows():
            r = subprocess.run(["schtasks", "/end", "/tn", SERVICE_NAME], capture_output=True)
            return r.returncode == 0
        if _has_systemd():
            r = subprocess.run(["systemctl", "stop", SERVICE_NAME], capture_output=True)
            return r.returncode == 0
        r = subprocess.run([f"/etc/init.d/{SERVICE_NAME}", "stop"], capture_output=True)
        return r.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def restart() -> bool:
    if _has_systemd() and not _is_windows():
        r = subprocess.run(["systemctl", "restart", SERVICE_NAME], capture_output=True)
        return r.returncode == 0
    stop()
    return start()


SYSV_SCRIPT = """#!/bin/sh
DESCRIPTION="{{.Description}}"
cmd="{{CMD}}"
name="myddns"
pid_file="/var/run/$name.pid"
stdout_log="/var/log/$name.log"
stderr_log="/var/log/$name.err"
get_pid() {
    cat "$pid_file"
}
is_running() {
    [ -f "$pid_file" ] && cat /proc/$(get_pid)/stat > /dev/null 2>&1
}
start() {
    if is_running; then
        echo "Already started"
    else
        echo "Starting $name"
        $cmd >> "$stdout_log" 2>> "$stderr_log" &
        echo $! > "$pid_file"
        if ! is_running; then
            echo "Unable to start, see $stdout_log and $stderr_log"
            exit 1
        fi
    fi
}
stop() {
    if is_running; then
        echo -n "Stopping $name.."
        kill $(get_pid)
        for i in $(seq 1 10)
        do
            if ! is_running; then
                break
            fi
            echo -n "."
            sleep 1
        done
        echo
        if is_running; then
            echo "Not stopped; may still be shutting down or shutdown may have failed"
            exit 1
        else
            echo "Stopped"
            if [ -f "$pid_file" ]; then
                rm "$pid_file"
            fi
        fi
    else
        echo "Not running"
    fi
}
case "$1" in
    start) start ;;
    stop) stop ;;
    restart) stop; start ;;
    status)
        if is_running; then echo "Running"; exit 0; else echo "Stopped"; exit 1; fi ;;
    enable)
        if command -v update-rc.d >/dev/null 2>&1; then update-rc.d $name defaults; fi ;;
    *) echo "Usage: $0 {start|stop|restart|status|enable}"; exit 1 ;;
esac
"""