"""copy_url_params utilities."""

from myddns.util.aliyun_signer import UrlValues


def copy_url_params(src: UrlValues, dest: UrlValues, keys=None):
    if not keys:
        for key in src.keys():
            dest.set(key, src.get(key))
    else:
        for key in keys:
            val = src.get(key)
            if val != "":
                dest.set(key, val)