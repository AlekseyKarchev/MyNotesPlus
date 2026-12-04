# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import io

from flask import request, send_file

from .exporter import MODES, NothingToExport
from .http import fail
from .validation import is_id, json_object
from .workspace_api import WorkspaceApi


class ExportApi(WorkspaceApi):
    """/api/export (folders -> PDF files, or a zip of them) and /api/notes/<id>/pdf (one note)."""

    MAX_FOLDERS = 5000

    def register(self, add):
        add("/api/export", view_func=self.export, methods=["POST"], endpoint="export")
        add("/api/notes/<int:note_id>/pdf", view_func=self.note_pdf, endpoint="note_pdf")

    @staticmethod
    def _download(result):
        return send_file(io.BytesIO(result.data), mimetype=result.mimetype, as_attachment=True, download_name=result.filename)

    def export(self):
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        folder_ids = body.get("folder_ids")
        if not isinstance(folder_ids, list) or not folder_ids or len(folder_ids) > self.MAX_FOLDERS:
            return fail("Choose at least one folder")
        if not all(is_id(item) for item in folder_ids):
            return fail("Choose valid folders")
        mode = body.get("mode", "per_folder")
        if mode not in MODES:
            return fail("Mode must be one of: " + ", ".join(MODES))
        pictures = body.get("pictures", True)
        if not isinstance(pictures, bool):
            return fail("pictures must be true or false")
        if any(self.types.get(item) is None for item in folder_ids):
            return fail("Folder not found", 404)
        try:
            return self._download(self.exporter.export_folders(folder_ids, mode, pictures))
        except NothingToExport as problem:
            return fail(str(problem))

    def note_pdf(self, note_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        pictures = request.args.get("pictures", "1") != "0"
        return self._download(self.exporter.export_note(note_id, pictures))
