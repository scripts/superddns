"""Detached process start for Windows and Unix."""

import os
import subprocess
import sys


def start_detached_process(exe: str, args: list, null_file: str = os.devnull):
    """Start a process detached from console/terminal. Returns Popen."""
    env = dict(os.environ)
    env["MYDDNS_DAEMON"] = "1"
    devnull = open(null_file, "rb+")
    if sys.platform == "win32":
        DETACHED_PROCESS = 0x00000008
        CREATE_NEW_PROCESS_GROUP = 0x00000200
        CREATE_NO_WINDOW = 0x08000000
        proc = subprocess.Popen(
            [exe] + list(args)[1:] if args and args[0] == exe else [exe] + list(args),
            stdin=devnull,
            stdout=devnull,
            stderr=devnull,
            env=env,
            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW,
            close_fds=True,
        )
    else:
        proc = subprocess.Popen(
            [exe] + list(args),
            stdin=devnull,
            stdout=devnull,
            stderr=devnull,
            env=env,
            start_new_session=True,
            close_fds=True,
        )
    return proc