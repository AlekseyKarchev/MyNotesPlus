# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import jsonify, request

from .http import fail
from .validation import json_object
from .transcript_repository import TranscriptRepository
from .video_link import VideoLink
from .workspace_api import WorkspaceApi


class TranscriptsApi(WorkspaceApi):
    """Transcripts of the links in notes, and the search over them."""

    def __init__(self, workspaces, worker):
        super().__init__(workspaces)
        self.worker = worker

    @property
    def transcripts(self):
        return self.workspaces.current().transcripts

    def register(self, add):
        add("/api/transcripts", view_func=self.all, endpoint="transcripts_all")
        add("/api/notes/<int:note_id>/transcript", view_func=self.show, endpoint="transcript_show")
        add("/api/notes/<int:note_id>/transcript", view_func=self.start, methods=["POST"], endpoint="transcript_start")
        add("/api/notes/<int:note_id>/transcript", view_func=self.remove, methods=["DELETE"], endpoint="transcript_remove")
        add("/api/notes/<int:note_id>/transcript", view_func=self.write, methods=["PUT"], endpoint="transcript_write")
        add("/api/search", view_func=self.search, endpoint="transcript_search")

    def all(self):
        return jsonify({"transcripts": {str(k): v for k, v in self.transcripts.statuses().items()}})

    def show(self, note_id):
        found = self.transcripts.get(note_id) if self.notes.exists(note_id) else None
        if not found:
            return fail("No transcript", 404)
        return jsonify({key: found[key] for key in ("status", "source", "language", "error", "text", "updated")})

    def start(self, note_id):
        note = self.notes.get(note_id)
        if not note:
            return fail("Note not found", 404)
        if not note["link"]:
            return fail("Add a YouTube or Facebook link to the note first")
        if not VideoLink.platform(note["link"]):
            return fail("Only YouTube and Facebook links can be transcribed")
        current = self.transcripts.get(note_id)
        if current and current["status"] in TranscriptRepository.ACTIVE:
            return jsonify({"status": current["status"]}), 202            # already running: a second tap changes nothing
        self.transcripts.queue(note_id)
        self.worker.submit(self.workspaces.current().user_id, note_id)
        return jsonify({"status": "queued"}), 202

    MAX_TEXT = 500_000

    def write(self, note_id):
        """Save text written (or corrected) by hand: {"text": "..."}. Works for any note, with or without a link."""
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        body = json_object()
        if body is None or not isinstance(body.get("text"), str):
            return fail("Send {\"text\": \"...\"}")
        text = body["text"].strip()
        if not text:
            return fail("The text is empty. Delete the transcript instead")
        if len(text) > self.MAX_TEXT:
            return fail("The text is too long")
        current = self.transcripts.get(note_id)
        if current and current["status"] in TranscriptRepository.ACTIVE:
            return fail("The transcript is being made now. Wait until it is ready", 409)
        self.transcripts.save_manual(note_id, text)
        return jsonify({"ok": True})

    def remove(self, note_id):
        if not self.notes.exists(note_id):
            return fail("Note not found", 404)
        self.transcripts.delete(note_id)
        return jsonify({"ok": True})

    def search(self):
        query = request.args.get("q", "")[:200]
        return jsonify({"hits": self.transcripts.search(query)})
