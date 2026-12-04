# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import glob
import json
import os
import re
import shutil
import tempfile
import threading

from .screen_reader import ScreenReader
from .video_link import VideoLink


class TranscriptError(Exception):
    """A problem we can explain to the user in one sentence."""


class Transcriber:
    """link -> (text, source, language). The text starts with what the video page says (title, author, description with its
    links, top comments) and then comes the speech of the video.

    1. YouTube: the subtitles that exist already (made by the author or by YouTube) are downloaded. Fast, no audio.
    2. Otherwise (Facebook, or a YouTube video without subtitles): the sound is downloaded and Whisper turns it into text
       on this computer (if MYNOTES_SPEECH is not "off").
    Needs the packages yt-dlp and faster-whisper (see requirements-transcripts.txt)."""

    LANGUAGE_ORDER = ("he", "iw", "ru", "en")

    def __init__(self, config):
        self.config = config
        self._model = None
        self._model_lock = threading.Lock()
        self.screen = ScreenReader(config)

    # ---- the public method -----------------------------------------------
    def run(self, link):
        platform = VideoLink.platform(link)
        if not platform:
            raise TranscriptError("Only YouTube and Facebook links can be transcribed")
        try:
            import yt_dlp
        except ImportError:
            raise TranscriptError("yt-dlp is not installed on the server (pip install yt-dlp)")
        url = VideoLink.normal(link)
        try:
            with yt_dlp.YoutubeDL(self._options(**self._comment_options())) as ydl:
                info = ydl.extract_info(url, download=False)
                if info.get("_type") == "playlist" or info.get("entries"):
                    raise TranscriptError("This link is a list of videos. Use a link to one video")
                self._check_length(info)
                found = self._captions(ydl, info) if platform == "youtube" else None
                problem = None
                try:
                    found = found or self._speech(url)
                except TranscriptError as error:
                    problem = error                      # the video may have no voice, but text on its picture
                screen = self._screen(url, info)
                if not found and not screen:
                    raise problem
                text, source, language = found or ("", "screen", "")
                return self._with_page_text(info, text, screen), source, language
        except TranscriptError:
            raise
        except yt_dlp.utils.DownloadError as error:
            raise TranscriptError(self._explain(str(error)))

    # ---- steps -----------------------------------------------------------
    def _options(self, **more):
        options = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 30, "retries": 2}
        if self.config.COOKIES_FILE and os.path.isfile(self.config.COOKIES_FILE):
            options["cookiefile"] = self.config.COOKIES_FILE
        options.update(more)
        return options

    def _comment_options(self):
        count = self.config.TRANSCRIBE_COMMENTS
        if count <= 0:
            return {}
        return {"getcomments": True, "extractor_args": {"youtube": {"max_comments": [f"{count},{count},0,0"], "comment_sort": ["top"]}}}

    @staticmethod
    def _clip(text, limit):
        text = re.sub(r"[ \t]+", " ", (text or "").replace("\r", "")).strip()
        return text if len(text) <= limit else text[:limit].rstrip() + "…"

    def _with_page_text(self, info, speech, screen=""):
        """Title, author, description (it holds the links) and top comments of the video page, then the speech."""
        parts = []
        title, author = self._clip(info.get("title"), 300), self._clip(info.get("uploader") or info.get("channel"), 120)
        description = self._clip(info.get("description"), 5000)
        if description and description[:30] in title:       # Facebook: the "title" is "32K reactions | the whole description"
            title = ""
        if title or author:
            parts.append("\n".join(x for x in (title, f"By: {author}" if author else "") if x))
        if description:
            parts.append("Description:\n" + description)
        comments = []
        for comment in (info.get("comments") or [])[: max(0, self.config.TRANSCRIBE_COMMENTS)]:
            body = self._clip(comment.get("text"), 600)
            if body:
                comments.append(f"- {self._clip(comment.get('author'), 60) or 'Someone'}: {body}")
        if comments:
            parts.append("Comments:\n" + "\n".join(comments))
        if screen:
            parts.append("On screen:\n" + screen)
        if speech:
            parts.append("Speech:\n" + speech)
        return "\n\n".join(parts)

    def _screen(self, url, info):
        """The text drawn on the picture of the video. Never fails the transcript: no text is better than no transcript."""
        if not self.screen.enabled() or not self.screen.available():
            return ""
        if (info.get("duration") or 0) / 60 > self.config.OCR_MAX_MINUTES:
            return ""
        try:
            import yt_dlp
            os.makedirs(self.config.TRANSCRIBE_WORK_DIR, exist_ok=True)
            folder = tempfile.mkdtemp(dir=self.config.TRANSCRIBE_WORK_DIR)
            try:
                options = self._options(outtmpl=os.path.join(folder, "video.%(ext)s"), format="worst[height>=360]/best[height<=720]/worst")
                with yt_dlp.YoutubeDL(options) as video:
                    video.download([url])
                files = glob.glob(os.path.join(folder, "video.*"))
                return self.screen.read(files[0], info.get("duration")) if files else ""
            finally:
                shutil.rmtree(folder, ignore_errors=True)      # the video is never kept
        except Exception:
            return ""

    def _check_length(self, info):
        minutes = (info.get("duration") or 0) / 60
        if minutes > self.config.TRANSCRIBE_MAX_MINUTES:
            raise TranscriptError(f"The video is {int(minutes)} min long. The limit is {self.config.TRANSCRIBE_MAX_MINUTES} min")

    def _pick_language(self, tracks, original):
        """tracks: {language: [formats]}. Prefer the language of the video, then Hebrew, Russian, English."""
        if not tracks:
            return None
        names = list(tracks)
        for name in names:                                    # YouTube marks the spoken language of automatic captions "xx-orig"
            if name.endswith("-orig"):
                return name
        wanted = [original] if original else []
        for name in wanted + list(self.LANGUAGE_ORDER):
            for candidate in names:
                if candidate == name or candidate.split("-")[0] == name:
                    return candidate
        return names[0] if len(names) <= 3 else None         # a long list of machine translations: do not guess

    def _captions(self, ydl, info):
        original = (info.get("language") or "").split("-")[0]
        for group, source in (("subtitles", "captions"), ("automatic_captions", "auto-captions")):
            tracks = info.get(group) or {}
            language = self._pick_language(tracks, original)
            if not language:
                continue
            formats = {f.get("ext"): f for f in tracks[language] if f.get("url")}
            for ext, parse in (("json3", self._parse_json3), ("vtt", self._parse_vtt)):
                if ext in formats:
                    try:
                        text = parse(ydl.urlopen(formats[ext]["url"]).read().decode("utf-8", "replace"))
                    except Exception:
                        continue
                    if text.strip():
                        return text, source, language.replace("-orig", "")
        return None

    @staticmethod
    def _parse_json3(raw):
        lines = []
        for event in json.loads(raw).get("events", []):
            line = "".join(seg.get("utf8", "") for seg in event.get("segs") or []).replace("\n", " ").strip()
            if line:
                lines.append(line)
        return Transcriber._join(lines)

    @staticmethod
    def _parse_vtt(raw):
        lines = []
        for line in raw.splitlines():
            line = line.strip()
            if not line or line == "WEBVTT" or "-->" in line or re.match(r"^(Kind|Language|NOTE|STYLE):?", line) or line.isdigit():
                continue
            line = re.sub(r"<[^>]+>", "", line).strip()      # <00:00:01.000><c>word</c> timing tags
            if line:
                lines.append(line)
        return Transcriber._join(lines)

    @staticmethod
    def _join(lines):
        """Automatic captions repeat the same words in the next line: drop a line that only repeats the previous one."""
        result = []
        for line in lines:
            if result and (line == result[-1] or result[-1].endswith(line)):
                continue
            if result and line.startswith(result[-1]):
                result[-1] = line
                continue
            result.append(line)
        return " ".join(result)

    def _speech(self, url):
        if self.config.SPEECH == "off":
            raise TranscriptError("This video has no subtitles, and speech recognition is switched off on this server")
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise TranscriptError("faster-whisper is not installed (pip install faster-whisper)")
        os.makedirs(self.config.TRANSCRIBE_WORK_DIR, exist_ok=True)
        folder = tempfile.mkdtemp(dir=self.config.TRANSCRIBE_WORK_DIR)
        try:
            import yt_dlp
            with yt_dlp.YoutubeDL(self._options(outtmpl=os.path.join(folder, "audio.%(ext)s"), format="bestaudio/best")) as audio:
                audio.download([url])
            files = glob.glob(os.path.join(folder, "audio.*"))
            if not files:
                raise TranscriptError("Could not download the sound of this video")
            model = self._load_model(WhisperModel)
            segments, info = model.transcribe(self._decode(files[0]), vad_filter=True, beam_size=5)
            text = "\n".join(line for line in (segment.text.strip() for segment in segments) if line)   # one line per phrase
            if not text:
                raise TranscriptError("No speech was found in this video")
            return text, "speech", info.language
        finally:
            shutil.rmtree(folder, ignore_errors=True)              # the audio is never kept

    @staticmethod
    def _decode(path):
        """Sound file -> 16 kHz mono numbers for Whisper. Done here because faster-whisper's own reader breaks with new PyAV."""
        import av
        import numpy
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
        chunks = []
        with av.open(path) as container:
            for frame in container.decode(audio=0):
                for piece in resampler.resample(frame):
                    chunks.append(piece.to_ndarray().reshape(-1))
            for piece in resampler.resample(None):
                chunks.append(piece.to_ndarray().reshape(-1))
        if not chunks:
            raise TranscriptError("This video has no sound")
        return numpy.concatenate(chunks).astype(numpy.float32) / 32768.0

    def _load_model(self, model_class):
        with self._model_lock:
            if self._model is None:
                self._model = model_class(self.config.WHISPER_MODEL, device="cpu", compute_type="int8")
            return self._model

    @staticmethod
    def _explain(message):
        message = re.sub(r"\x1b\[[0-9;]*m", "", message)
        lowered = message.lower()
        if "login" in lowered or "log in" in lowered or "cookies" in lowered or "private" in lowered or "sign in" in lowered:
            return "The video is private or needs a login. Add a cookies file (MYNOTES_COOKIES), see docs/TRANSCRIPTS.md"
        if "unavailable" in lowered or "not available" in lowered or "removed" in lowered:
            return "The video is not available"
        if "unsupported url" in lowered:
            return "This link is not a video"
        return message.replace("ERROR: ", "").strip()[:240] or "Could not read this video"
