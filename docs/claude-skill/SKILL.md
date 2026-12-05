---
name: mynotesplus
description: Build, extend, fix, restyle or redeploy MyNotesPlus, Aleksey's personal notes app (Python + Flask + SQLite + vanilla JS, mobile-first for Android and iPhone, accounts, nested folders, PDF export, video transcripts, appointments with e-mail reminders). Use whenever the user mentions MyNotesPlus, "my notes site", notes with title/folder/link/pictures/comments, tags, pin, templates, trash, history, favorites, appointments or reminders, transcripts of YouTube/Facebook links, folders and sub-folders with colors (Bursa, AI, Родители, Рецепты), the notes board for the phone, or asks to add a feature, change the design, host it (alwaysdata), back it up, or commit / push it, even if they do not name the app. Holds the requirements, the rules of the project and the testing routine. The source code is the project folder, NOT a bundled copy.
---

# MyNotesPlus

A personal notes app (Aleksey), used mostly from an Android phone and an iPhone, also from a computer. It exists, works and is big.
**The source of truth is the project folder `~/cxDev/mine/MyNotesPlus/MyNotesPlus` (git, remote `AlekseyKarchev/MyNotesPlus`).**
The folder `assets/MyNotesPlus/` inside this skill is the very first single-file version (app.py + one template). It is OLD: never start from it, never copy it over the project.

## Start here
1. Read `CLAUDE.md` in the project folder (code map, data model, rules, every feature with its decisions) and `README.md`.
2. Read `references/requirements.md` for what the user asked for and how they like to work.
3. Edit the project files in place, keep the structure, then test (see "Testing") before saying it is done.
4. Docs of the bigger features: `docs/TRANSCRIPTS.md`, `docs/APPOINTMENTS.md`, `docs/NOTES-FEATURES.md`, `docs/ALWAYSDATA-GUIDE.md` (hosting, Russian).

## Stack and layout
- Backend `backend/` (Flask, SQLite, one small class per file in `backend/mynotes/`, API contract `backend/openapi.yaml`), frontend `frontend/` (one page, ES modules, no build step, no CDN, CSP blocks inline scripts),
  data in `data/` (notes.db, uploads/, mail.env: never in git).
- Run: `cd backend && ../.venv/bin/python app.py` (https, port 5443; the certificate is self-signed, `curl -k`). Use `.venv/bin/python -m pip` (the pip script has a stale path). Tests: `cd backend && ../.venv/bin/python -m unittest discover -s tests -t .`

## What exists (keep working)
Accounts (admin / user, private data per user, login, /admin page); notes (title, folder, link, several pictures, rich comment, created date, favorite heart, pin, tags, history of 20 versions, trash 30 days, templates);
folders and sub-folders (3 levels, one color per main folder, rename / delete / copy / drag and drop; All notes shows folder cards, an open folder shows its sub-folder cards); search (also words said or written in a linked video);
transcripts of YouTube / Facebook links (yt-dlp, Whisper, OCR of video frames); appointments (any type, date, time, address, phone, reminder in minutes / hours / days, in-app message, e-mail through SMTP, list and month grid);
PDF export; dark / day theme with two buttons; Hebrew, Russian, English (`dir="auto"`); installable on the phone home screen; README in English, Russian and Hebrew.

## Rules of the project (always)
- Python stays simple and object-oriented, small classes, no ORM, no frameworks beyond Flask. Frontend stays vanilla JS modules.
- Mobile first: 16px inputs, bottom-sheet dialogs, tap targets of 40px, safe-area padding. Check phone width (390x844) and desktop (1200x760), light and dark.
- The server never trusts types (`is_id`, JSON must be an object, text must be text: a bad request is a 400, never a 500). Every repository is scoped by `user_id`; other people's ids answer 404.
- Every delete asks "Are you sure you want to delete <name>?" with Yes / No (`confirmDelete`).
- Keep `backend/openapi.yaml`, the three READMEs and `CLAUDE.md` in step with every change. New files carry the header `Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.`
- Secrets never go to git, chat or logs: `data/`, `mail.env` (SMTP password), cookies files. Do not read or print them; tell the user to edit them (the user's settings may deny access to `data/mail.env`: do not work around it).
- The app speaks https itself (self-signed, port 5443). Throw-away test copies use `MYNOTES_LOCAL_TLS=0`; the real one is checked with `curl -k`; in the browser tool the certificate warning must be accepted first.
- E-mail: Brevo SMTP is what works from the user's machine (Gmail drops the login there). The recipient address lives in the user's Account (`users.email`), the sender in `data/mail.env`.

## Git (the user's instruction: always)
- Commit and push only when the user says so. Commits are made in the USER's name: `git -c user.name="AlekseyKarchev" -c user.email="Aleksey.Karchev@gmail.com" commit`.
- NO `Co-Authored-By`, no "Claude" or "Generated with" lines in commit messages or PR text, even if a default says to add them.
- The repo is public: check that nothing from `data/` or any secret is staged (`git status`) before committing.

## Testing (every time)
1. `unittest` (above). Add tests for new backend behavior in `backend/tests/` (fake mailer / transcriber, no network).
2. Browser: start a throw-away copy on another port with a temp data folder (`MYNOTES_DATA_DIR=$(mktemp -d) PORT=5071 HOST=127.0.0.1 MYNOTES_LOCAL_TLS=0 python app.py`), drive it with the browser tool at 390x844 and 1200x760, no console errors. Kill it, restart the real app on 5001.
3. Never test against the real `data/notes.db` except for reading; never leave test data behind.

## Working with this user
- Writes Russian in Latin letters (translit), English and sometimes Hebrew: read for intent; ANSWER IN RUSSIAN, short and practical. He is a QA engineer who knows Python.
- For a bigger new feature give a short plan with a recommendation first; for small asks just do it and report what changed, what is not done, and whether it is committed.
- Say honestly what could not be verified (a real SMTP service, the real host) and what the user must do himself (registrations, passwords, files with secrets).
