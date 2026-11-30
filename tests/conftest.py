import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture()
def isolated_config(tmp_path, monkeypatch):
    """Fresh config file + reset caches for each test."""
    from myddns.config import config as cfg
    from myddns.util import stats
    from myddns.web import basic
    from myddns.web import login as web_login

    monkeypatch.setenv("DDNS_CONFIG_FILE_PATH", str(tmp_path / "config.yaml"))
    cfg._cache_config = None
    cfg._cache_err = None
    stats._store = None
    basic.cookie_in_system = {"value": "", "expires": 0.0}
    basic.start_time = __import__("time").time()
    web_login._failed_times = 0
    yield
    cfg._cache_config = None
    cfg._cache_err = None
    stats._store = None