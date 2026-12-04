# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from .validation import is_id


class TypeRepository:
    """Folders of ONE user (user_id None = the old single-user mode). A type with parent_id = None is a main folder;
    otherwise it is a sub-folder (any depth). Everything here only sees the folders of that user."""

    DEFAULTS = [
        ("Bursa", "#378ADD", ["My actions", "2026", "2027"]),
        ("AI", "#7F77DD", ["AI_TEMP", "AI_Different_Applications"]),
        ("Родители", "#D4537E", []),
        ("Рецепты", "#BA7517", []),
    ]
    COLUMNS = "id, name, color, parent_id"

    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id

    def all(self):
        return self.db.rows(f"SELECT {self.COLUMNS} FROM types WHERE user_id IS ? ORDER BY id", (self.user_id,))

    def get(self, type_id):
        if not is_id(type_id):
            return None
        rows = self.db.rows(f"SELECT {self.COLUMNS} FROM types WHERE id = ? AND user_id IS ?", (type_id, self.user_id))
        return rows[0] if rows else None

    def add(self, name, color, parent_id=None):
        if parent_id is not None and self.get(parent_id) is None:
            raise ValueError("The parent folder is not yours")
        return self.db.run(
            "INSERT INTO types (name, color, parent_id, user_id) VALUES (?, ?, ?, ?)",
            (name, color, parent_id, self.user_id),
        )

    def update(self, type_id, name, color):
        """Rename / recolor a type. Everything inside it follows the color."""
        if self.get(type_id) is None:
            return
        self.db.run("UPDATE types SET name = ? WHERE id = ? AND user_id IS ?", (name, type_id, self.user_id))
        ids = self.family_ids(type_id)
        marks = ",".join("?" * len(ids))
        self.db.run(f"UPDATE types SET color = ? WHERE user_id IS ? AND id IN ({marks})", (color, self.user_id, *ids))

    def depth(self, type_id):
        """1 for a main folder, 2 for a sub-folder, 3 for a sub-sub-folder..."""
        by_id = {row["id"]: row for row in self.all()}
        seen = set()
        while type_id is not None and type_id in by_id and type_id not in seen:   # "seen": never loop on a broken tree
            seen.add(type_id)
            type_id = by_id[type_id]["parent_id"]
        return len(seen)

    def name_taken(self, name, parent_id, exclude_id=None):
        """True when a folder (or sub-folder of the same parent) already has this name."""
        wanted = name.strip().casefold()
        for row in self.all():
            if row["parent_id"] == parent_id and row["id"] != exclude_id:
                if row["name"].strip().casefold() == wanted:
                    return True
        return False

    def children(self, type_id):
        return self.db.rows(
            f"SELECT {self.COLUMNS} FROM types WHERE parent_id = ? AND user_id IS ? ORDER BY id", (type_id, self.user_id)
        )

    def height(self, type_id):
        """How many levels the folder and everything inside it take: 1 for a folder without sub-folders."""
        rows = self.all()

        def levels(current, seen):
            below = [levels(row["id"], seen | {current}) for row in rows
                     if row["parent_id"] == current and row["id"] not in seen and row["id"] != current]
            return 1 + (max(below) if below else 0)

        return levels(type_id, frozenset())

    def root_color(self, type_id):
        """The color of the main folder that this folder is inside."""
        by_id = {row["id"]: row for row in self.all()}
        seen = set()
        while by_id[type_id]["parent_id"] is not None and type_id not in seen:
            seen.add(type_id)
            type_id = by_id[type_id]["parent_id"]
        return by_id[type_id]["color"]

    def move(self, type_id, parent_id):
        """Put a folder (with everything inside) into another folder, or make it a main folder (None)."""
        if self.get(type_id) is None or (parent_id is not None and self.get(parent_id) is None):
            raise ValueError("The folder is not yours")
        self.db.run("UPDATE types SET parent_id = ? WHERE id = ? AND user_id IS ?", (parent_id, type_id, self.user_id))
        if parent_id is not None:
            ids = self.family_ids(type_id)
            marks = ",".join("?" * len(ids))
            self.db.run(
                f"UPDATE types SET color = ? WHERE user_id IS ? AND id IN ({marks})",
                (self.root_color(parent_id), self.user_id, *ids),
            )

    def family_ids(self, type_id):
        """The type itself plus all its sub-folders, at any depth."""
        rows = self.all()
        found, queue = [type_id], [type_id]
        while queue:
            current = queue.pop()
            for row in rows:
                if row["parent_id"] == current and row["id"] not in found:
                    found.append(row["id"])
                    queue.append(row["id"])
        return found

    def delete(self, type_id):
        self.db.run("DELETE FROM types WHERE id = ? AND user_id IS ?", (type_id, self.user_id))

    def add_defaults_if_empty(self):
        if self.all():
            return
        for name, color, subs in self.DEFAULTS:
            parent_id = self.add(name, color)
            for sub in subs:
                self.add(sub, color, parent_id)
