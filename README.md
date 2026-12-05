# MyNotesPlus

**English** | [Русский](README.ru.md) | [עברית](README.he.md)

Personal notes with folders, sub-folders, colors, pictures, links and formatted comments.
Works on Android, iPhone and computer. Data stays on your computer.

## Features

**Notes**
- Title, folder, link, several pictures (shrunk in the browser, checked on the server) and a rich comment (bold, italic, underline, size)
- Every note shows the date it was created (set by the server, cannot be edited)
- Edit a title or text right on the card; open a note in a big view with a gallery; copy a note or drag it to another folder
- Favorites: tap the heart on a note; the **Favorites** page shows only those notes
- Search by title and comment, and by words said or written in a linked video

**Organizing notes**
- Tags (tap a tag to filter), pin a note to the top, start a note from a template (Recipe, Trip, Flight ... or your own)
- Trash with restore (30 days), and a history of changes of every note with one-tap restore. Details: [docs/NOTES-FEATURES.md](docs/NOTES-FEATURES.md)

**Folders**
- Folders and sub-folders up to 3 levels, one color per main folder, unique names on a level
- **All notes** shows the list of main folders; an open folder shows its sub-folders as cards above its notes
- Rename and delete a folder from its card or from the left tree; copy / paste and drag and drop to move or copy folders
- One button closes all open folders in the left tree

**Appointments (meetings, doctor visits)**
- Date, time, address, phone and comments; tap the address for the map and the phone number to call
- A reminder some hours or days before: a message appears at the top of the app, and an e-mail goes to one address you choose (any free SMTP service)

**Video transcripts (YouTube and Facebook links)**
- Subtitles or speech recognition (Whisper) turn the video into text; the page title, description with links and top comments are added
- Text drawn on the picture of the video (prices, links, captions) is read with OCR and added too
- The text can be written or corrected by hand, opened in its own window, copied, and searched

**Look and use**
- A month calendar for appointments
- Phone-first layout with index tabs, and a desktop layout with a folder tree; cards or rows view; full screen mode
- Day mode or dark mode, chosen with two buttons (sun / moon)
- Hebrew, Russian and English text (right-to-left aware); can be added to the phone home screen
- Every delete asks "Are you sure you want to delete ...?" (Yes / No); nothing is removed from the database before Yes

**Accounts and export**
- Login with private data per user; an administrator page to add, reset, switch off and delete accounts
- Export a note, a folder or everything to PDF (a zip for several files)
- Swagger / OpenAPI contract of every API (`backend/openapi.yaml`)

## Project layout

    backend/    Python + Flask API (and serves the frontend files)
      app.py            start here
      openapi.yaml      Swagger / OpenAPI contract of every API
      mynotes/          one small class per file
    frontend/   the UI: plain HTML, CSS and JavaScript modules (no build step, no CDN)
      index.html, css/styles.css, js/*.js, icons/, manifest.webmanifest
    data/       notes.db and uploads/ (created on first run, not in git)

## Accounts (login)

Everybody who uses the app has an account and sees only **their own** folders, notes and pictures. Two roles: `admin`
(makes accounts, resets passwords, switches accounts off, deletes them; sees how many notes an account holds, never the
notes) and `user`. There is no public sign-up: an administrator creates accounts, each with a temporary password that
must be changed at the first login.

    cd backend
    python manage_users.py create-admin NAME          # first administrator (takes over the notes made before accounts)
    python manage_users.py create NAME --generate     # a user with a temporary password (--final = the password is final)
    python manage_users.py list | reset-password NAME | disable NAME | enable NAME | delete NAME

With no account at all the app needs no login (home use only). In the app: your name (bottom left) -> Account: change password,
log out, and for administrators "Manage users" = the page `/admin` (add people, set or reset passwords, switch off, make administrator, delete).

## Put it on a free server (recommended)

**[docs/ALWAYSDATA-GUIDE.md](docs/ALWAYSDATA-GUIDE.md)** (Russian): free hosting on alwaysdata, step by step. The hosting entry
point `backend/wsgi.py` refuses to start until there is an administrator. `scripts/make-deploy-zip.sh` packs the program for upload.

## Use it every day (phone, from anywhere)

Step by step: **[docs/SETUP-GUIDE.md](docs/SETUP-GUIDE.md)** (Russian): start by itself, open from the phone anywhere with Tailscale, backups.

## Run

    cd backend
    pip install -r requirements.txt
    python app.py

The terminal prints two addresses:

- `https://localhost:5443` for this computer
- `https://192.168.x.x:5443` for your phone (same Wi-Fi)

Settings (environment variables): `PORT` (default 5443), `HOST` (`0.0.0.0` = also from the phone on the same Wi-Fi, default; `127.0.0.1` = only this computer),
`MYNOTES_DATA_DIR` (where `notes.db` and `uploads/` live).
The app speaks **https** (a self-signed certificate is made in `data/tls/`; the browser warns until you trust it, see [docs/HTTPS.md](docs/HTTPS.md)). `MYNOTES_LOCAL_TLS=0` gives plain http.
The default port is 5443 (port 5000 is used by AirPlay on macOS). To use another one:
`PORT=8080 python app.py`.

## API docs (Swagger)

The contract is `backend/openapi.yaml`. While the server runs it is at
`https://localhost:5443/api/openapi.yaml`. To see it as a Swagger page, paste the file into
https://editor.swagger.io (online) or open it in the OpenAPI plugin of PyCharm.

## Appointments and reminder e-mails

Page **Appointments** (left list, or a tab on the phone): a title, a type (Doctor, Dentist, Meeting ... or your own word), date, time, address, phone, comments and a reminder
"N minutes / hours / days before". When the time comes a green message appears on top of the app (it must be open), and one e-mail goes to the address in **Account**.

To get the e-mails you need a sender, any free SMTP service. Short version with **Brevo** (300 e-mails a day, free):

1. Register at https://www.brevo.com. Add and verify a sender address (Senders), then make an **SMTP key** (SMTP & API -> SMTP). Note the *Login* (`...@smtp-brevo.com`).
2. Create the file `data/mail.env` (it is not in git; never share it):

        MYNOTES_SMTP_HOST=smtp-relay.brevo.com
        MYNOTES_SMTP_PORT=587
        MYNOTES_SMTP_SECURITY=starttls
        MYNOTES_SMTP_USER=<Login from Brevo>
        MYNOTES_SMTP_FROM=<the verified sender address>
        MYNOTES_SMTP_PASSWORD=<the whole SMTP key>

3. Restart the app. In **Account** write your e-mail address and press **Send test**.

Gmail with an app password also works (`smtp.gmail.com`), but Google sometimes closes the connection from a new account or a company network. Details, other services,
the scheduled task for alwaysdata and troubleshooting: [docs/APPOINTMENTS.md](docs/APPOINTMENTS.md).

## Transcripts of YouTube / Facebook links
A note with such a link has a speech-bubble button: it makes a text of the video (YouTube subtitles, or Whisper speech
recognition on your computer) and the search box then finds words said in the video. Install the extra packages
with `.venv/bin/python -m pip install -r backend/requirements-transcripts.txt`. Details: `docs/TRANSCRIPTS.md`.

## Put it on the phone home screen

- iPhone (Safari): Share, then "Add to Home Screen"
- Android (Chrome): menu with three dots, then "Add to Home screen" or "Install app"

## Export to PDF

Toolbar button "Export PDF" (or the download icon on a folder or a note): choose folders, then one PDF per folder, one per note,
or one PDF with everything. Several files come as a zip whose folders mirror yours; every name starts with its number so the order
is kept. Needs the packages in `requirements.txt` (`fpdf2`, `uharfbuzz`) and uses the fonts in `backend/fonts/` (DejaVu Sans:
Latin, Cyrillic, Hebrew). Emoji and Chinese/Japanese characters are not in that font.

## Backup

`scripts/backup.sh` makes one safe `.tar.gz` of the database and pictures in `~/MyNotesPlus-backups` (works while the app runs, keeps 30).
`scripts/autostart.sh install` starts the app by itself at login (macOS).

## Backend code map

| File | Class | Job |
|---|---|---|
| database.py | Database | opens SQLite, runs queries |
| comment_cleaner.py | CommentCleaner | keeps only bold, italic, underline, size in comments |
| link_cleaner.py | LinkCleaner | allows only http/https links |
| user_repository.py / auth_api.py / users_api.py | UserRepository, AuthApi, UsersApi | accounts, login (/login, cookie, 5 tries then a 5 minute wait), temporary passwords, user management |
| workspace.py / workspace_api.py | Workspaces | gives every request only the folders and notes of the logged-in user |
| login_throttle.py / secret_key.py | LoginThrottle, load_secret_key | guessing protection, the key that signs the login cookie |
| duplicator.py | Duplicator | copies a note or a whole folder with its pictures |
| pdf_document.py | PdfDocument | draws notes into a PDF (text, pictures, Hebrew, bookmarks) |
| exporter.py | Exporter | PDFs per folder / note / everything, zip with numbered folders |
| export_api.py | ExportApi | /api/export and /api/notes/{id}/pdf |
| picture_store.py | PictureStore | checks, saves and deletes picture files |
| type_repository.py | TypeRepository | folders nested up to 3 levels, unique names per level |
| note_repository.py | NoteRepository | notes and their pictures |
| types_api.py / notes_api.py | TypesApi / NotesApi | the API routes |
| site_routes.py | SiteRoutes | frontend files, uploads, openapi.yaml |
| transcript_repository.py | TranscriptRepository | transcripts and the full-text search (SQLite FTS5) |
| transcriber.py | Transcriber | link -> text: YouTube subtitles, or sound + Whisper, plus the text on the picture |
| screen_reader.py | ScreenReader | reads the text drawn on video frames (OCR, rapidocr) |
| transcript_worker.py | TranscriptWorker | background queue, one job at a time |
| transcripts_api.py | TranscriptsApi | /api/notes/{id}/transcript, /api/transcripts, /api/search |
| video_link.py | VideoLink | only YouTube and Facebook addresses are allowed |
| appointment_repository.py / appointments_api.py | AppointmentRepository, AppointmentsApi | meetings, time zones, what is due; the routes |
| mailer.py / reminder_worker.py | Mailer, ReminderWorker | reminder e-mails through any SMTP service (`docs/APPOINTMENTS.md`) |
| notes_app.py | NotesApp | builds everything, starts the server |

## Frontend code map (frontend/js)

main.js (start, taps), state.js (what is on screen), api.js (server calls), render.js (drawing),
editor.js (note sheet), inline.js (edit one field on a card or row), viewer.js (big view of one note), folders.js (folder manager), folderActions.js (rename / delete a folder), colors.js, confirm.js (Yes / No windows), theme.js (light / dark / auto), transcriptDialog.js (transcript window),
selectors.js, nav.js (select / zoom into a folder), dnd.js (drag and drop), clipboard.js (copy / paste), export.js (PDF export window), dom.js.

Desktop layout (window 720px and wider): one framed window with separate parts that scroll on their own:
left part 1 = folder tree (`sideTree.js`: counts, expand/collapse, "+ folder" for a main folder and
"+ sub-folder" on every level, double-click a folder to make it the main root, the "Main root" button goes back), left part 2 = color of the selected folder (`sideColor.js`),
`side.js` joins the two, right = search bar, breadcrumb and cards. Below 720px the phone layout with tabs is used.

## Notes

- Windows may ask to allow Python through the firewall the first time. Allow it on private networks.
- The computer must be on and running `python app.py` for the phone to reach it.
- To use it outside your home Wi-Fi, host it on a small server or use a private VPN such as Tailscale.


---

© 2026 Aleksey Karchev. All rights reserved, see [LICENSE](LICENSE).
