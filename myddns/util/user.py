"""user utilities: config file path resolution."""

import os

CONFIG_FILE_PATH_ENV = "DDNS_CONFIG_FILE_PATH"


def get_config_file_path() -> str:
    p = os.environ.get(CONFIG_FILE_PATH_ENV, "")
    if p:
        return p
    return get_config_file_path_default()


def get_config_file_path_default() -> str:
    home = os.path.expanduser("~")
    if not home or home == "~":
        return "../.myddns_config.yaml"
    return os.path.join(home, ".myddns_config.yaml")