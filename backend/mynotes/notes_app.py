# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import datetime
import ipaddress
import socket
import subprocess

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .appointments_api import AppointmentsApi
from .auth_api import AuthApi
from .config import Config
from .database import Database
from .export_api import ExportApi
from .history_api import HistoryApi
from .http import fail
from .login_throttle import LoginThrottle
from .mailer import Mailer
from .notes_api import NotesApi
from .picture_store import PictureStore
from .reminder_worker import ReminderWorker
from .secret_key import load_secret_key
from .site_routes import SiteRoutes
from .tls_certificate import TlsCertificate
from .templates_api import TemplatesApi
from .transcriber import Transcriber
from .transcript_worker import TranscriptWorker
from .transcripts_api import TranscriptsApi
from .type_repository import TypeRepository
from .types_api import TypesApi
from .user_repository import UserRepository
from .users_api import UsersApi
from .workspace import Workspaces


class NotesApp:
    """Builds the pieces and plugs them into one Flask app."""

    def __init__(self, config=Config):
        self.config = config
        db = Database(config.DB_FILE)
        users = UserRepository(db)
        pictures = PictureStore(config.UPLOAD_DIR)
        workspaces = Workspaces(db, pictures, config)
        if users.count() == 0:
            TypeRepository(db, None).add_defaults_if_empty()      # no accounts yet: the single-user mode keeps its starter folders
        if config.REQUIRE_LOGIN and not users.has_admin():
            raise RuntimeError("There is no administrator yet. Run  python manage_users.py create-admin NAME  "
                               "first (see docs/ALWAYSDATA-GUIDE.md).")

        self.web = Flask(__name__, static_folder=None)
        self.web.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_BYTES
        self.web.secret_key = config.SECRET or load_secret_key(config.SECRET_FILE)
        self.web.config.update(
            SESSION_COOKIE_NAME="mynotes_session",
            SESSION_COOKIE_HTTPONLY=True,
            SESSION_COOKIE_SAMESITE="Lax",          # a page of another site cannot make the browser send the login cookie
            SESSION_COOKIE_SECURE=config.HTTPS,
            PERMANENT_SESSION_LIFETIME=datetime.timedelta(days=config.SESSION_DAYS),
        )
        if config.BEHIND_PROXY:                      # the host's proxy tells us the real address and https
            self.web.wsgi_app = ProxyFix(self.web.wsgi_app, x_for=1, x_proto=1)
        add = self.web.add_url_rule
        auth = AuthApi(self.web, users,
                       LoginThrottle(config.LOGIN_MAX_FAILURES, config.LOGIN_LOCK_SECONDS),
                       LoginThrottle(config.LOGIN_IP_MAX_FAILURES, config.LOGIN_LOCK_SECONDS),
                       config.FRONTEND_DIR)
        auth.install()
        auth.register(add)
        UsersApi(users, workspaces).register(add)
        TypesApi(workspaces, config.DEFAULT_COLOR, config.MAX_FOLDER_DEPTH).register(add)
        NotesApi(workspaces).register(add)
        HistoryApi(workspaces).register(add)
        TemplatesApi(workspaces).register(add)
        ExportApi(workspaces).register(add)
        self.worker = TranscriptWorker(db, Transcriber(config))
        TranscriptsApi(workspaces, self.worker).register(add)
        self.worker.start()
        mailer = Mailer(config)
        AppointmentsApi(workspaces, mailer).register(add)
        self.reminders = ReminderWorker(db, mailer)
        self.reminders.start()
        SiteRoutes(workspaces, config.FRONTEND_DIR, config.UPLOAD_DIR, config.SPEC_FILE).register(add)
        self._add_headers()
        self._add_error_handlers()

    CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
           "connect-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
           "frame-ancestors 'none'")

    def _add_headers(self):
        @self.web.after_request
        def protect(response):
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "no-referrer")
            response.headers.setdefault("Content-Security-Policy", self.CSP)
            return response

    def _add_error_handlers(self):
        @self.web.errorhandler(400)
        def bad_request(_):
            return fail("Bad request", 400)

        @self.web.errorhandler(405)
        def wrong_method(_):
            return fail("Method not allowed", 405)

        @self.web.errorhandler(404)
        def not_found(_):
            return fail("Not found", 404)

        @self.web.errorhandler(413)
        def too_big(_):
            return fail("Files are too big", 413)

        @self.web.errorhandler(500)
        def broken(_):
            return fail("Server error", 500)

    @staticmethod
    def local_address():
        """The computer's address on your Wi-Fi / cable, so the phone can open it.

        A VPN (for example a company VPN) can take over the "default route", so the usual trick below would give
        the VPN address that a phone can never reach. On a Mac we therefore ask the Wi-Fi / Ethernet cards first.
        """
        for card in ("en0", "en1", "en2"):
            try:
                found = subprocess.run(["ipconfig", "getifaddr", card], capture_output=True, text=True, timeout=2).stdout.strip()
                if ipaddress.ip_address(found).is_private:
                    return found
            except (OSError, ValueError, subprocess.SubprocessError):
                continue
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("10.255.255.255", 1))  # sends nothing, just picks the network card
            return probe.getsockname()[0]
        except OSError:
            return "127.0.0.1"
        finally:
            probe.close()

    def run(self):
        port, host = self.config.PORT, self.config.HOST
        lan = self.local_address()
        ssl_context, scheme = None, "http"
        if self.config.LOCAL_TLS:
            ssl_context = TlsCertificate(self.config.TLS_DIR).ensure(["127.0.0.1", lan])
            scheme = "https"
            self.web.config["SESSION_COOKIE_SECURE"] = True            # the login cookie is only sent over https
        print("\nMyNotesPlus is running.")
        print(f"  On this computer:  {scheme}://localhost:{port}")
        if host in ("127.0.0.1", "localhost"):
            print("  Only this computer can open it (HOST=127.0.0.1). Use Tailscale Serve to reach it from your phone.")
        else:
            print(f"  On your phone:     {scheme}://{lan}:{port}   (same Wi-Fi)")
        if ssl_context:
            print("  The browser warns about the certificate until you trust it: see docs/HTTPS.md")
        print(f"  API contract:      {scheme}://localhost:{port}/api/openapi.yaml\n")
        self.web.run(host=host, port=port, ssl_context=ssl_context)
