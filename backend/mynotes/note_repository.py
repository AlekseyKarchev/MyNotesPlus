# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from .validation import is_id


class NoteRepository:
    """Notes and their pictures of ONE user (a note belongs to the user who owns its folder)."""

    COLUMNS = ("title", "type_id", "link", "comment", "favorite", "pinned")   # the only columns a partial update may touch
    EVERY = "FROM notes n JOIN types t ON t.id = n.type_id WHERE t.user_id IS ?"          # every note of the user, also the ones in the trash
    MINE = EVERY + " AND n.deleted_at IS NULL"                                            # the notes that are not in the trash
    TRASHED = EVERY + " AND n.deleted_at IS NOT NULL"
    TRASH_DAYS = 30                                                                       # a note stays in the trash this long
    MAX_VERSIONS = 20                                                                     # history kept per note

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
        tags = self._tags_of(notes)
        for note in notes:
            note["pictures"] = by_note.get(note["id"], [])
            note["transcript"] = states.get(note["id"])
            note["tags"] = tags.get(note["id"], [])
            note["favorite"], note["pinned"] = bool(note.get("favorite")), bool(note.get("pinned"))
        return notes

    def _tags_of(self, notes):
        by_note = {}
        if notes:
            marks = ",".join("?" * len(notes))
            for row in self.db.rows(f"SELECT note_id, tag FROM note_tags WHERE note_id IN ({marks}) ORDER BY tag", tuple(n["id"] for n in notes)):
                by_note.setdefault(row["note_id"], []).append(row["tag"])
        return by_note

    def set_tags(self, note_id, tags):
        """Replace the tags of a note (tags are already clean, see TagCleaner)."""
        if not self.exists(note_id):
            return
        self.db.run("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
        for tag in tags:
            self.db.run("INSERT OR IGNORE INTO note_tags (note_id, tag) VALUES (?, ?)", (note_id, tag))

    def tag_counts(self):
        """[{tag, count}] of the notes that are not in the trash, most used first."""
        rows = self.db.rows(
            f"SELECT g.tag AS tag, COUNT(*) AS count FROM note_tags g JOIN notes n ON n.id = g.note_id "
            f"JOIN types t ON t.id = n.type_id WHERE t.user_id IS ? AND n.deleted_at IS NULL GROUP BY g.tag ORDER BY count DESC, g.tag",
            (self.user_id,))
        return [dict(row) for row in rows]

    # ---- history of a note -------------------------------------------------
    def _remember(self, note_id):
        """Keep the note as it is now (before a change) in its history, if it differs from the last kept state."""
        rows = self.db.rows("SELECT title, link, comment FROM notes WHERE id = ?", (note_id,))
        if not rows:
            return
        now = rows[0]
        last = self.db.rows("SELECT title, link, comment FROM note_versions WHERE note_id = ? ORDER BY id DESC LIMIT 1", (note_id,))
        if last and (last[0]["title"], last[0]["link"], last[0]["comment"]) == (now["title"], now["link"], now["comment"]):
            return
        self.db.run("INSERT INTO note_versions (note_id, title, link, comment) VALUES (?, ?, ?, ?)",
                    (note_id, now["title"], now["link"], now["comment"]))
        self.db.run("DELETE FROM note_versions WHERE note_id = ? AND id NOT IN "
                    "(SELECT id FROM note_versions WHERE note_id = ? ORDER BY id DESC LIMIT ?)", (note_id, note_id, self.MAX_VERSIONS))

    def versions(self, note_id):
        """The earlier states of a note, newest first."""
        if not self.exists(note_id):
            return []
        return [dict(row) for row in self.db.rows(
            "SELECT id, title, link, comment, saved FROM note_versions WHERE note_id = ? ORDER BY id DESC", (note_id,))]

    def restore_version(self, note_id, version_id):
        """Put an earlier state back (the state before the restore goes into the history too). False when there is no such version."""
        rows = self.db.rows("SELECT title, link, comment FROM note_versions WHERE id = ? AND note_id = ?", (version_id, note_id))
        if not rows or not self.exists(note_id):
            return False
        self._remember(note_id)
        self.db.run("UPDATE notes SET title = ?, link = ?, comment = ? WHERE id = ?",
                    (rows[0]["title"], rows[0]["link"], rows[0]["comment"], note_id))
        self._forget_old_transcript(note_id, rows[0]["link"])
        return True

    # ---- the trash -----------------------------------------------------------
    def trashed(self):
        return self._attach_pictures(self.db.rows(f"SELECT n.* {self.TRASHED} ORDER BY n.deleted_at DESC, n.id DESC", (self.user_id,)))

    def in_trash(self, note_id):
        return is_id(note_id) and bool(self.db.rows(f"SELECT 1 {self.TRASHED} AND n.id = ?", (self.user_id, note_id)))

    def restore(self, note_id):
        if self.in_trash(note_id):
            self.db.run("UPDATE notes SET deleted_at = NULL WHERE id = ?", (note_id,))

    def purge(self, note_ids):
        """Delete notes of the trash for good. Returns the picture files that are free to delete now."""
        ids = [i for i in note_ids if self.in_trash(i)]
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        files = [row["filename"] for row in self.db.rows(f"SELECT filename FROM pictures WHERE note_id IN ({marks})", tuple(ids))]
        self.db.run(f"DELETE FROM notes WHERE id IN ({marks})", tuple(ids))
        return files

    def expired_in_trash(self):
        """Ids of the notes that are in the trash longer than TRASH_DAYS."""
        rows = self.db.rows(f"SELECT n.id AS id {self.TRASHED} AND n.deleted_at < datetime('now', ?)", (self.user_id, f"-{self.TRASH_DAYS} days"))
        return [row["id"] for row in rows]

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
        self._remember(note_id)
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
        if {"title", "link", "comment"} & set(names):
            self._remember(note_id)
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
        """Move a note to the trash (it can be restored for TRASH_DAYS days). Its pictures stay."""
        if self.exists(note_id):
            self.db.run("UPDATE notes SET deleted_at = CURRENT_TIMESTAMP, pinned = 0 WHERE id = ?", (note_id,))

    def picture_files(self, note_ids=None, type_ids=None):
        """File names of pictures belonging to some notes, or to notes of some types (only of this user, also notes in the trash)."""
        if note_ids is not None:
            marks = ",".join("?" * len(note_ids))
            sql = f"SELECT filename FROM pictures WHERE note_id IN (SELECT n.id {self.EVERY} AND n.id IN ({marks}))"
            args = list(note_ids)
        else:
            marks = ",".join("?" * len(type_ids))
            sql = f"SELECT filename FROM pictures WHERE note_id IN (SELECT n.id {self.EVERY} AND n.type_id IN ({marks}))"
            args = list(type_ids)
        return [row["filename"] for row in self.db.rows(sql, (self.user_id, *args))]
