# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import g

from .appointment_repository import AppointmentRepository
from .duplicator import Duplicator
from .exporter import Exporter
from .note_repository import NoteRepository
from .template_repository import TemplateRepository
from .transcript_repository import TranscriptRepository
from .type_repository import TypeRepository


class Workspace:
    """Everything one user can touch: their folders, notes, copy and export tools. Nothing of other users."""

    def __init__(self, db, user_id, pictures, config):
        self.user_id = user_id
        self.types = TypeRepository(db, user_id)
        self.notes = NoteRepository(db, user_id)
        self.transcripts = TranscriptRepository(db, user_id)
        self.appointments = AppointmentRepository(db, user_id)
        self.templates = TemplateRepository(db, user_id)
        self.pictures = pictures
        self.duplicator = Duplicator(self.types, self.notes, pictures)
        self.exporter = Exporter(self.types, self.notes, config.FONT_DIR, config.UPLOAD_DIR)


class Workspaces:
    """Hands every request the workspace of the logged-in user (g.user_id, set by AuthApi)."""

    def __init__(self, db, pictures, config):
        self.db = db
        self.pictures = pictures
        self.config = config

    def for_user(self, user_id):
        return Workspace(self.db, user_id, self.pictures, self.config)

    def current(self):
        if "workspace" not in g:
            g.workspace = self.for_user(g.get("user_id"))
        return g.workspace

    def erase_user(self, users, user_id):
        """Delete an account with ALL its folders, notes and picture files. Returns how many picture files went."""
        mine = self.for_user(user_id)
        files = mine.notes.picture_files(type_ids=[folder["id"] for folder in mine.types.all()])
        users.delete(user_id)
        self.pictures.delete(files)
        return len(files)
