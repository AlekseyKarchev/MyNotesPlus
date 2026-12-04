# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
class WorkspaceApi:
    """Base of the APIs that work on the notes of the logged-in user: self.types / self.notes ... are THEIR copies."""

    def __init__(self, workspaces):
        self.workspaces = workspaces

    @property
    def types(self):
        return self.workspaces.current().types

    @property
    def notes(self):
        return self.workspaces.current().notes

    @property
    def pictures(self):
        return self.workspaces.current().pictures

    @property
    def duplicator(self):
        return self.workspaces.current().duplicator

    @property
    def exporter(self):
        return self.workspaces.current().exporter
