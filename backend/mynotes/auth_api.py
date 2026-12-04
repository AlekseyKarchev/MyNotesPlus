# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import time

from flask import g, jsonify, redirect, request, send_from_directory, session

from .http import fail
from .validation import is_id, json_object


class AuthApi:
    """Login for the app: /login (page), /api/login, /api/logout, /api/session, /api/me/password.

    No accounts yet = no login (the old single-user mode for use at home).
    With accounts every other address needs a login: pages go to /login, the API answers 401.
    A user who must change the temporary password can do nothing else until they have.
    """

    PUBLIC = {"/login", "/css/login.css", "/js/login.js", "/manifest.webmanifest", "/api/login", "/api/session"}
    PUBLIC_PREFIXES = ("/icons/",)          # the home-screen icon is fetched without the login cookie
    ALLOWED_WHEN_MUST_CHANGE = {"/api/me/password", "/api/logout", "/api/session"}
    WRONG_PASSWORD_DELAY = 0.8

    def __init__(self, web, users, name_throttle, address_throttle, frontend_dir):
        self.web = web
        self.users = users
        self.name_throttle = name_throttle            # per address + name
        self.address_throttle = address_throttle      # per address, whatever name is tried
        self.frontend_dir = frontend_dir

    def install(self):
        self.web.before_request(self.guard)

    def register(self, add):
        add("/login", view_func=self.login_page, endpoint="login_page")
        add("/api/login", view_func=self.login, methods=["POST"], endpoint="login")
        add("/api/logout", view_func=self.logout, methods=["POST"], endpoint="logout")
        add("/api/session", view_func=self.session_info, endpoint="session_info")
        add("/api/me/password", view_func=self.change_password, methods=["POST"], endpoint="change_password")
        add("/admin", view_func=self.admin_page, endpoint="admin_page")

    # ---- who is it? -----------------------------------------------------------
    def enabled(self):
        return self.users.count() > 0

    def _session_user(self):
        """The logged-in user, or None: a switched-off account or a changed password ends every old login at once."""
        user_id = session.get("uid")
        if not is_id(user_id):
            return None
        user = self.users.get(user_id)
        if user is None or user["disabled"] or session.get("v") != self.users.fingerprint(user_id):
            return None
        return user

    def _public(self, path):
        if {"..", "."} & set(path.split("/")):          # /icons/../index.html must not slip through
            return False
        return path in self.PUBLIC or path.startswith(self.PUBLIC_PREFIXES)

    def guard(self):
        g.user = None
        g.user_id = None
        if not self.enabled():
            return None
        user = self._session_user()
        g.user = user
        g.user_id = user["id"] if user else None
        if self._public(request.path):
            return None
        if user is None:
            if request.path.startswith(("/api/", "/uploads/")):
                return fail("Login required", 401)
            return redirect("/login")
        if user["must_change"] and request.path.startswith("/api/") and request.path not in self.ALLOWED_WHEN_MUST_CHANGE:
            return jsonify({"error": "Change your password first", "code": "must_change"}), 403
        return None

    # ---- routes ----------------------------------------------------------------
    def login_page(self):
        if not self.enabled() or self._session_user():
            return redirect("/")
        return send_from_directory(self.frontend_dir, "login.html", max_age=0)

    def admin_page(self):
        """The users page. Only for administrators: everybody else is sent back to the notes."""
        user = g.get("user")
        if not user or user["role"] != "admin" or user["must_change"]:
            return redirect("/")
        return send_from_directory(self.frontend_dir, "admin.html", max_age=0)

    def login(self):
        if not self.enabled():
            return jsonify({"ok": True})
        body = json_object()
        if body is None or not isinstance(body.get("username"), str) or not isinstance(body.get("password"), str):
            return fail("Enter your name and password")
        address = request.remote_addr or "?"
        who = f"{address}|{body['username'].strip().lower()[:64]}"
        wait = max(self.name_throttle.wait_seconds(who), self.address_throttle.wait_seconds(address))
        if wait:
            response, status = fail(f"Too many wrong tries. Try again in {wait} seconds", 429)
            response.headers["Retry-After"] = str(wait)
            return response, status
        user = self.users.verify(body["username"], body["password"])
        if user is None:
            self.name_throttle.fail(who)
            self.address_throttle.fail(address)
            time.sleep(self.WRONG_PASSWORD_DELAY)           # makes guessing slow even before the lock
            return fail("Wrong name or password", 401)
        if user["disabled"]:
            return fail("This account is switched off. Ask the administrator.", 403)
        self.name_throttle.success(who)
        self.address_throttle.success(address)
        session.clear()
        session["uid"] = user["id"]
        session["v"] = self.users.fingerprint(user["id"])
        session.permanent = True
        self.users.touch_login(user["id"])
        return jsonify({"ok": True})

    def logout(self):
        session.clear()
        return jsonify({"ok": True})

    def session_info(self):
        if not self.enabled():
            return jsonify({"loginRequired": False, "authenticated": True, "user": None})
        user = g.get("user")
        fields = ("id", "username", "display_name", "role", "must_change")
        return jsonify({"loginRequired": True, "authenticated": user is not None,
                        "user": {name: user[name] for name in fields} if user else None})

    def change_password(self):
        user = g.get("user")
        if user is None:
            return fail("There are no accounts yet", 400)
        body = json_object()
        if body is None or not isinstance(body.get("current"), str) or not isinstance(body.get("new"), str):
            return fail("Enter the current and the new password")
        who = f"password|{user['id']}"
        wait = self.name_throttle.wait_seconds(who)
        if wait:
            return fail(f"Too many wrong tries. Try again in {wait} seconds", 429)
        if self.users.verify(user["username"], body["current"]) is None:
            self.name_throttle.fail(who)
            return fail("The current password is wrong", 400)          # 400, not 401: the login itself is fine
        problem = self.users.check_password(body["new"], user["username"])
        if problem:
            return fail(problem)
        if body["new"] == body["current"]:
            return fail("Choose a different password")
        self.name_throttle.success(who)
        self.users.set_password(user["id"], body["new"], must_change=False)
        session["v"] = self.users.fingerprint(user["id"])                # this device stays logged in, the others do not
        return jsonify({"ok": True})
