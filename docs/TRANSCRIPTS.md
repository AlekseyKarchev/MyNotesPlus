# Transcripts of YouTube and Facebook links

A note with a YouTube or Facebook link gets a **speech bubble** button. Tap it and the app makes a text of what is said in
the video. Then the **search box also finds words from the video**, and the found fragment is shown under the note.

## How the text is made
1. **YouTube with subtitles** (the author's or YouTube's automatic ones): the subtitles are downloaded. 2 seconds, no sound.
2. **Everything else** (Facebook, or YouTube without subtitles): the sound is downloaded and **Whisper** turns it into text
   on this computer. About 1 minute of work per 5-10 minutes of video on a Mac (model `small`). The sound file is deleted at once.

The job runs in the background. The button pulses while it waits, and a message appears when it is ready. You can keep working.

## What is in the text
1. title and author of the video, 2. its **description with all links**, 3. the **top comments** (YouTube; Facebook does not give them),
4. **On screen:** the text drawn on the picture of the video (titles, prices, links, burnt-in captions). The app takes a frame every 1.5 s, reads it with OCR (`rapidocr`, on the CPU) and keeps every line once. The video file is deleted at once.
5. **Speech:** what is said, one line per phrase.
A video with no voice but with text on the screen still gets a transcript (source "text on screen").
Notes made before this change keep their old text: tap "Transcribe again".

## Install (once, on the computer that runs the app)
    cd ~/cxDev/mine/MyNotesPlus/MyNotesPlus
    .venv/bin/python -m pip install -r backend/requirements-transcripts.txt

The first Whisper run downloads the model (about 500 MB, needs internet, then it is kept).
Without these packages the app works as before and the button answers "yt-dlp is not installed".

## Settings (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `MYNOTES_SPEECH` | `local` | `local` = Whisper on this computer, `off` = only YouTube subtitles (set to `off` by `wsgi.py` on the free host: too little memory) |
| `MYNOTES_WHISPER_MODEL` | `small` | `tiny`, `base`, `small`, `medium`: bigger is more exact (better for Hebrew) and slower |
| `MYNOTES_OCR` | `local` | `local` = read the text on the picture, `off` = do not (set to `off` by `wsgi.py` on the free host) |
| `MYNOTES_OCR_LANGS` | `ch` | OCR models, comma separated: `ch` (Chinese + English letters and digits), `cyrillic`, `japan`, `korean`, `latin`, `arabic`, e.g. `ch,cyrillic`. Each one adds work. Hebrew has no model |
| `MYNOTES_OCR_MAX_MINUTES` | `10` | longer videos are not read frame by frame |
| `MYNOTES_COOKIES` | empty | path to a `cookies.txt` of your browser login, for private Facebook videos or "confirm you are not a bot" on YouTube |
| `MYNOTES_TRANSCRIBE_COMMENTS` | `20` | how many top comments are added (0 = none) |
| `MYNOTES_TRANSCRIBE_MAX_MINUTES` | `120` | longer videos are refused |

Example: `MYNOTES_WHISPER_MODEL=medium python app.py`.

## The text field
In the note form (Edit note) there is a **Transcript** field. When a transcript is ready the text appears there by itself, even if the form
is already open. You can correct it, or paste your own text (also for a note without a link); it is saved with the note and searched too.
Text written by hand is kept when the link is changed. Empty the field and save to delete the transcript.

## The transcript in its own window
Tap the speech-bubble button of a note (or "Open in a window" in the note form and in the big view) to open the text on its own:
read it, click its links, **Edit** or **Write text**, **Copy**, **Transcribe again**, delete. The searched words are marked.

## Rules
- Only links to YouTube and Facebook are opened (checked by the host name). Any other address is refused.
- A transcript belongs to its link: **changing the link deletes the transcript**.
- Every user sees only their own transcripts and search hits.
- Private Facebook videos (friends only, groups) need cookies; the app says so when it cannot open a video.
- Facebook and YouTube can change their pages; if downloading stops working, update the downloader:
  `.venv/bin/python -m pip install -U yt-dlp`.
- Respect the rules of the sites and the rights of the authors: this is for your own notes.

## API
`POST/GET/PUT/DELETE /api/notes/{id}/transcript`, `GET /api/transcripts`, `GET /api/search?q=` (see `backend/openapi.yaml`).

## Tests
    cd backend && ../.venv/bin/python -m unittest discover -s tests -t . -v
