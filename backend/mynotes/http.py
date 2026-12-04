# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from flask import jsonify


def fail(message, status=400):
    """One shape for every error: {"error": "..."}."""
    return jsonify({"error": message}), status
