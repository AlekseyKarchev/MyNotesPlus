# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import jsonify

from .comment_cleaner import CommentCleaner
from .http import fail
from .tag_cleaner import TagCleaner
from .validation import json_object
from .workspace_api import WorkspaceApi


class TemplatesApi(WorkspaceApi):
    """The note templates a person saved. (The ready-made ones, Recipe, Trip ..., are in the page itself.)"""

    def register(self, add):
        add("/api/templates", view_func=self.all, endpoint="templates_all")
        add("/api/templates", view_func=self.create, methods=["POST"], endpoint="templates_create")
        add("/api/templates/<int:template_id>", view_func=self.remove, methods=["DELETE"], endpoint="templates_remove")

    @property
    def templates(self):
        return self.workspaces.current().templates

    def all(self):
        return jsonify({"templates": [{**t, "tags": [x for x in t["tags"].split(",") if x]} for t in self.templates.all()]})

    def create(self):
        body = json_object()
        if not body:
            return fail("Nothing to save")
        values = {}
        for name, limit in (("name", 60), ("title", 200), ("comment", 20000)):
            value = body.get(name, "")
            if not isinstance(value, str):
                return fail(f"{name.capitalize()} must be text")
            values[name] = value.strip()
            if len(values[name]) > limit:
                return fail(f"{name.capitalize()} is too long")
        if not values["name"]:
            return fail("Enter a name for the template")
        if self.templates.count() >= self.templates.MAX_TEMPLATES:
            return fail("Too many templates, delete one first")
        values["comment"] = CommentCleaner.clean(values["comment"])
        template_id = self.templates.add(values["name"], values["title"], values["comment"], TagCleaner.clean(body.get("tags", [])))
        return jsonify({"id": template_id}), 201

    def remove(self, template_id):
        if not self.templates.exists(template_id):
            return fail("Template not found", 404)
        self.templates.delete(template_id)
        return jsonify({"ok": True})
