# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import io
import re
import zipfile
from collections import namedtuple

from .pdf_document import PdfDocument

Export = namedtuple("Export", "filename mimetype data")

MODES = ("per_folder", "per_note", "single")


class NothingToExport(ValueError):
    """The chosen folders have no notes."""


def clean_name(text, limit=60):
    """A safe file / folder name: no slashes or other characters that file systems dislike."""
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text[:limit].strip(" .") or "untitled"


class Exporter:
    """Makes PDF files from folders and notes.

    The files are saved in directories that mirror the folders, and every folder and file name starts with
    its number (01_, 02_ ...), so the ORDER of the app is kept when sorted by name.

    One PDF per folder:
        05_Trip.pdf            <- the notes that are directly in "Trip"
        05_Trip/
            01_Japan.pdf
            01_Japan/
                01_Food.pdf
    One PDF per note: in every directory the notes come first, the sub-folders continue the same numbering:
        05_Trip/
            01_Visa rules.pdf
            02_Passport.pdf
            03_Japan/
                01_Ramen.pdf
    """

    def __init__(self, types, notes, font_dir, upload_dir):
        self.types = types
        self.notes = notes
        self.font_dir = font_dir
        self.upload_dir = upload_dir

    # ---- the folder tree in the order of the app ---------------------------
    def _layout(self, notes_first=False):
        """notes_first: the notes of a folder take the first numbers and its sub-folders continue after them."""
        by_parent = {}
        for row in self.types.all():
            by_parent.setdefault(row["parent_id"], []).append(row)
        info, order = {}, []

        def walk(parent_id, parts, names):
            brothers = by_parent.get(parent_id, [])
            own_notes = len(self.notes.by_type(parent_id)) if notes_first and parent_id is not None else 0
            width = max(2, len(str(own_notes + len(brothers))))
            for number, row in enumerate(brothers, own_notes + 1):
                folder_parts = parts + [f"{number:0{width}d}_{clean_name(row['name'])}"]
                folder_names = names + [row["name"]]
                info[row["id"]] = {"row": row, "parts": folder_parts, "label": " / ".join(folder_names), "depth": len(folder_parts),
                                   "children": len(by_parent.get(row["id"], []))}
                order.append(row["id"])
                walk(row["id"], folder_parts, folder_names)

        walk(None, [], [])
        return info, order

    def _notes_of(self, type_id):
        return list(reversed(self.notes.by_type(type_id)))              # newest first, like on the screen

    def _document(self, footer):
        return PdfDocument(self.font_dir, self.upload_dir, footer)

    # ---- one note ------------------------------------------------------------
    def export_note(self, note_id, pictures=True):
        note = self.notes.get(note_id)
        info, _ = self._layout()
        label = info[note["type_id"]]["label"] if note["type_id"] in info else ""
        document = self._document(note["title"][:60])
        document.note(note, label, pictures, bookmark_level=1)
        return Export(clean_name(note["title"]) + ".pdf", "application/pdf", document.output())

    # ---- folders -------------------------------------------------------------
    def export_folders(self, folder_ids, mode="per_folder", pictures=True):
        info, order = self._layout(notes_first=(mode == "per_note"))
        chosen = [type_id for type_id in order if type_id in set(folder_ids)]
        if mode == "single":
            files = self._single(chosen, info, pictures)
        elif mode == "per_note":
            files = self._per_note(chosen, info, pictures)
        else:
            files = self._per_folder(chosen, info, pictures)
        if not files:
            raise NothingToExport("Nothing to export: the chosen folders have no notes")
        if len(files) == 1:
            _, data, plain_name = files[0]
            return Export(clean_name(plain_name) + ".pdf", "application/pdf", data)       # one file: a clean name, no number
        return Export(self._zip_name(chosen, info), "application/zip", self._zip([(path, data) for path, data, _ in files]))

    def _per_folder(self, chosen, info, pictures):
        files = []
        for type_id in chosen:
            notes = self._notes_of(type_id)
            if not notes:
                continue
            folder = info[type_id]
            document = self._document(folder["label"])
            document.heading(folder["label"], 1)
            for note in notes:
                document.note(note, folder["label"], pictures, bookmark_level=2)
            files.append(("/".join(folder["parts"]) + ".pdf", document.output(), folder["row"]["name"]))
        return files

    def _per_note(self, chosen, info, pictures):
        files = []
        for type_id in chosen:
            notes = self._notes_of(type_id)
            folder = info[type_id]
            width = max(2, len(str(len(notes) + folder["children"])))
            for number, note in enumerate(notes, 1):
                document = self._document(note["title"][:60])
                document.note(note, folder["label"], pictures, bookmark_level=1)
                name = f"{number:0{width}d}_{clean_name(note['title'])}.pdf"
                files.append(("/".join(folder["parts"] + [name]), document.output(), note["title"]))
        return files

    def _single(self, chosen, info, pictures):
        if not any(self._notes_of(type_id) for type_id in chosen):
            return []
        roots = {info[type_id]["parts"][0] for type_id in chosen}
        title = info[chosen[0]]["row"]["name"] if len(chosen) == 1 else "MyNotesPlus export"
        document = self._document(title)
        for type_id in chosen:
            folder = info[type_id]
            document.heading(folder["label"], min(folder["depth"], 3))
            for note in self._notes_of(type_id):
                document.note(note, folder["label"], pictures, bookmark_level=min(folder["depth"], 3) + 1)
        name = clean_name(title) + ".pdf" if len(roots) == 1 or len(chosen) == 1 else "MyNotesPlus export.pdf"
        return [(name, document.output(), name[:-4])]

    # ---- zip -----------------------------------------------------------------
    @staticmethod
    def _zip(files):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for path, data in files:
                archive.writestr(path, data)
        return buffer.getvalue()

    @staticmethod
    def _zip_name(chosen, info):
        if len(chosen) == 1:
            return clean_name(info[chosen[0]]["row"]["name"]) + ".zip"
        return "MyNotesPlus export.zip"
