# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import re

from flask import jsonify

from .http import fail
from .validation import is_id, json_object
from .workspace_api import WorkspaceApi

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class TypesApi(WorkspaceApi):
    """/api/types - folders and sub-folders."""

    def __init__(self, workspaces, default_color, max_depth=3):
        super().__init__(workspaces)
        self.default_color = default_color
        self.max_depth = max_depth

    def register(self, add):
        add("/api/types", view_func=self.create, methods=["POST"], endpoint="type_create")
        add("/api/types/<int:type_id>", view_func=self.change, methods=["PUT"], endpoint="type_change")
        add("/api/types/<int:type_id>", view_func=self.remove, methods=["DELETE"], endpoint="type_remove")
        add("/api/types/<int:type_id>/copy", view_func=self.copy, methods=["POST"], endpoint="type_copy")

    def create(self):
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        name = body.get("name")
        if not isinstance(name, str) or not name.strip():
            return fail("Enter a name")
        name = name.strip()
        color = body.get("color")
        if color is None:
            color = self.default_color
        if not isinstance(color, str) or not HEX_COLOR.match(color):
            return fail("Color must look like #378ADD")
        parent_id = body.get("parent_id")
        if parent_id is not None:
            if not is_id(parent_id):
                return fail("Choose a valid folder")
            parent = self.types.get(parent_id)
            if parent is None:
                return fail("Folder not found", 404)
            if self.types.depth(parent_id) >= self.max_depth:
                return fail(f"Folders can only be {self.max_depth} levels deep")
            color = parent["color"]
        if self.types.name_taken(name, parent_id):
            return fail(self._duplicate_message(name, parent_id), 409)
        return jsonify({"id": self.types.add(name, color, parent_id)}), 201

    def change(self, type_id):
        current = self.types.get(type_id)
        if current is None:
            return fail("Folder not found", 404)
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        name = body.get("name")
        if name is not None and not isinstance(name, str):
            return fail("Name must be text")
        name = (name or "").strip() or current["name"]
        color = body.get("color")
        if color is None:
            color = current["color"]
        if not isinstance(color, str) or not HEX_COLOR.match(color):
            return fail("Color must look like #378ADD")
        new_parent = current["parent_id"]
        if "parent_id" in body:                       # move the folder (with everything inside)
            new_parent = body["parent_id"]
            if new_parent is not None and not is_id(new_parent):
                return fail("Choose a valid folder")
            problem = self._check_move(type_id, new_parent)
            if problem:
                return problem
        if self.types.name_taken(name, new_parent, exclude_id=type_id):
            return fail(self._duplicate_message(name, new_parent), 409)
        self.types.update(type_id, name, color)
        if new_parent != current["parent_id"]:
            self.types.move(type_id, new_parent)
        return jsonify({"ok": True})

    def copy(self, type_id):
        """Copy a folder with all sub-folders, notes and pictures into another folder (or as a main folder)."""
        if self.types.get(type_id) is None:
            return fail("Folder not found", 404)
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        parent_id = body.get("parent_id")
        if parent_id is not None and not is_id(parent_id):
            return fail("Choose a valid folder")
        if parent_id is not None and self.types.get(parent_id) is None:
            return fail("Folder not found", 404)
        if self._depth_of(parent_id) + self.types.height(type_id) > self.max_depth:
            return fail(f"Folders can only be {self.max_depth} levels deep")
        new_id, notes = self.duplicator.copy_folder(type_id, parent_id)
        return jsonify({"id": new_id, "notes": notes}), 201

    def remove(self, type_id):
        if self.types.get(type_id) is None:
            return fail("Folder not found", 404)
        files = self.notes.picture_files(type_ids=self.types.family_ids(type_id))
        self.types.delete(type_id)
        self.pictures.delete(files)
        return jsonify({"ok": True})

    def _depth_of(self, parent_id):
        return self.types.depth(parent_id) if parent_id else 0

    def _check_move(self, type_id, new_parent):
        if new_parent is not None:
            if self.types.get(new_parent) is None:
                return fail("Folder not found", 404)
            if new_parent in self.types.family_ids(type_id):
                return fail("A folder cannot go inside itself")
        if self._depth_of(new_parent) + self.types.height(type_id) > self.max_depth:
            return fail(f"Folders can only be {self.max_depth} levels deep")
        return None

    def _duplicate_message(self, name, parent_id):
        if parent_id:
            return f'"{name}" already exists in this folder'
        return f'A folder named "{name}" already exists'
