# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import re


class TranscriptRepository:
    """Transcripts of the links of ONE user's notes, and the full-text search over them (SQLite FTS5)."""

    ACTIVE = ("queued", "working")
    MINE = "JOIN notes n ON n.id = tr.note_id JOIN types t ON t.id = n.type_id WHERE t.user_id IS ? AND n.deleted_at IS NULL"
    MARK_ON, MARK_OFF = "\x02", "\x03"       # control characters around a found word; the page escapes the text first

    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id

    def _mine(self, note_id):
        return bool(self.db.rows("SELECT 1 FROM notes n JOIN types t ON t.id = n.type_id WHERE t.user_id IS ? AND n.id = ?",
                                 (self.user_id, note_id)))

    def statuses(self, note_ids=None):
        """{note_id: {status, source, language, error, size}} without the text (cheap, for the lists)."""
        sql = ("SELECT tr.note_id, tr.status, tr.source, tr.language, tr.error, length(tr.text) AS size "
               f"FROM transcripts tr {self.MINE}")
        args = [self.user_id]
        if note_ids is not None:
            sql += f" AND tr.note_id IN ({','.join('?' * len(note_ids))})"
            args += list(note_ids)
        return {row["note_id"]: {key: row[key] for key in ("status", "source", "language", "error", "size")}
                for row in self.db.rows(sql, tuple(args))}

    def get(self, note_id):
        rows = self.db.rows(
            "SELECT tr.note_id, tr.status, tr.source, tr.language, tr.error, tr.text, tr.updated "
            f"FROM transcripts tr {self.MINE} AND tr.note_id = ?", (self.user_id, note_id))
        return rows[0] if rows else None

    def queue(self, note_id):
        """Mark a note as waiting. Returns False when it is not this user's note."""
        if not self._mine(note_id):
            return False
        self.db.run(
            "INSERT INTO transcripts (note_id, status) VALUES (?, 'queued') "
            "ON CONFLICT(note_id) DO UPDATE SET status = 'queued', error = '', updated = CURRENT_TIMESTAMP", (note_id,))
        self.db.run("DELETE FROM transcript_index WHERE rowid = ?", (note_id,))   # an old text must not be found while a new one is made
        return True

    def start(self, note_id):
        self.db.run("UPDATE transcripts SET status = 'working', updated = CURRENT_TIMESTAMP WHERE note_id = ?", (note_id,))

    def save_text(self, note_id, text, source, language):
        if not self.db.count_changes(
                "UPDATE transcripts SET status = 'done', text = ?, source = ?, language = ?, error = '', "
                "updated = CURRENT_TIMESTAMP WHERE note_id = ?", (text, source, language, note_id)):
            return                                                               # the note or the transcript was deleted meanwhile
        self.db.run("DELETE FROM transcript_index WHERE rowid = ?", (note_id,))
        self.db.run("INSERT INTO transcript_index (rowid, text) VALUES (?, ?)", (note_id, text))

    def save_manual(self, note_id, text):
        """The user wrote or corrected the text by hand. Returns False when it is not this user's note."""
        if not self._mine(note_id):
            return False
        self.db.run(
            "INSERT INTO transcripts (note_id, status, source, text) VALUES (?, 'done', 'manual', ?) "
            "ON CONFLICT(note_id) DO UPDATE SET status = 'done', source = 'manual', text = excluded.text, error = '', "
            "updated = CURRENT_TIMESTAMP", (note_id, text))
        self.db.run("DELETE FROM transcript_index WHERE rowid = ?", (note_id,))
        self.db.run("INSERT INTO transcript_index (rowid, text) VALUES (?, ?)", (note_id, text))
        return True

    def save_error(self, note_id, message):
        self.db.run("UPDATE transcripts SET status = 'error', error = ?, text = '', updated = CURRENT_TIMESTAMP "
                    "WHERE note_id = ?", (message[:300], note_id))
        self.db.run("DELETE FROM transcript_index WHERE rowid = ?", (note_id,))

    def delete(self, note_id):
        if self._mine(note_id):
            self.db.run("DELETE FROM transcripts WHERE note_id = ?", (note_id,))   # a trigger removes it from the search index too

    def unfinished(self):
        """(user_id, note_id) of every job that a restart interrupted (all users): they are queued again."""
        return [(row["user_id"], row["note_id"]) for row in self.db.rows(
            "SELECT t.user_id, tr.note_id FROM transcripts tr JOIN notes n ON n.id = tr.note_id "
            "JOIN types t ON t.id = n.type_id WHERE tr.status IN ('queued', 'working') ORDER BY tr.updated")]

    def link_of(self, note_id):
        rows = self.db.rows("SELECT link FROM notes WHERE id = ?", (note_id,))
        return rows[0]["link"] if rows else None

    def search(self, query, limit=100):
        """Notes of this user whose transcript has ALL the words (the last word may be only the beginning)."""
        words = re.findall(r"\w+", query or "")[:8]
        if not words:
            return []
        match = " ".join([f'"{word}"' for word in words[:-1]] + [f'"{words[-1]}"*'])
        rows = self.db.rows(
            "SELECT transcript_index.rowid AS note_id, "
            f"snippet(transcript_index, 0, '{self.MARK_ON}', '{self.MARK_OFF}', '…', 14) AS snippet "
            "FROM transcript_index JOIN notes n ON n.id = transcript_index.rowid JOIN types t ON t.id = n.type_id "
            "WHERE transcript_index MATCH ? AND t.user_id IS ? AND n.deleted_at IS NULL ORDER BY rank LIMIT ?", (match, self.user_id, limit))
        return rows
