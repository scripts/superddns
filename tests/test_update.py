"""decompress tests."""

import os

import pytest

from myddns.util import update


def test_compression_not_required():
    buf = b"abc"
    out = update._decompress_command(
        buf, "https://github.com/foo/bar/releases/download/v1.2.3/foo", "foo")
    assert out == buf


@pytest.mark.parametrize("cmd,target,found", [
    ("gostuff", "gostuff", True),
    ("gostuff", "gostuff_linux_x86_64", False),
    ("gostuff", "gostuff_darwin_amd64", False),
    ("gostuff", "gostuff.exe", True),
    ("gostuff", "gostuff_windows_amd64.exe", False),
])
def test_match_executable_name(cmd, target, found):
    assert update._match_executable_name(cmd, target) == found


@pytest.mark.parametrize("ext", ["zip", "tar.gz"])
def test_error_from_reader(ext):
    with pytest.raises(RuntimeError) as ei:
        update._decompress_command(b"abc", "foo." + ext, "foo." + ext)
    assert "msg.zip_decompress_failed" not in str(ei.value)
    assert "decompress" in str(ei.value).lower() or ext in str(ei.value)


def test_apply(tmp_path):
    old_file = bytes([0xDE, 0xAD, 0xBE, 0xEF])
    new_file = bytes([0x01, 0x02, 0x03, 0x04, 0x05, 0x06])
    path = str(tmp_path / "TestApply")
    with open(path, "wb") as f:
        f.write(old_file)
    update._apply(new_file, path)
    with open(path, "rb") as f:
        assert f.read() == new_file
    assert not os.path.exists(path + ".new")
    assert not os.path.exists(path + ".old")