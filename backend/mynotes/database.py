# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os
import sqlite3


class Database:
    """Thin wrapper around SQLite. Creates the tables on first run and upgrades an old database."""

    SCHEMA = """
    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
        display_name  TEXT NOT NULL DEFAULT '',
        role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
        password_hash TEXT NOT NULL,
        must_change   INTEGER NOT NULL DEFAULT 0,
        disabled      INTEGER NOT NULL DEFAULT 0,
        created       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        last_login    TEXT
    );
    CREATE TABLE IF NOT EXISTS types (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        name      TEXT NOT NULL,
        color     TEXT NOT NULL DEFAULT '#378ADD',
        parent_id INTEGER REFERENCES types(id) ON DELETE CASCADE,
        user_id   INTEGER REFERENCES users(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS notes (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        title   TEXT NOT NULL,
        type_id INTEGER NOT NULL REFERENCES types(id) ON DELETE CASCADE,
        link    TEXT NOT NULL DEFAULT '',
        comment TEXT NOT NULL DEFAULT '',
        favorite INTEGER NOT NULL DEFAULT 0,
        pinned  INTEGER NOT NULL DEFAULT 0,
        deleted_at TEXT,
        created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS pictures (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id  INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        filename TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS transcripts (
        note_id  INTEGER PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
        status   TEXT NOT NULL CHECK (status IN ('queued', 'working', 'done', 'error')),
        source   TEXT NOT NULL DEFAULT '',
        language TEXT NOT NULL DEFAULT '',
        text     TEXT NOT NULL DEFAULT '',
        error    TEXT NOT NULL DEFAULT '',
        updated  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE VIRTUAL TABLE IF NOT EXISTS transcript_index USING fts5(text, tokenize = 'unicode61 remove_diacritics 2');
    CREATE TRIGGER IF NOT EXISTS transcripts_forget AFTER DELETE ON transcripts
        BEGIN DELETE FROM transcript_index WHERE rowid = old.note_id; END;
    CREATE TABLE IF NOT EXISTS appointments (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id        INTEGER REFERENCES users(id) ON DELETE CASCADE,
        title          TEXT NOT NULL,
        kind           TEXT NOT NULL DEFAULT 'other',
        starts_at      TEXT NOT NULL,                 -- UTC, "2026-12-24 08:30:00"
        tz             TEXT NOT NULL DEFAULT 'UTC',   -- the time zone the person picked the time in, e.g. Asia/Jerusalem
        address        TEXT NOT NULL DEFAULT '',
        phone          TEXT NOT NULL DEFAULT '',
        comment        TEXT NOT NULL DEFAULT '',
        remind_minutes INTEGER,                       -- NULL = no reminder, else this many minutes before the start
        dismissed      INTEGER NOT NULL DEFAULT 0,    -- the message was closed by the person
        emailed        INTEGER NOT NULL DEFAULT 0,    -- the e-mail was sent
        done           INTEGER NOT NULL DEFAULT 0,
        created        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS appointment_settings (
        user_id INTEGER PRIMARY KEY,                  -- 0 = the single-user mode
        email   TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_appointments_user ON appointments(user_id, starts_at);
    CREATE TABLE IF NOT EXISTS note_tags (
        note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        tag     TEXT NOT NULL,
        PRIMARY KEY (note_id, tag)
    );
    CREATE INDEX IF NOT EXISTS idx_note_tags_tag ON note_tags(tag);
    CREATE TABLE IF NOT EXISTS note_versions (          -- the state a note had BEFORE a change (its history)
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
        title   TEXT NOT NULL,
        link    TEXT NOT NULL DEFAULT '',
        comment TEXT NOT NULL DEFAULT '',
        saved   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX IF NOT EXISTS idx_note_versions_note ON note_versions(note_id);
    CREATE TABLE IF NOT EXISTS templates (               -- the person's own note templates
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        name    TEXT NOT NULL,
        title   TEXT NOT NULL DEFAULT '',
        comment TEXT NOT NULL DEFAULT '',
        tags    TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_notes_type ON notes(type_id);
    CREATE INDEX IF NOT EXISTS idx_pictures_note ON pictures(note_id);
    CREATE INDEX IF NOT EXISTS idx_pictures_file ON pictures(filename);
    CREATE INDEX IF NOT EXISTS idx_types_parent ON types(parent_id);
    """

    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        connection = self._connect()
        connection.executescript(self.SCHEMA)
        # a database made before there were users: folders get an owner column (empty = nobody yet)
        columns = [row["name"] for row in connection.execute("PRAGMA table_info(types)")]
        if "user_id" not in columns:
            connection.execute("ALTER TABLE types ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
        user_columns = [row["name"] for row in connection.execute("PRAGMA table_info(users)")]
        if "email" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")      # where the reminders of this person go
        note_columns = [row["name"] for row in connection.execute("PRAGMA table_info(notes)")]
        if "favorite" not in note_columns:
            connection.execute("ALTER TABLE notes ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0")
        if "pinned" not in note_columns:
            connection.execute("ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        if "deleted_at" not in note_columns:
            connection.execute("ALTER TABLE notes ADD COLUMN deleted_at TEXT")           # set = the note is in the trash
        connection.execute("CREATE INDEX IF NOT EXISTS idx_types_user ON types(user_id)")
        connection.commit()
        self._rename_client_role(connection)
        connection.close()

    @staticmethod
    def _rename_client_role(connection):
        """The second role used to be called "client", now it is "user". SQLite cannot change a CHECK rule, so the users
        table is rebuilt (with foreign keys off, otherwise dropping it would delete every user's folders)."""
        row = connection.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone()
        if not row or "'client'" not in row["sql"]:
            return
        connection.executescript("""
            PRAGMA foreign_keys = OFF;
            BEGIN;
            CREATE TABLE users_new (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name  TEXT NOT NULL DEFAULT '',
                role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
                password_hash TEXT NOT NULL,
                must_change   INTEGER NOT NULL DEFAULT 0,
                disabled      INTEGER NOT NULL DEFAULT 0,
                created       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_login    TEXT
            );
            INSERT INTO users_new (id, username, display_name, role, password_hash, must_change, disabled, created, last_login)
                SELECT id, username, display_name, CASE role WHEN 'client' THEN 'user' ELSE role END,
                       password_hash, must_change, disabled, created, last_login FROM users;
            DROP TABLE users;
            ALTER TABLE users_new RENAME TO users;
            COMMIT;
            PRAGMA foreign_keys = ON;
        """)
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("The database is damaged after renaming the role client -> user")

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def rows(self, sql, args=()):
        """Run a SELECT and return a list of dicts."""
        connection = self._connect()
        try:
            return [dict(row) for row in connection.execute(sql, args)]
        finally:
            connection.close()

    def run(self, sql, args=()):
        """Run INSERT / UPDATE / DELETE and return the new row id."""
        connection = self._connect()
        try:
            with connection:
                return connection.execute(sql, args).lastrowid
        finally:
            connection.close()

    def count_changes(self, sql, args=()):
        """Run an UPDATE / DELETE and return how many rows it changed."""
        connection = self._connect()
        try:
            with connection:
                return connection.execute(sql, args).rowcount
        finally:
            connection.close()
