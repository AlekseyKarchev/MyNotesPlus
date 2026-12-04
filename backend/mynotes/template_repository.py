# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
class TemplateRepository:
    """The note templates one person saved (name, title, text and tags that a new note starts with)."""

    MAX_TEMPLATES = 50

    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id

    def all(self):
        return [dict(row) for row in self.db.rows(
            "SELECT id, name, title, comment, tags FROM templates WHERE user_id IS ? ORDER BY id", (self.user_id,))]

    def count(self):
        return self.db.rows("SELECT COUNT(*) AS n FROM templates WHERE user_id IS ?", (self.user_id,))[0]["n"]

    def add(self, name, title, comment, tags):
        return self.db.run("INSERT INTO templates (user_id, name, title, comment, tags) VALUES (?, ?, ?, ?, ?)",
                           (self.user_id, name, title, comment, ",".join(tags)))

    def exists(self, template_id):
        return bool(self.db.rows("SELECT 1 FROM templates WHERE id = ? AND user_id IS ?", (template_id, self.user_id)))

    def delete(self, template_id):
        self.db.run("DELETE FROM templates WHERE id = ? AND user_id IS ?", (template_id, self.user_id))
