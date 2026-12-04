# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import hashlib
import re
import secrets
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from .validation import is_id


class DuplicateUser(ValueError):
    """That name is already used."""


class UserRepository:
    """The accounts: name, role (admin or user), password hash, switched off or not. Never returns the hash."""

    ROLES = ("admin", "user")
    USERNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,31}$")
    MIN_PASSWORD = 8
    MAX_PASSWORD = 1000
    METHOD = "pbkdf2:sha256:600000"
    PUBLIC = "id, username, display_name, role, must_change, disabled, created, last_login"
    TEMP_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"          # no 0 / o / 1 / l: easy to read from a message
    _fake_hash = None

    def __init__(self, db):
        self.db = db

    # ---- reading -------------------------------------------------------------
    @staticmethod
    def _public(row):
        if row is None:
            return None
        row = dict(row)
        row["must_change"] = bool(row["must_change"])
        row["disabled"] = bool(row["disabled"])
        return row

    def count(self):
        return self.db.rows("SELECT COUNT(*) AS n FROM users")[0]["n"]

    def has_admin(self):
        return self.active_admins() > 0

    def active_admins(self):
        return self.db.rows("SELECT COUNT(*) AS n FROM users WHERE role = 'admin' AND disabled = 0")[0]["n"]

    def all(self):
        return [self._public(row) for row in self.db.rows(f"SELECT {self.PUBLIC} FROM users ORDER BY id")]

    def get(self, user_id):
        if not is_id(user_id):
            return None
        rows = self.db.rows(f"SELECT {self.PUBLIC} FROM users WHERE id = ?", (user_id,))
        return self._public(rows[0]) if rows else None

    def by_name(self, username):
        if not isinstance(username, str):
            return None
        rows = self.db.rows(f"SELECT {self.PUBLIC} FROM users WHERE username = ?", (username.strip(),))
        return self._public(rows[0]) if rows else None

    def stats(self):
        """{user id: {"folders": n, "notes": n}} so the admin sees how much each account holds (never the notes)."""
        rows = self.db.rows(
            "SELECT u.id AS id, "
            "(SELECT COUNT(*) FROM types t WHERE t.user_id = u.id) AS folders, "
            "(SELECT COUNT(*) FROM notes n JOIN types t ON t.id = n.type_id WHERE t.user_id = u.id) AS notes "
            "FROM users u")
        return {row["id"]: {"folders": row["folders"], "notes": row["notes"]} for row in rows}

    def fingerprint(self, user_id):
        """Changes when the password changes: every login made with the old password stops working."""
        rows = self.db.rows("SELECT password_hash FROM users WHERE id = ?", (user_id,)) if is_id(user_id) else []
        return hashlib.sha256(rows[0]["password_hash"].encode()).hexdigest()[:16] if rows else ""

    # ---- rules -----------------------------------------------------------------
    def check_username(self, username):
        if not isinstance(username, str) or not self.USERNAME.match(username.strip()):
            return "Name: 2 to 32 letters, digits, dot, dash or underscore, starting with a letter or digit"
        return None

    def check_password(self, password, username=""):
        if not isinstance(password, str) or not self.MIN_PASSWORD <= len(password) <= self.MAX_PASSWORD:
            return f"The password must have {self.MIN_PASSWORD} to {self.MAX_PASSWORD} characters"
        if username and password.strip().lower() == username.strip().lower():
            return "The password must not be the same as the name"
        return None

    def generate_password(self):
        """A temporary password such as  kx7m-p3qd-hw8n  (about 59 bits)."""
        letters = [secrets.choice(self.TEMP_ALPHABET) for _ in range(12)]
        return "-".join("".join(letters[i:i + 4]) for i in (0, 4, 8))

    # ---- writing -----------------------------------------------------------------
    def add(self, username, display_name, role, password, must_change=True):
        problem = self.check_username(username) or self.check_password(password, username)
        if problem:
            raise ValueError(problem)
        if role not in self.ROLES:
            raise ValueError("The role must be admin or user")
        username = username.strip()
        try:
            return self.db.run(
                "INSERT INTO users (username, display_name, role, password_hash, must_change) VALUES (?, ?, ?, ?, ?)",
                (username, (display_name or "").strip()[:64] or username, role,
                 generate_password_hash(password, method=self.METHOD), 1 if must_change else 0),
            )
        except sqlite3.IntegrityError:
            raise DuplicateUser(f'The name "{username}" is already used') from None

    def set_password(self, user_id, password, must_change):
        user = self.get(user_id)
        problem = None if user is None else self.check_password(password, user["username"])
        if user is None or problem:
            raise ValueError(problem or "User not found")
        self.db.run("UPDATE users SET password_hash = ?, must_change = ? WHERE id = ?",
                    (generate_password_hash(password, method=self.METHOD), 1 if must_change else 0, user_id))

    def update(self, user_id, display_name=None, role=None, disabled=None):
        parts, args = [], []
        if display_name is not None:
            parts.append("display_name = ?")
            args.append(display_name.strip()[:64])
        if role is not None:
            parts.append("role = ?")
            args.append(role)
        if disabled is not None:
            parts.append("disabled = ?")
            args.append(1 if disabled else 0)
        if parts and self.get(user_id):
            self.db.run(f"UPDATE users SET {', '.join(parts)} WHERE id = ?", (*args, user_id))

    def touch_login(self, user_id):
        self.db.run("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?", (user_id,))

    def delete(self, user_id):
        """Removes the account and, through the database, all its folders, notes and picture rows."""
        self.db.run("DELETE FROM users WHERE id = ?", (user_id,))

    def adopt_orphans(self, user_id):
        """Folders made before there were accounts (no owner) become this user's. Returns how many main/sub folders."""
        return self.db.count_changes("UPDATE types SET user_id = ? WHERE user_id IS NULL", (user_id,))

    def would_leave_no_admin(self, user_id):
        """True when switching this account off / demoting / deleting it would leave nobody who can manage accounts."""
        user = self.get(user_id)
        return bool(user and user["role"] == "admin" and not user["disabled"] and self.active_admins() <= 1)

    # ---- checking a password --------------------------------------------------------
    def verify(self, username, password):
        """The user when name and password are right, else None. Costs the same time for an unknown name."""
        if not isinstance(username, str) or not isinstance(password, str) or len(password) > self.MAX_PASSWORD:
            return None
        rows = self.db.rows("SELECT password_hash FROM users WHERE username = ?", (username.strip(),))
        if not rows:
            if UserRepository._fake_hash is None:
                UserRepository._fake_hash = generate_password_hash("no such user", method=self.METHOD)
            check_password_hash(UserRepository._fake_hash, password)       # same work, so timing does not tell
            return None
        if not check_password_hash(rows[0]["password_hash"], password):
            return None
        return self.by_name(username)
