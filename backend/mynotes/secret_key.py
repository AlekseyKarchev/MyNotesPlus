# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os
import secrets


def load_secret_key(path):
    """The key that signs the login cookie. Made once and kept in a file, so logins survive a restart.
    Several server processes may start at the same moment: the first one to create the file wins."""
    for _ in range(5):
        try:
            with open(path, encoding="utf-8") as handle:
                key = handle.read().strip()
            if len(key) >= 32:
                return key
        except OSError:
            pass
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        key = secrets.token_hex(32)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(key)
        return key
    raise RuntimeError("Cannot create the secret key file: " + path)
