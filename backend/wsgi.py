# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Entry point for hosting on the internet (alwaysdata: site type "Python WSGI", application path = this file).

The settings below are what a public site needs; you do not have to type them anywhere else.
Your notes live in ~/mynotesplus-data (outside the program folder, so an update never touches them).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MYNOTES_DATA_DIR", os.path.expanduser("~/mynotesplus-data"))
os.environ.setdefault("MYNOTES_REQUIRE_LOGIN", "1")      # refuse to start while there is no administrator
os.environ.setdefault("MYNOTES_HTTPS", "1")              # the site is https
os.environ.setdefault("MYNOTES_PROXY", "1")              # the host's proxy sends the real address
os.environ.setdefault("MYNOTES_OCR", "off")              # OCR needs too much memory as well
os.environ.setdefault("MYNOTES_SPEECH", "off")           # the free plan has too little memory for Whisper: only YouTube subtitles

from mynotes.notes_app import NotesApp  # noqa: E402  (after the settings above)

application = NotesApp().web
