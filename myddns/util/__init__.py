"""Utility layer ported from myddns/util."""

from myddns.util.ip_cache import IpCache, IPCACHE_TIMES_ENV, force_compare  # noqa: F401
from myddns.util.messages import log, log_str, init_log_lang  # noqa: F401
from myddns.util.string_util import write_string, to_hostname, split_lines, percent_encode  # noqa: F401
from myddns.util.user import (  # noqa: F401
    CONFIG_FILE_PATH_ENV,
    get_config_file_path,
    get_config_file_path_default,
)
from myddns.util.bcrypt_util import hash_password, password_ok, is_hashed_password  # noqa: F401
from myddns.util.token import generate_token  # noqa: F401
from myddns.util.net import is_private_network, get_request_ip_str  # noqa: F401
from myddns.util.ordinal import ordinal  # noqa: F401
from myddns.util.escape import escape  # noqa: F401
from myddns.util.docker_util import is_run_in_docker  # noqa: F401
from myddns.util.termux import is_termux  # noqa: F401