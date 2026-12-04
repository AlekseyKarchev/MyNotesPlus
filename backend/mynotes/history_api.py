# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import jsonify

from .http import fail
from .validation import is_id
from .workspace_api import WorkspaceApi


class HistoryApi(WorkspaceApi):
    """The trash (deleted notes can be restored for 30 days) and the history of changes of a note."""

    def register(self, add):
        add("/api/trash", view_func=self.trash, endpoint="trash_list")
        add("/api/trash", view_func=self.empty, methods=["DELETE"], endpoint="trash_empty")
        add("/api/trash/<int:note_id>", view_func=self.forever, methods=["DELETE"], endpoint="trash_forever")
        add("/api/notes/<int:note_id>/restore", view_func=self.restore, methods=["POST"], endpoint="trash_restore")
        add("/api/notes/<int:note_id>/versions", view_func=self.versions, endpoint="versions_list")
        add("/api/notes/<int:note_id>/versions/<int:version_id>/restore", view_func=self.restore_version, methods=["POST"], endpoint="versions_restore")

    def _clean_old(self):
        """Notes that stayed in the trash longer than 30 days go for good, with their pictures."""
        self.pictures.delete(self.notes.purge(self.notes.expired_in_trash()))

    def trash(self):
        self._clean_old()
        return jsonify({"notes": self.notes.trashed(), "days": self.notes.TRASH_DAYS})

    def restore(self, note_id):
        if not self.notes.in_trash(note_id):
            return fail("Note not found in the trash", 404)
        if self.types.get(self.notes_folder(note_id)) is None:
            return fail("The folder of this note is gone", 409)
        self.notes.restore(note_id)
        return jsonify({"ok": True, "note": self.notes.get(note_id)})

    def notes_folder(self, note_id):
        rows = self.notes.db.rows("SELECT type_id FROM notes WHERE id = ?", (note_id,))
        return rows[0]["type_id"] if rows else None

    def forever(self, note_id):
        if not self.notes.in_trash(note_id):
            return fail("Note not found in the trash", 404)
        self.pictures.delete(self.notes.purge([note_id]))
        return jsonify({"ok": True})

    def empty(self):
        self.pictures.delete(self.notes.purge([n["id"] for n in self.notes.trashed()]))
        return jsonify({"ok": True})

    def versions(self, note_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        return jsonify({"versions": self.notes.versions(note_id)})

    def restore_version(self, note_id, version_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        if not is_id(version_id) or not self.notes.restore_version(note_id, version_id):
            return fail("Version not found", 404)
        return jsonify({"ok": True, "note": self.notes.get(note_id)})
