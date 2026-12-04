# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from .validation import is_id


class NoteRepository:
    """Notes and their pictures of ONE user (a note belongs to the user who owns its folder)."""

    COLUMNS = ("title", "type_id", "link", "comment", "favorite")   # the only columns a partial update may touch
    MINE = "FROM notes n JOIN types t ON t.id = n.type_id WHERE t.user_id IS ?"

    def __init__(self, db, user_id=None, picture_url_prefix="/uploads/"):
        self.db = db
        self.user_id = user_id
        self.prefix = picture_url_prefix

    def _attach_pictures(self, notes):
        by_note = {}
        if notes:
            marks = ",".join("?" * len(notes))
            sql = f"SELECT * FROM pictures WHERE note_id IN ({marks}) ORDER BY id"
            for picture in self.db.rows(sql, tuple(n["id"] for n in notes)):
                by_note.setdefault(picture["note_id"], []).append(
                    {"id": picture["id"], "url": self.prefix + picture["filename"]}
                )
        states = self._transcript_states(notes)
        for note in notes:
            note["pictures"] = by_note.get(note["id"], [])
            note["transcript"] = states.get(note["id"])
        return notes

    def _transcript_states(self, notes):
        """{note_id: {status, source, language, error, size}} for the notes that have a transcript (text not included)."""
        if not notes:
            return {}
        marks = ",".join("?" * len(notes))
        rows = self.db.rows(f"SELECT note_id, status, source, language, error, length(text) AS size FROM transcripts "
                            f"WHERE note_id IN ({marks})", tuple(n["id"] for n in notes))
        return {row["note_id"]: {k: row[k] for k in ("status", "source", "language", "error", "size")} for row in rows}

    def _forget_old_transcript(self, note_id, new_link):
        """A transcript made from a link belongs to that link: another link means the old text is wrong. Text written by hand stays."""
        self.db.run("DELETE FROM transcripts WHERE note_id = ? AND source != 'manual' AND (SELECT link FROM notes WHERE id = ?) != ?",
                    (note_id, note_id, new_link))

    def _folder_is_mine(self, type_id):
        return is_id(type_id) and bool(self.db.rows("SELECT 1 FROM types WHERE id = ? AND user_id IS ?", (type_id, self.user_id)))

    def all(self):
        return self._attach_pictures(self.db.rows(f"SELECT n.* {self.MINE} ORDER BY n.id DESC", (self.user_id,)))

    def by_type(self, type_id):
        """The notes that live directly in one folder (oldest first)."""
        return self._attach_pictures(
            self.db.rows(f"SELECT n.* {self.MINE} AND n.type_id = ? ORDER BY n.id", (self.user_id, type_id))
        )

    def get(self, note_id):
        if not is_id(note_id):
            return None
        rows = self.db.rows(f"SELECT n.* {self.MINE} AND n.id = ?", (self.user_id, note_id))
        return self._attach_pictures(rows)[0] if rows else None

    def exists(self, note_id):
        return is_id(note_id) and bool(self.db.rows(f"SELECT 1 {self.MINE} AND n.id = ?", (self.user_id, note_id)))

    def owns_picture(self, filename):
        return bool(self.db.rows(
            "SELECT 1 FROM pictures p JOIN notes n ON n.id = p.note_id JOIN types t ON t.id = n.type_id "
            "WHERE p.filename = ? AND t.user_id IS ?", (filename, self.user_id)))

    def add(self, title, type_id, link, comment):
        if not self._folder_is_mine(type_id):
            raise ValueError("The folder is not yours")
        return self.db.run(
            "INSERT INTO notes (title, type_id, link, comment) VALUES (?, ?, ?, ?)",
            (title, type_id, link, comment),
        )

    def update(self, note_id, title, type_id, link, comment):
        if not self.exists(note_id) or not self._folder_is_mine(type_id):
            raise ValueError("The note or the folder is not yours")
        self._forget_old_transcript(note_id, link)
        self.db.run(
            "UPDATE notes SET title = ?, type_id = ?, link = ?, comment = ? WHERE id = ?",
            (title, type_id, link, comment, note_id),
        )

    def update_fields(self, note_id, fields):
        """Change only the given columns, e.g. {"title": "New"}."""
        names = [name for name in self.COLUMNS if name in fields]
        if not names or not self.exists(note_id):
            return
        if "type_id" in fields and not self._folder_is_mine(fields["type_id"]):
            raise ValueError("The folder is not yours")
        if "link" in fields:
            self._forget_old_transcript(note_id, fields["link"])
        sets = ", ".join(f"{name} = ?" for name in names)
        self.db.run(f"UPDATE notes SET {sets} WHERE id = ?", tuple(fields[n] for n in names) + (note_id,))

    def add_picture(self, note_id, filename):
        if not self.exists(note_id):
            raise ValueError("The note is not yours")
        self.db.run("INSERT INTO pictures (note_id, filename) VALUES (?, ?)", (note_id, filename))

    def remove_pictures(self, note_id, picture_ids):
        """Delete pictures from the database and return their file names."""
        filenames = []
        if not self.exists(note_id):
            return filenames
        for picture_id in picture_ids:
            rows = self.db.rows(
                "SELECT filename FROM pictures WHERE id = ? AND note_id = ?", (picture_id, note_id)
            )
            if rows:
                filenames.append(rows[0]["filename"])
                self.db.run("DELETE FROM pictures WHERE id = ?", (picture_id,))
        return filenames

    def delete(self, note_id):
        if self.exists(note_id):
            self.db.run("DELETE FROM notes WHERE id = ?", (note_id,))

    def picture_files(self, note_ids=None, type_ids=None):
        """File names of pictures belonging to some notes, or to notes of some types (only of this user)."""
        if note_ids is not None:
            marks = ",".join("?" * len(note_ids))
            sql = f"SELECT filename FROM pictures WHERE note_id IN (SELECT n.id {self.MINE} AND n.id IN ({marks}))"
            args = list(note_ids)
        else:
            marks = ",".join("?" * len(type_ids))
            sql = f"SELECT filename FROM pictures WHERE note_id IN (SELECT n.id {self.MINE} AND n.type_id IN ({marks}))"
            args = list(type_ids)
        return [row["filename"] for row in self.db.rows(sql, (self.user_id, *args))]
