# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Small helpers that check what a client sent, so a strange request gets a clear 400 and never a 500."""
from flask import request

MAX_ID = 2 ** 63 - 1          # the biggest number SQLite can store


def is_id(value):
    """A real database id: a whole number (not true/false, not text, not a list) in SQLite's range."""
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= MAX_ID


def json_object():
    """The JSON body as a dict. No body (or null) gives {}. Anything else that is not an object gives None."""
    body = request.get_json(silent=True)
    if body is None:
        return {}
    return body if isinstance(body, dict) else None
