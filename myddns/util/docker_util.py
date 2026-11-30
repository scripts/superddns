"""docker_util utilities."""

import os

DOCKER_ENV_FILE = "/.dockerenv"


def is_run_in_docker() -> bool:
    return os.path.exists(DOCKER_ENV_FILE)