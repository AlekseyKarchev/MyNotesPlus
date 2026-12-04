# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os
import shutil
import uuid


class PictureStore:
    """Saves and deletes picture files in the uploads folder."""

    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)

    @staticmethod
    def detect_extension(uploaded_file):
        """Look inside the file: '.jpg', '.png', '.gif', '.webp' or None.

        The file name is never trusted, and the whole file is checked (start AND end), so a .html file renamed to
        .jpg, a HEIC photo or a cut-off picture is rejected.
        """
        stream = uploaded_file.stream
        data = stream.read()
        stream.seek(0)
        if data.startswith(b"\xff\xd8\xff"):
            return ".jpg" if data.rfind(b"\xff\xd9") > 2 else None          # a JPEG ends with the marker FFD9
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return ".png" if data[12:16] == b"IHDR" and data.rfind(b"IEND") > 0 else None
        if data.startswith((b"GIF87a", b"GIF89a")):
            return ".gif" if data.rstrip(b"\x00").endswith(b";") and len(data) > 14 else None
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            whole = int.from_bytes(data[4:8], "little") + 8 <= len(data)    # the size in the header must fit the file
            return ".webp" if whole and data[12:16] in (b"VP8 ", b"VP8L", b"VP8X") else None
        return None

    def save(self, uploaded_file):
        """Store one uploaded picture and return its new file name."""
        extension = self.detect_extension(uploaded_file)
        if extension is None:
            raise ValueError("Not a picture")
        filename = uuid.uuid4().hex + extension
        uploaded_file.save(os.path.join(self.folder, filename))
        return filename

    def copy(self, filename):
        """Copy a stored picture to a new file and return its name (None when the source file is gone)."""
        source = os.path.join(self.folder, os.path.basename(filename))
        if not os.path.exists(source):
            return None
        new_name = uuid.uuid4().hex + os.path.splitext(filename)[1].lower()
        shutil.copyfile(source, os.path.join(self.folder, new_name))
        return new_name

    def delete(self, filenames):
        for filename in filenames:
            path = os.path.join(self.folder, os.path.basename(filename))
            if os.path.exists(path):
                os.remove(path)
