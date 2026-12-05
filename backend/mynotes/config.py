# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""All paths and limits in one place. Override with environment variables."""
import os


def _load_env_file(path):
    """KEY=VALUE lines of data/mail.env become environment variables (real environment variables win). The file stays out of git."""
    try:
        with open(path, encoding="utf-8") as lines:
            for line in lines:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip("'\""))
    except OSError:
        pass


class Config:
    BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ROOT_DIR = os.path.dirname(BACKEND_DIR)

    DATA_DIR = os.environ.get("MYNOTES_DATA_DIR", os.path.join(ROOT_DIR, "data"))
    DB_FILE = os.path.join(DATA_DIR, "notes.db")
    UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
    _load_env_file(os.path.join(DATA_DIR, "mail.env"))      # the e-mail settings (see docs/APPOINTMENTS.md), kept out of git

    FRONTEND_DIR = os.environ.get("MYNOTES_FRONTEND_DIR", os.path.join(ROOT_DIR, "frontend"))
    FONT_DIR = os.path.join(BACKEND_DIR, "fonts")          # DejaVu Sans: Latin, Cyrillic, Hebrew (for PDF export)
    SECRET_FILE = os.path.join(DATA_DIR, "secret.key")         # signs the login cookie, made on the first start
    SPEC_FILE = os.path.join(BACKEND_DIR, "openapi.yaml")

    MAX_UPLOAD_BYTES = 60 * 1024 * 1024
    DEFAULT_COLOR = "#378ADD"
    MAX_FOLDER_DEPTH = 3          # folder / sub-folder / sub-sub-folder
    PORT = int(os.environ.get("PORT", "5443"))
    # 0.0.0.0 = reachable from the phone on the same Wi-Fi. 127.0.0.1 = only this computer (use it with Tailscale Serve)
    HOST = os.environ.get("HOST", "0.0.0.0")

    # --- hosting on the internet (see docs/ALWAYSDATA-GUIDE.md); wsgi.py switches these on ---
    REQUIRE_LOGIN = os.environ.get("MYNOTES_REQUIRE_LOGIN") == "1"         # refuse to start while there is no administrator
    LOCAL_TLS = os.environ.get("MYNOTES_LOCAL_TLS", "1") == "1"            # the app itself speaks https (a self-signed certificate in data/tls); "0" = plain http
    TLS_DIR = os.path.join(DATA_DIR, "tls")
    HTTPS = os.environ.get("MYNOTES_HTTPS") == "1"                         # the site is served over https: secure cookie
    BEHIND_PROXY = os.environ.get("MYNOTES_PROXY") == "1"                  # trust X-Forwarded-For / -Proto of the host's proxy
    SECRET = os.environ.get("MYNOTES_SECRET", "")                          # optional: the cookie key from the environment
    SESSION_DAYS = 90                                                      # stay logged in on the phone
    LOGIN_MAX_FAILURES = 5                                                 # wrong passwords for one name in a row ...
    LOGIN_IP_MAX_FAILURES = 20                                             # ... or this many from one address with any names
    LOGIN_LOCK_SECONDS = 300                                               # ... then wait this long

    # --- appointments: the reminder e-mail goes through any SMTP service (see docs/APPOINTMENTS.md) ---
    SMTP_HOST = os.environ.get("MYNOTES_SMTP_HOST", "")                    # empty = e-mail is switched off, the reminder message in the app still works
    SMTP_PORT = int(os.environ.get("MYNOTES_SMTP_PORT", "587"))
    SMTP_SECURITY = os.environ.get("MYNOTES_SMTP_SECURITY", "starttls")    # "starttls" (port 587) or "ssl" (port 465)
    SMTP_USER = os.environ.get("MYNOTES_SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("MYNOTES_SMTP_PASSWORD", "")            # never stored in the database
    SMTP_FROM = os.environ.get("MYNOTES_SMTP_FROM", "")                    # the sender address; empty = the SMTP user

    # --- transcripts of YouTube / Facebook links (see docs/TRANSCRIPTS.md) ---
    SPEECH = os.environ.get("MYNOTES_SPEECH", "local")                     # "local" = Whisper on this computer, "off" = captions only
    OCR = os.environ.get("MYNOTES_OCR", "local")                           # "local" = read the text drawn on the video, "off" = do not
    OCR_LANGS = os.environ.get("MYNOTES_OCR_LANGS", "ch")                  # rapidocr models, comma list: ch (Chinese+English), cyrillic, japan, korean, latin, arabic...
    OCR_MAX_MINUTES = int(os.environ.get("MYNOTES_OCR_MAX_MINUTES", "10")) # longer videos are not read frame by frame
    WHISPER_MODEL = os.environ.get("MYNOTES_WHISPER_MODEL", "small")       # tiny / base / small / medium: bigger = better and slower
    COOKIES_FILE = os.environ.get("MYNOTES_COOKIES", "")                   # optional cookies.txt of your Facebook / YouTube login
    TRANSCRIBE_MAX_MINUTES = int(os.environ.get("MYNOTES_TRANSCRIBE_MAX_MINUTES", "120"))   # longer videos are refused
    TRANSCRIBE_WORK_DIR = os.path.join(DATA_DIR, "transcribe-tmp")         # audio is downloaded here and deleted at once
    TRANSCRIBE_COMMENTS = int(os.environ.get("MYNOTES_TRANSCRIBE_COMMENTS", "20"))        # top comments added to the text (0 = none)
