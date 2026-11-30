"""Flask app wiring — mirrors runWebServer() route table in main."""

import os

from flask import Flask, send_from_directory

from myddns.web.auth import auth, auth_assert
from myddns.web.login import login, login_func, logout
from myddns.web.misc import (audit_logs, change_password, clear_audit_log, clear_log,
                             clear_update_log, dashboard, logs, set_lang, stats_json,
                             update_logs, webhook_test)
from myddns.web.probe import probe_ip
from myddns.web.save import save
from myddns.web.writing import writing

_PKG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app() -> Flask:
    app = Flask(__name__, static_folder=None)

    @app.after_request
    def _security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        return resp

    @app.route("/static/<path:filename>")
    @auth_assert
    def static_files(filename):
        return send_from_directory(os.path.join(_PKG_ROOT, "static"), filename)

    @app.route("/favicon.ico")
    @auth_assert
    def favicon():
        return send_from_directory(_PKG_ROOT, "favicon.ico")

    app.add_url_rule("/login", "login", auth_assert(login), methods=["GET", "POST"])
    app.add_url_rule("/loginFunc", "login_func", auth_assert(login_func), methods=["GET", "POST"])

    app.add_url_rule("/save", "save", auth(save), methods=["GET", "POST"])
    app.add_url_rule("/setLang", "set_lang", auth(set_lang), methods=["GET", "POST"])
    app.add_url_rule("/changePassword", "change_password", auth(change_password),
                     methods=["GET", "POST"])
    app.add_url_rule("/logs", "logs", auth(logs), methods=["GET", "POST"])
    app.add_url_rule("/clearLog", "clear_log", auth(clear_log), methods=["GET", "POST"])
    app.add_url_rule("/webhookTest", "webhook_test", auth(webhook_test), methods=["GET", "POST"])
    app.add_url_rule("/probeIp", "probe_ip", auth(probe_ip), methods=["GET", "POST"])
    app.add_url_rule("/logout", "logout", auth(logout), methods=["GET", "POST"])

    # dashboard & statistics (extension)
    app.add_url_rule("/dashboard", "dashboard", auth(dashboard))
    app.add_url_rule("/stats", "stats", auth(stats_json))
    app.add_url_rule("/updateLogs", "update_logs", auth(update_logs))
    app.add_url_rule("/clearUpdateLog", "clear_update_log", auth(clear_update_log),
                     methods=["GET", "POST"])
    app.add_url_rule("/auditLogs", "audit_logs", auth(audit_logs))
    app.add_url_rule("/clearAuditLog", "clear_audit_log", auth(clear_audit_log),
                     methods=["GET", "POST"])

    # Go http.HandleFunc("/") matches every unmatched path
    app.add_url_rule("/", "writing", auth(writing))
    app.add_url_rule("/<path:_any>", "writing_any", auth(writing))

    return app