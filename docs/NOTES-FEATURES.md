# Notes: tags, pin, templates, trash and history

- **Tags.** Short lower-case words on a note (`trip, food`; `#` is ignored, 10 at most, 30 letters each). Write them in the note form; a bar of tags shows
  on the lists, a tap on a tag shows only its notes (tap again to clear). The search box finds tags too.
- **Pin.** The pin button on a note keeps it at the top of the lists (also in a folder). Tap again to unpin.
- **Templates.** A new note can start from a template (title, text, tags): Recipe, Trip, Flight, Meeting notes, Shopping list, Idea, and your own:
  fill the form, press **Save as template** (up to 50; delete one with the bin next to the list).
- **Trash.** Deleting a note moves it to **Trash** (left list, or the tab on the phone). **Restore** brings it back with its pictures;
  after 30 days, or with the bin / **Empty trash**, it is deleted for good together with its picture files. Deleting a whole folder still deletes everything inside it at once (it asks first).
- **History.** Each change of the title, link or text keeps the old state (the last 20). The big view of a note has a **History** button: **Restore** brings an earlier state back
  (the state it replaces is kept too). Changing only tags, the heart or the pin does not make a version.
- **Month view.** On the Appointments page the **Month** button shows a calendar grid (week starts on Sunday); a tap on a day lists its appointments and lets you add one on that day.

API: see `backend/openapi.yaml` (tags Trash and history, Templates; `tags` and `pinned` on notes). Tests: `backend/tests/test_notes_features.py`.
