# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import jsonify, request

from .comment_cleaner import CommentCleaner
from .http import fail
from .link_cleaner import LinkCleaner
from .validation import is_id, json_object
from .note_repository import NoteRepository
from .tag_cleaner import TagCleaner
from .workspace_api import WorkspaceApi


class NotesApi(WorkspaceApi):
    """/api/data and /api/notes (notes use multipart/form-data because of pictures)."""

    BAD_PICTURE = "Only JPG, PNG, GIF or WebP pictures are allowed (HEIC is not supported)"

    def register(self, add):
        add("/api/data", view_func=self.get_data, endpoint="data_get")
        add("/api/notes", view_func=self.create, methods=["POST"], endpoint="note_create")
        add("/api/notes/<int:note_id>", view_func=self.change, methods=["PUT"], endpoint="note_change")
        add("/api/notes/<int:note_id>", view_func=self.patch, methods=["PATCH"], endpoint="note_patch")
        add("/api/notes/<int:note_id>", view_func=self.remove, methods=["DELETE"], endpoint="note_remove")
        add("/api/notes/<int:note_id>/copy", view_func=self.copy, methods=["POST"], endpoint="note_copy")

    def get_data(self):
        return jsonify({"types": self.types.all(), "notes": self.notes.all(), "tags": self.notes.tag_counts(), "trash_count": len(self.notes.trashed())})

    # ---- helpers ---------------------------------------------------------
    def _read_form(self):
        """Return (fields, None) when the form is fine, or (None, error_response)."""
        title = request.form.get("title", "").strip()
        type_id = request.form.get("type_id", type=int)
        if not is_id(type_id):
            type_id = None
        link = LinkCleaner.clean(request.form.get("link", ""))
        comment = CommentCleaner.clean(request.form.get("comment", ""))
        if not title:
            return None, fail("Enter a title")
        if self.types.get(type_id) is None:
            return None, fail("Choose a folder")
        if link is None:
            return None, fail("Link must be a web address (http or https)")
        files = [f for f in request.files.getlist("pictures") if f and f.filename]
        if any(self.pictures.detect_extension(f) is None for f in files):
            return None, fail(self.BAD_PICTURE)
        return (title, type_id, link, comment), None

    def _save_new_pictures(self, note_id):
        for uploaded in request.files.getlist("pictures"):
            if uploaded and uploaded.filename:
                self.notes.add_picture(note_id, self.pictures.save(uploaded))

    # ---- routes ----------------------------------------------------------
    def create(self):
        fields, error = self._read_form()
        if error:
            return error
        note_id = self.notes.add(*fields)
        self.notes.set_tags(note_id, TagCleaner.clean(request.form.get("tags", "")))
        self._save_new_pictures(note_id)
        return jsonify({"id": note_id}), 201

    def change(self, note_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        fields, error = self._read_form()
        if error:
            return error
        self.notes.update(note_id, *fields)
        if "tags" in request.form:
            self.notes.set_tags(note_id, TagCleaner.clean(request.form.get("tags", "")))
        remove = [int(x) for x in request.form.get("remove", "").split(",") if x.strip().isdigit() and is_id(int(x))]
        self.pictures.delete(self.notes.remove_pictures(note_id, remove))
        self._save_new_pictures(note_id)
        return jsonify({"ok": True})

    def patch(self, note_id):
        """Change only the fields that are sent (JSON): title, type_id, link, comment, favorite, pinned, tags."""
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        body = json_object()
        if not body:
            return fail("Nothing to change")
        if set(body) - set(NoteRepository.COLUMNS) - {"tags"}:
            return fail("Unknown field")
        for name in ("title", "link", "comment"):
            if name in body and body[name] is not None and not isinstance(body[name], str):
                return fail(f"{name.capitalize()} must be text")
        fields = {}
        if "title" in body:
            fields["title"] = (body["title"] or "").strip()
            if not fields["title"]:
                return fail("Enter a title")
        if "type_id" in body:
            if not is_id(body["type_id"]) or self.types.get(body["type_id"]) is None:
                return fail("Choose a folder")
            fields["type_id"] = body["type_id"]
        if "link" in body:
            fields["link"] = LinkCleaner.clean(body["link"] or "")
            if fields["link"] is None:
                return fail("Link must be a web address (http or https)")
        if "comment" in body:
            fields["comment"] = CommentCleaner.clean(body["comment"] or "")
        if "favorite" in body:
            if not isinstance(body["favorite"], bool):
                return fail("Favorite must be true or false")
            fields["favorite"] = 1 if body["favorite"] else 0
        if "pinned" in body:
            if not isinstance(body["pinned"], bool):
                return fail("Pinned must be true or false")
            fields["pinned"] = 1 if body["pinned"] else 0
        self.notes.update_fields(note_id, fields)
        if "tags" in body:
            if not isinstance(body["tags"], (list, str)):
                return fail("Tags must be a list of words")
            self.notes.set_tags(note_id, TagCleaner.clean(body["tags"]))
        return jsonify({"ok": True, "note": self.notes.get(note_id)})

    def copy(self, note_id):
        """Copy a note (with its pictures) into the folder type_id."""
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        type_id = body.get("type_id")
        if not is_id(type_id) or self.types.get(type_id) is None:
            return fail("Choose a folder")
        return jsonify({"id": self.duplicator.copy_note(note_id, type_id)}), 201

    def remove(self, note_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        self.notes.delete(note_id)                       # into the trash: pictures stay until it is emptied
        return jsonify({"ok": True})
