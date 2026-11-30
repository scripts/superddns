"""andriod_time utilities (timezone fix on Android)."""

import os
import subprocess
import sys
import time


def fix_timezone():
    if sys.platform != "linux":
        return
    try:
        out = subprocess.run(
            ["/system/bin/getprop", "persist.sys.timezone"],
            capture_output=True, timeout=5,
        )
        tz = out.stdout.decode("utf-8", "replace").strip()
        if out.returncode == 0 and tz:
            os.environ["TZ"] = tz
            time.tzset()
    except (OSError, subprocess.SubprocessError):
        return