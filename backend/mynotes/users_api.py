# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import g, jsonify

from .http import fail
from .user_repository import DuplicateUser
from .validation import is_id, json_object


class UsersApi:
    """/api/users: the administrator makes accounts, resets passwords, switches accounts off, deletes them.
    The administrator sees how many folders and notes an account holds, never the notes themselves."""

    def __init__(self, users, workspaces):
        self.users = users
        self.workspaces = workspaces

    def register(self, add):
        add("/api/users", view_func=self.list, endpoint="users_list")
        add("/api/users", view_func=self.create, methods=["POST"], endpoint="users_create")
        add("/api/users/<int:user_id>", view_func=self.change, methods=["PATCH"], endpoint="users_change")
        add("/api/users/<int:user_id>", view_func=self.remove, methods=["DELETE"], endpoint="users_remove")
        add("/api/users/<int:user_id>/reset-password", view_func=self.reset_password, methods=["POST"], endpoint="users_reset")

    # ---- helpers ---------------------------------------------------------------
    @staticmethod
    def _not_admin():
        user = g.get("user")
        if user is None or user["role"] != "admin":
            return fail("Administrators only", 403)
        return None

    def _with_stats(self, user, stats=None):
        stats = stats if stats is not None else self.users.stats()
        user = dict(user)
        user.update(stats.get(user["id"], {"folders": 0, "notes": 0}))
        return user

    def _target(self, user_id):
        user = self.users.get(user_id)
        return (user, None) if user else (None, fail("User not found", 404))

    # ---- routes ----------------------------------------------------------------
    def list(self):
        denied = self._not_admin()
        if denied:
            return denied
        stats = self.users.stats()
        return jsonify({"users": [self._with_stats(user, stats) for user in self.users.all()]})

    def create(self):
        denied = self._not_admin()
        if denied:
            return denied
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        role = body.get("role", "user")
        display_name = body.get("display_name")
        if role not in self.users.ROLES:
            return fail("The role must be admin or user")
        if display_name is not None and not isinstance(display_name, str):
            return fail("The display name must be text")
        password = body.get("password")
        generated = password in (None, "")
        if generated:
            password = self.users.generate_password()
        try:
            user_id = self.users.add(body.get("username"), display_name, role, password, must_change=True)
        except DuplicateUser as problem:
            return fail(str(problem), 409)
        except ValueError as problem:
            return fail(str(problem))
        result = {"user": self._with_stats(self.users.get(user_id))}
        result["temporary_password"] = password       # shown once; the person must change it at the first login
        return jsonify(result), 201

    def change(self, user_id):
        denied = self._not_admin()
        if denied:
            return denied
        user, missing = self._target(user_id)
        if missing:
            return missing
        body = json_object()
        if not body or set(body) - {"display_name", "role", "disabled"}:
            return fail("Send display_name, role or disabled")
        if body.get("display_name") is not None and not isinstance(body["display_name"], str):
            return fail("The display name must be text")
        if "role" in body and body["role"] not in self.users.ROLES:
            return fail("The role must be admin or user")
        if "disabled" in body and not isinstance(body["disabled"], bool):
            return fail("disabled must be true or false")
        if user_id == g.user["id"] and ("role" in body or "disabled" in body):
            return fail("You cannot change your own role or switch yourself off")
        loses_admin = (body.get("role") == "user") or body.get("disabled") is True
        if loses_admin and self.users.would_leave_no_admin(user_id):
            return fail("There must be at least one active administrator")
        self.users.update(user_id, body.get("display_name"), body.get("role"), body.get("disabled"))
        return jsonify({"user": self._with_stats(self.users.get(user_id))})

    def reset_password(self, user_id):
        denied = self._not_admin()
        if denied:
            return denied
        user, missing = self._target(user_id)
        if missing:
            return missing
        body = json_object()
        if body is None:
            return fail("Send a JSON object")
        password = body.get("password")                      # the administrator may choose it, otherwise one is made
        if password in (None, ""):
            password = self.users.generate_password()
        try:
            self.users.set_password(user_id, password, must_change=True)     # also ends every login of that person
        except ValueError as problem:
            return fail(str(problem))
        return jsonify({"temporary_password": password})

    def remove(self, user_id):
        denied = self._not_admin()
        if denied:
            return denied
        user, missing = self._target(user_id)
        if missing:
            return missing
        if user_id == g.user["id"]:
            return fail("You cannot delete yourself")
        if self.users.would_leave_no_admin(user_id):
            return fail("There must be at least one active administrator")
        files = self.workspaces.erase_user(self.users, user_id)
        return jsonify({"ok": True, "pictures_deleted": files})
