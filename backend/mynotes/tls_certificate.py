# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os
import subprocess


class TlsCertificate:
    """A self-signed certificate, so the app can be opened with https:// at home (made with the `openssl` program every Mac has).
    It is valid for localhost and for the address of this computer on the Wi-Fi, and is made again when that address changes.
    The files live in data/tls/ (not in git). The browser shows a warning until the certificate is trusted (see docs/HTTPS.md)."""

    DAYS = 397

    def __init__(self, folder):
        self.folder = folder
        self.cert = os.path.join(folder, "cert.pem")
        self.key = os.path.join(folder, "key.pem")
        self.names_file = os.path.join(folder, "names.txt")

    def ensure(self, addresses):
        """Make the certificate if there is none, or if it does not cover these addresses. Returns (cert path, key path)."""
        names = sorted({a for a in addresses if a} | {"127.0.0.1"})
        if not self._current(names):
            self._make(names)
        return self.cert, self.key

    def _current(self, names):
        try:
            with open(self.names_file, encoding="utf-8") as saved:
                return saved.read().split() == names and os.path.isfile(self.cert) and os.path.isfile(self.key)
        except OSError:
            return False

    def _make(self, names):
        os.makedirs(self.folder, exist_ok=True)
        san = ["DNS:localhost"] + [f"IP:{n}" for n in names]
        command = ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256", "-days", str(self.DAYS),
                   "-subj", "/CN=MyNotesPlus", "-addext", "subjectAltName=" + ",".join(san),
                   "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "extendedKeyUsage=serverAuth",
                   "-keyout", self.key, "-out", self.cert]
        try:
            subprocess.run(command, check=True, capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError("Could not make the https certificate (the program `openssl` is needed): " + str(error)[:150])
        os.chmod(self.key, 0o600)
        with open(self.names_file, "w", encoding="utf-8") as saved:
            saved.write("\n".join(names))
