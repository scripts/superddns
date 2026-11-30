"""Self-update from GitHub releases.

The release repository is configured via the MYDDNS_UPDATE_REPO environment
variable ("owner/repo"). When unset, self-update is disabled. Detection,
download, decompress and apply logic is platform-aware.
"""

import gzip
import io
import os
import platform
import subprocess
import sys
import tarfile
import zipfile

from myddns.util import semver
from myddns.util.http_client_util import create_http_client, get_http_response
from myddns.util.messages import log, log_str

ERR_CANNOT_DECOMPRESS = "failed to decompress"
ERR_EXECUTABLE_NOT_FOUND = "executable not found"


def _goos() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "darwin"
    return sys.platform  # linux, etc.


def _goarch() -> str:
    m = platform.machine().lower()
    return {
        "x86_64": "amd64", "amd64": "amd64",
        "aarch64": "arm64", "arm64": "arm64",
        "armv7l": "arm", "armv6l": "arm", "armv5tel": "arm",
        "i386": "386", "i686": "386", "x86": "386",
        "riscv64": "riscv64",
    }.get(m, m)


def _generate_additional_arch() -> list:
    arch = _goarch()
    if arch == "arm":
        # Go runtime.goarm is not observable from Python; assume armv7..armv5
        return ["armv7", "armv6", "armv5"]
    if arch == "amd64":
        return ["x86_64"]
    if arch == "riscv64":
        return ["riscv64"]
    return []


def _get_suffixes(arch: str) -> list:
    return [f"{_goos()}_{arch}{ext}" for ext in (".zip", ".tar.gz")]


def _get_latest(repo: str):
    u = f"https://api.github.com/repos/{repo}/releases/latest"
    client = create_http_client()
    try:
        resp = client.get(u)
        err = None
    except Exception as e:  # noqa: BLE001
        resp, err = None, e
    result, err = get_http_response(resp, err)
    if err is not None:
        log("msg.exception", err)
        return None, err
    result = result or {}
    assets = [{"name": a.get("name", ""), "url": a.get("browser_download_url", "")}
              for a in result.get("assets") or []]
    return {"tag_name": result.get("tag_name", ""), "assets": assets}, None


def _asset_match_suffixes(name: str, suffixes: list) -> bool:
    return any(name.endswith(s) for s in suffixes)


def _find_asset_from_release(rel, suffixes):
    if rel is None:
        print("There is no source release information")
        return None, None, False
    try:
        ver = semver.new_version(rel["tag_name"])
    except ValueError:
        print("Cannot parse semantic version: %s" % rel["tag_name"])
        return None, None, False
    for asset in rel["assets"]:
        if _asset_match_suffixes(asset["name"], suffixes):
            return asset, ver, True
    print("Can't find suitable asset in release %s" % rel["tag_name"])
    return None, None, False


def _find_asset(rel):
    for arch in _generate_additional_arch() + [_goarch()]:
        asset, ver, found = _find_asset_from_release(rel, _get_suffixes(arch))
        if found:
            return asset, ver, True
    return None, None, False


def _detect_latest(repo: str):
    rel, err = _get_latest(repo)
    if err is not None:
        return None, False, err
    asset, ver, found = _find_asset(rel)
    if not found:
        return None, False, None
    return {"name": asset["name"], "url": asset["url"], "version": ver}, True, None


def self_update(version: str):
    """Self-update entry point."""
    try:
        v = semver.new_version(version)
    except ValueError as e:
        print(f"Cannot update because: {e}")
        return

    repo = os.environ.get("MYDDNS_UPDATE_REPO", "").strip()
    if not repo:
        print("Self-update is not configured (set MYDDNS_UPDATE_REPO=owner/repo)")
        return
    latest, found, err = _detect_latest(repo)
    if err is not None:
        print(f"Error happened when detecting latest version: {err}")
        return
    if not found:
        print(f"Cannot find any release for {_goos()}/{_goarch()}")
        return
    if v.greater_than_or_equal(latest["version"]):
        print(f"Current version ({version}) is the latest")
        return

    exe = os.path.abspath(sys.argv[0])
    if not exe:
        print("Cannot find executable path")
        return

    try:
        _to(latest["url"], latest["name"], exe)
    except Exception as e:  # noqa: BLE001
        print(f"Error happened when updating binary: {e}")
        return

    print("Success update to v%s" % latest["version"].string())


def _download_asset(url: str) -> bytes:
    client = create_http_client()
    resp = client.get(url)
    if resp.status_code >= 300:
        raise RuntimeError(f"could not download release from {url}. Response code: {resp.status_code}")
    return resp.content


def _to(asset_url: str, asset_file_name: str, cmd_path: str):
    src = _download_asset(asset_url)
    _, cmd = os.path.split(cmd_path)
    asset = _decompress_command(src, asset_file_name, cmd)
    _apply(asset, cmd_path)


def _match_executable_name(cmd: str, target: str) -> bool:
    return cmd == target or cmd + ".exe" == target


def _decompress_command(src: bytes, url: str, cmd: str) -> bytes:
    if url.endswith(".zip"):
        return _unzip(src, cmd)
    if url.endswith(".tar.gz"):
        return _untar(src, cmd)
    print("It's not a compressed file, skip decompressing")
    return src


def _unzip(src: bytes, cmd: str) -> bytes:
    try:
        z = zipfile.ZipFile(io.BytesIO(src))
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(log_str("msg.zip_decompress_failed", e)) from e
    for info in z.infolist():
        _, name = os.path.split(info.filename.replace("\\", "/"))
        if not info.is_dir() and _match_executable_name(cmd, name):
            return z.read(info)
    raise RuntimeError(log_str("msg.zip_exe_not_found", cmd))


def _untar(src: bytes, cmd: str) -> bytes:
    try:
        t = tarfile.open(fileobj=io.BytesIO(src), mode="r:gz")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(log_str("msg.tar_decompress_failed", e)) from e
    for member in t.getmembers():
        _, name = os.path.split(member.name)
        if member.isfile() and _match_executable_name(cmd, name):
            f = t.extractfile(member)
            return f.read() if f else b""
    raise RuntimeError(log_str("msg.tar_exe_not_found", cmd))


def _apply(update_bytes: bytes, target_path: str):
    update_dir = os.path.dirname(target_path)
    filename = os.path.basename(target_path)
    new_path = os.path.join(update_dir, filename + ".new")
    with open(new_path, "wb") as fp:
        fp.write(update_bytes)
    if sys.platform != "win32":
        os.chmod(new_path, 0o755)

    old_path = os.path.join(update_dir, filename + ".old")
    try:
        os.remove(old_path)
    except OSError:
        pass

    os.rename(target_path, old_path)
    try:
        os.rename(new_path, target_path)
    except OSError:
        # roll back
        try:
            os.rename(old_path, target_path)
        except OSError:
            pass
        raise

    try:
        os.remove(old_path)
    except OSError:
        if sys.platform == "win32":
            subprocess.Popen(["cmd.exe", "/c", "ping 127.0.0.1 -n 2 > NUL & del " + old_path])
            return
        raise