# MyNotesPlus requirements (updated December 2026)

The full, current description is `CLAUDE.md` and `README.md` in the project folder `~/cxDev/mine/MyNotesPlus/MyNotesPlus`. This file is the short list of what the user asked for.

## Purpose
"Save all my comments, notes, new information." Personal notes, data stays local (SQLite), also usable by a second person with their own account.
Used from Android and iPhone browsers (home-screen install) and from a computer.

## Asked for and built
- **Note:** title, folder, link, several pictures (slider), rich comment (bold, italic, underline, size), created date (read only), favorite heart, pin to the top, tags, history of changes (restore a version), trash with restore (30 days), templates (ready-made and own).
- **Folders:** nested folders (3 levels), one color per main folder (8 presets + custom), rename / delete (with Yes / No) / copy / drag and drop; All notes shows folder cards; an open folder shows its sub-folder cards; "close all open folders" button in the tree.
- **Views:** cards with picture sliders, rows (Type | Title | Link | pictures), full screen mode, phone layout with index tabs, desktop layout with a folder tree; light / dark ("day mode or dark mode", two buttons).
- **Search:** title, comment, tags, and the words said or written in a linked video.
- **Transcripts** of YouTube / Facebook links: subtitles or Whisper speech recognition, page description and comments, text drawn on the video (OCR), written / edited by hand, own window.
- **Appointments:** doctors, meetings ...: any type, date, time, address, phone, comments; reminder N minutes / hours / days before; message in the app; e-mail to ONE address (the user's Account), sent through a free SMTP service (Brevo); list and month calendar.
- **Accounts:** admin / user, private data per user, temporary passwords, /admin page. Hosting plan: free alwaysdata (docs/ALWAYSDATA-GUIDE.md).
- **PDF export** of a note, a folder or everything.
- **HTTPS at home:** the app serves https itself on port 5443 with a self-signed certificate (data/tls, made with openssl); the browser warns until the certificate is trusted (docs/HTTPS.md). `MYNOTES_LOCAL_TLS=0` gives plain http (tests, throw-away copies).
- **Docs:** README in English, Russian and Hebrew; the feature list is in them. Copyright of Aleksey Karchev in LICENSE, file headers and the page footer.

## User preferences
- Languages: English, Russian (often typed in Latin letters), Hebrew. Short messages, fast typing with typos: read for intent. Answer in Russian.
- Wants a plan with a recommendation before a big feature, then the work; clickable results he can try.
- Does not want to install extra software on the development computer; free services preferred.
- Every commit in his name, no Claude attribution; push only when asked. Public GitHub repo `AlekseyKarchev/MyNotesPlus`.
- He registers accounts himself (Brevo, Google ...); secrets are never sent through the chat.

## Ideas not built yet (ask before adding)
- Sharing a folder between two users, e-mail password reset, two-factor login
- Push messages when the app is closed (needs HTTPS and the app on the home screen); repeating appointments; several reminders per appointment
- JSON export / import, automatic backup
- Offline cache with a service worker (needs HTTPS)
