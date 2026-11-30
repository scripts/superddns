"""Minimal renderer for the Go html/template constructs used in
login.html / writing.html (range / if-else / field substitution)."""

import html
import json
import re

_RANGE_RE = re.compile(r"\{\{range \.(\w+)\}\}(.*?)\{\{end\}\}", re.S)
_IF_ELSE_RE = re.compile(
    r"\{\{-?\s*if\s+(len\s+)?\.(\w+)\s*-?\}\}(.*?)\{\{else\}\}(.*?)\{\{-?\s*end\s*-?\}\}", re.S)
_IF_RE = re.compile(r"\{\{-?\s*if\s+(len\s+)?\.(\w+)\s*-?\}\}(.*?)\{\{-?\s*end\s*-?\}\}", re.S)
_FIELD_RE = re.compile(r"\{\{\.(\w+)\}\}")


def _go_slice_str(v) -> str:
    if isinstance(v, (list, tuple)):
        return "[" + " ".join(str(x) for x in v) + "]"
    return str(v)


def _js_escape_in_dquote(s: str) -> str:
    """Escape for embedding inside a double-quoted JS string (Go template.JS
    in string context escapes quotes/backslashes and HTML-sensitive chars)."""
    out = json.dumps(s, ensure_ascii=False)[1:-1]
    return out.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render(tmpl: str, ctx: dict, js_fields=()) -> str:
    def range_sub(m):
        key, body = m.group(1), m.group(2)
        items = ctx.get(key) or []
        out = []
        for item in items:
            def item_sub(mm):
                return html.escape(_go_slice_str(item.get(mm.group(1).lower(), "")), quote=True)
            out.append(_FIELD_RE.sub(item_sub, body))
        return "".join(out)

    tmpl = _RANGE_RE.sub(range_sub, tmpl)

    def truthy(key, is_len):
        v = ctx.get(key)
        if is_len:
            return bool(v)
        return bool(v)

    def if_else_sub(m):
        is_len, key = m.group(1), m.group(2)
        return m.group(3) if truthy(key, is_len) else m.group(4)

    tmpl = _IF_ELSE_RE.sub(if_else_sub, tmpl)

    def if_sub(m):
        is_len, key = m.group(1), m.group(2)
        return m.group(3) if truthy(key, is_len) else ""

    tmpl = _IF_RE.sub(if_sub, tmpl)

    def field_sub(m):
        key = m.group(1)
        v = ctx.get(key, "")
        if key in js_fields:
            return _js_escape_in_dquote(str(v))
        return html.escape(_go_slice_str(v), quote=True)

    return _FIELD_RE.sub(field_sub, tmpl)