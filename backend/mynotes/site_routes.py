# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os

from flask import abort, send_from_directory


class SiteRoutes:
    """Serves the frontend files, uploaded pictures and the API contract."""

    def __init__(self, workspaces, frontend_dir, upload_dir, spec_file):
        self.workspaces = workspaces
        self.frontend_dir = frontend_dir
        self.upload_dir = upload_dir
        self.spec_file = spec_file

    def register(self, add):
        add("/", view_func=self.home_page, endpoint="home")
        add("/manifest.webmanifest", view_func=self.manifest, endpoint="manifest")
        add("/uploads/<path:name>", view_func=self.picture_file, endpoint="upload")
        add("/api/openapi.yaml", view_func=self.spec, endpoint="spec")
        add("/<path:name>", view_func=self.frontend_file, endpoint="frontend_file")

    def home_page(self):
        return send_from_directory(self.frontend_dir, "index.html", max_age=0)

    def manifest(self):
        return send_from_directory(
            self.frontend_dir, "manifest.webmanifest", mimetype="application/manifest+json"
        )

    def picture_file(self, name):
        if not self.workspaces.current().notes.owns_picture(name):      # somebody else's picture: it does not exist for you
            abort(404)
        return send_from_directory(self.upload_dir, name)

    def spec(self):
        return send_from_directory(
            os.path.dirname(self.spec_file), os.path.basename(self.spec_file), mimetype="application/yaml"
        )

    def frontend_file(self, name):
        # max_age=0: the browser asks every time if the file changed (304 when not),
        # so a new version of the UI shows up after a normal reload
        return send_from_directory(self.frontend_dir, name, max_age=0)
