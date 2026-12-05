# MyNotesPlus - project context

Personal notes app for ONE user (Aleksey), used mainly from Android and iPhone browsers
(and installed to the home screen), also from a computer. Data stays local.

## Stack
- Backend: Python 3 + Flask + SQLite, in `backend/` (API contract: `backend/openapi.yaml`)
- Frontend: `frontend/` - one single-page UI, vanilla JS ES modules, no build step, no CDN, works on LAN
- Data: `data/notes.db` and `data/uploads/` (not in git)
- Code style: very simple, object-oriented Python (small classes, one job each)

## Code map
Backend (`backend/mynotes/`, one small class per file): Database, CommentCleaner (b/i/u/size only),
LinkCleaner (http/https only), Duplicator (copy a note or a whole folder), PictureStore (checks file content, not name), TypeRepository (folders +
sub-folders in ONE table via parent_id, unique names per level), NoteRepository, TypesApi, NotesApi,
SiteRoutes, NotesApp (wires it all).
Frontend (`frontend/js/`): main, state, api, render, editor, inline, viewer, folders, colors, confirm, selectors, dom,
nav (select / zoom into a folder), dnd (drag and drop), clipboard (copy / paste), side (joins sideTree + sideColor = the two parts of the desktop left side).
API: GET /api/data, POST/PUT/DELETE /api/types[/id], POST /api/types/{id}/copy, POST /api/notes/{id}/copy, PUT /api/types/{id} also moves (parent_id), POST/PUT/PATCH/DELETE /api/notes[/id] (multipart for
pictures; PATCH = JSON, changes only the sent fields), GET /api/openapi.yaml. Errors are always {"error": "..."}; duplicate folder name = 409.
Keep `backend/openapi.yaml` in sync when an API changes.

## Data model
- types(id, name, color, parent_id)  - parent_id NULL = main folder, else sub-folder at any depth up to 3 (everything inside a main folder has its color)
- notes(id, title, type_id, link, comment HTML, created)
- pictures(id, note_id, filename)    - many pictures per note
- Deleting a type cascades to sub-folders, notes and picture files (UI asks to confirm)
- Default folders on first run: Bursa (My actions, 2026, 2027), AI (AI_TEMP, AI_Different_Applications), Родители, Рецепты

## Requirements the user asked for (all done)
- Note fields: title, type, link, pictures, free-text comment with Bold / Italic / Underline / size
- Create, rename, delete folders and sub-folders; filter by them; search
- Color per type, chosen with a Color button (8 presets + custom picker)
- Card view with swipeable picture slider on every card; Rows view = Type | Title | small picture
- Full screen presentation mode for "All notes"
- Mobile first, Hebrew/Russian/English text (dir="auto"), light + dark mode

## Design decisions (keep)
- "Index tab" folders: selected tab + the line under it take the folder color
- Everything is tinted with color-mix() from one stored hex per top-level folder
- Inputs are 16px (prevents iOS zoom), bottom-sheet dialogs, safe-area padding
- Photos are shrunk to 1280px in the browser before upload; unreadable formats (HEIC) are skipped with a message
- Inline edit on cards: click the title or text -> edit just that field (inline.js, PATCH). Enter saves (text: Ctrl/Cmd+Enter), Esc cancels, blur saves. No OK/Cancel window for it.
- Rows view = one long row with ALL fields: Type (folder / sub-folder) | Title + text preview | Link | up to 4 pictures (+N) | maximize button.
  Maximize (or a picture) opens `viewer.js`: big window with every field and a large gallery (arrows, thumbnails, keyboard arrows); its pencil opens the full editor.
  Title and text in a row are editable in place (inline.js); clicking the rest of the row opens the full editor.
- Enter in Title / Link saves (comment: Enter = new line, Ctrl/Cmd+Enter saves)
- Pressing Save asks "Save this note? OK / Cancel" (modal) and the Save button is disabled while sending
- Two layouts: phone (< 720px) index tabs; desktop (>= 720px) framed window = left tree (+ folder / + sub-folder inline,
  neutral grey selection, counts) + left color part + toolbar/breadcrumb/cards (slider arrows + dots, delete icon).
  Full screen mode always uses the tab layout. Folders nest 3 levels: folder / sub-folder / sub-sub-folder
  (e.g. Trip / Japan / Food). Limit: MAX_FOLDER_DEPTH in backend config.py and MAX_DEPTH in frontend selectors.js (keep equal).
- Drag and drop (desktop, mouse; dnd.js): drag a folder in the left tree onto another folder = move it with everything inside; drop on "Types" (or the "Main root" button) = make it a main folder; drag a note card/row onto a folder = move the note.
  Rules are checked in the UI and again on the server: no cycles, max 3 levels, unique names.
- Copy / Paste with buttons (clipboard.js): Copy on a note (card, row, big view) or on a folder row in the tree, then open the target folder and press Paste
  (desktop toolbar, tree header, phone header). Copies are made on the server incl. picture files; the original stays. Pasting a folder with no folder open makes a main folder. Not synced across devices (clipboard lives in the page).
- Folder paths are clickable: under "Main root" (click an ancestor = it becomes the tree root) and above the notes (click an ancestor = open it; the tree zooms out if needed) - nav.js `zoomTo` / `jumpTo`.
- Double-click a folder in the left tree: it becomes the main root of the tree and a "Main root" button brings the whole tree back (nav.js).
  On the phone every level with sub-folders gets its own row of chips.
- Folder names are unique on the same level (root, or inside one folder), case ignored

## Run
The app speaks https by itself (self-signed certificate in data/tls, made by `TlsCertificate` with the `openssl` program; `MYNOTES_LOCAL_TLS=0` = plain http, what the tests and throw-away copies use). Default port 5443. See docs/HTTPS.md.
    cd backend
    pip install -r requirements.txt
    python app.py        # prints localhost + Wi-Fi address for the phone

## PDF export (exporter.py, pdf_document.py, export_api.py; frontend/js/export.js)
- Needs `fpdf2` + `uharfbuzz` (requirements.txt) and the DejaVu Sans fonts in `backend/fonts/` (Latin, Cyrillic, Hebrew; license file inside).
  No emoji / CJK glyphs in PDFs (they show as empty boxes). Hebrew paragraphs are written right to left.
- Three modes: one PDF per folder / per note / one PDF with everything. One file = a PDF, several = a zip. Zip dirs mirror the folders and
  every name starts with its number (05_Trip.pdf next to 05_Trip/); with per_note the notes of a directory come first and sub-folders continue the numbering.
- Entry points: toolbar "Export PDF" (current folder + everything inside, or all), download icon on a folder row (hover), on a card / row / the big view (one note).
- fpdf2 `write_html` mirrors text when shaping is on: comments are drawn by our own run-by-run code (CommentRuns).

## Accounts and hosting (docs/ALWAYSDATA-GUIDE.md)  <- the plan the user chose
- The user does NOT want to install anything on the computer where the app is developed; the chosen plan is a free public host: alwaysdata (Python WSGI site, 1 GB disk,
  256 MB RAM, sleeps after 30 min idle). Entry point `backend/wsgi.py` (data dir ~/mynotesplus-data, REQUIRE_LOGIN, HTTPS, PROXY). `scripts/make-deploy-zip.sh` -> dist/*.tar.gz.
- Accounts (multi-user, asked by the user): roles `admin` and `user` (renamed from `client`; the database migrates itself); admin = the owner, user = one more person. Administrators have the page `/admin` (frontend admin.html + js/admin.js; not linked for users, redirected away, API 403). Every user has PRIVATE data: `types.user_id` owns folders, notes belong
  through their folder, pictures are served only to the owner (`NoteRepository.owns_picture`). All repositories are scoped by `user_id` (`Workspaces.current()` per request, `WorkspaceApi`
  base class); other people's ids answer 404. No accounts at all = old single-user mode (user_id NULL, no login). The first admin (CLI `manage_users.py create-admin`) adopts that old data.
- Login: name + password (PBKDF2), signed cookie (HttpOnly, SameSite=Lax, 90 days, Secure with MYNOTES_HTTPS=1), 5 wrong passwords per address+name or 20 per address = 5 minute lock.
  Temporary passwords (admin creates / resets): the person can only change the password until they do (`403 must_change`). Changing/resetting a password, switching off or deleting an account
  ends its logins at once (cookie carries a password fingerprint; the account is read on every request). Last active admin cannot be removed; nobody can demote/disable/delete themself.
  401 in the UI redirects to /login. UI: account button (sidebar bottom / phone footer) -> Account (change password, log out, Manage users for admins). Files: auth_api, users_api, user_repository,
  workspace, manage_users.py, frontend account.js + users.js + login.html.
- Not verified on the real host (could not): SQLite on the free plan, the exact "Application path" field format, Idle time = 0 on the free plan.
- NOT built (ask first): sharing folders between users, e-mail password reset, two-factor login, an activity log, self sign-up.

## Running it every day on the Mac (docs/SETUP-GUIDE.md)  <- an older plan, NOT chosen. The user asked to remove "all changes", then answered "not needed for now": keep scripts/autostart.sh and docs/SETUP-GUIDE.md, delete nothing unless asked again
- Plan: the app runs on the user's Mac (scripts/autostart.sh, launchd, `caffeinate -i`), reached from the phone through Tailscale Serve (`tailscale serve --bg https+insecure://localhost:5443`).
  `HOST=127.0.0.1` makes it local-only (no password exists, so never expose it to the internet before a login is added). scripts/backup.sh = safe backup (sqlite backup API + pictures).
- A VPN on the computer can take over the default route: the "On your phone" address must be the Wi-Fi card (en0), not the VPN one (handled in `NotesApp.local_address`).
- The user does not want to install extra software (Tailscale etc.) on the computer where the app is developed; hosting on a free public server was chosen instead.
- Other free hosts were researched (PythonAnywhere: monthly renewal, tiny CPU budget; Google/Oracle free VMs need a card). Chosen: alwaysdata.

## Transcripts of links (docs/TRANSCRIPTS.md)
YouTube/Facebook links get a transcript: `Transcriber` (yt-dlp subtitles first, else audio + faster-whisper, own PyAV decoding
because faster-whisper's reader breaks with PyAV 19), `TranscriptWorker` (one background thread, restarts re-queue unfinished
jobs), `TranscriptRepository` (table `transcripts` + FTS5 `transcript_index`, trigger keeps the index clean), `TranscriptsApi`.
`ScreenReader` (rapidocr) adds the text drawn on the video frames ("On screen:" section; `MYNOTES_OCR`, `MYNOTES_OCR_LANGS`, off in wsgi.py).
Rules: host whitelist `VideoLink` (SSRF), changing a note's link deletes its transcript, user scoping like notes, `MYNOTES_SPEECH=off`
on the free host (256 MB), extra packages in `backend/requirements-transcripts.txt` (optional; app works without). Search: titles/comments
filtered in the browser + `/api/search` hits (`store.hits`). Tests: `backend/tests/test_transcripts.py` (fake Transcriber, no network).
The project's `.venv` has the packages; its `pip` script has a stale path after the folder move: use `.venv/bin/python -m pip`.

## Appointments (docs/APPOINTMENTS.md)
Page "Appointments" (store.appsView, like favView): table `appointments` (own `user_id`, UTC `starts_at` + `tz`, ONE reminder `remind_minutes`,
flags dismissed / emailed / done), `appointment_settings(user_id, email)` = ONE reminder address per user (0 = single-user mode).
The page polls `/api/reminders/due` every minute and shows a bar on top. E-mail: `Mailer` (any SMTP, env `MYNOTES_SMTP_*`, off when empty),
`ReminderWorker` thread (every minute, retry after 10 min), `manage_reminders.py send` for scheduled tasks on alwaysdata. Not built: repeats, several reminders, push when closed.

## Tags, pin, templates, trash, history (docs/NOTES-FEATURES.md)
`note_tags` (TagCleaner: lower-case, 10 x 30), `notes.pinned` (the page sorts pinned first), `templates` table (+ ready-made ones in `js/templates.js`),
trash = `notes.deleted_at` (NoteRepository.MINE hides it, EVERY includes it; picture files stay until purge, 30 days; folder delete still hard-deletes),
`note_versions` (snapshot BEFORE a title/link/comment change, 20 kept). Pages are flags in the store (favView / appsView / trashView). Month grid in appointmentsView.js.

## Rules the code follows (keep them)
- The server never trusts types: ids must be whole numbers in SQLite range (validation.py `is_id`), JSON bodies must be objects,
  text fields must be text. Anything else is a 400, never a 500. Folder trees are walked with a "seen" guard (a broken tree must not hang).
- Pictures are checked inside the file (start AND end), not by name. No decoder without Pillow, so a fake body with a valid start/end passes.
- Every response carries nosniff / frame-deny / referrer / Content-Security-Policy headers (notes_app.py). New inline scripts or external
  resources would be blocked by the CSP: keep JS in /js modules, no CDN.
- Rows view layout follows the width of the notes area (container query on `.content`), not the window width.
- After a 404 on a change (deleted elsewhere) the app reloads its data by itself (event `data:stale`). Paste / drop ignore a second click while one runs.

## Working notes
- A security hook may block the Edit/Write tools on code files while it is not signed in; in that case the user allowed writing files through Bash.
- No length limits and no automated tests yet - the user said "not now".

## Ideas not built yet (ask the user first)
- Password / PIN (anyone on the same Wi-Fi can open it now)
- JSON export/import button and automatic backup
- Hosting so it works outside home Wi-Fi (or Tailscale)
- Drag to reorder folders, tags, note pinning
