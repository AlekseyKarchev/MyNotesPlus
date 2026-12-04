# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
class Duplicator:
    """Copies a note, or a whole folder (sub-folders, notes and picture files)."""

    def __init__(self, types, notes, pictures):
        self.types = types
        self.notes = notes
        self.pictures = pictures

    def copy_note(self, note_id, type_id):
        """Copy a note (with its pictures) into a folder. In the same folder the title gets ' (copy)'."""
        note = self.notes.get(note_id)
        title = note["title"] + " (copy)" if type_id == note["type_id"] else note["title"]
        return self._add_note(note, type_id, title)

    def copy_folder(self, type_id, parent_id):
        """Copy a folder with everything inside into parent_id (None = as a main folder).
        Returns (new folder id, how many notes were copied)."""
        branch = self._snapshot(type_id)        # read everything first: the copy may land inside the source
        color = self.types.root_color(parent_id) if parent_id else branch["type"]["color"]
        name = self._free_name(branch["type"]["name"], parent_id)
        counter = {"notes": 0}
        new_id = self._build(branch, name, parent_id, color, counter)
        return new_id, counter["notes"]

    # ---- helpers ---------------------------------------------------------
    def _add_note(self, note, type_id, title):
        new_id = self.notes.add(title, type_id, note["link"], note["comment"])
        self.notes.set_tags(new_id, note.get("tags", []))
        for picture in note["pictures"]:
            copied = self.pictures.copy(picture["url"].rsplit("/", 1)[-1])
            if copied:
                self.notes.add_picture(new_id, copied)
        return new_id

    def _snapshot(self, type_id):
        return {
            "type": self.types.get(type_id),
            "notes": self.notes.by_type(type_id),
            "children": [self._snapshot(child["id"]) for child in self.types.children(type_id)],
        }

    def _build(self, branch, name, parent_id, color, counter):
        new_id = self.types.add(name, color, parent_id)
        for note in branch["notes"]:
            self._add_note(note, new_id, note["title"])
            counter["notes"] += 1
        for child in branch["children"]:
            self._build(child, child["type"]["name"], new_id, color, counter)
        return new_id

    def _free_name(self, name, parent_id):
        if not self.types.name_taken(name, parent_id):
            return name
        candidate, number = f"{name} (copy)", 2
        while self.types.name_taken(candidate, parent_id):
            candidate = f"{name} (copy {number})"
            number += 1
        return candidate
