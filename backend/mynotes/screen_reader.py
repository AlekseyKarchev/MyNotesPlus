# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import logging
import re
import threading
from difflib import SequenceMatcher


class ScreenReader:
    """Reads the text that is drawn ON the picture of a video (titles, prices, links, captions burnt into the image).
    It looks at one frame every second or two, runs OCR (rapidocr, a small model that runs on the CPU, no system program needed)
    and keeps every line once, in the order it first appears."""

    MIN_SCORE = 0.85       # a line the OCR is less sure about is noise
    MIN_CHARS = 3
    SAME = 0.85            # two lines that look this much alike are the same line (the OCR reads a frame a little differently each time)
    EVERY_SECONDS = 1.5
    MAX_FRAMES = 120       # a long video is sampled less often, so the work stays about the same

    def __init__(self, config):
        self.config = config
        self._engines = None
        self._lock = threading.Lock()

    def enabled(self):
        return self.config.OCR != "off"

    def available(self):
        try:
            import rapidocr  # noqa: F401
            import av  # noqa: F401
            return True
        except ImportError:
            return False

    def read(self, path, duration=None):
        """video file -> text, one line per found line of text ("" if there is none)"""
        import av
        engines = self._load()
        step = max(self.EVERY_SECONDS, (duration or 0) / self.MAX_FRAMES)
        kept = []                      # [(normal form, line)]
        next_at = 0.0
        with av.open(path) as container:
            stream = container.streams.video[0]
            stream.thread_type = "AUTO"
            for frame in container.decode(stream):
                moment = float(frame.pts * stream.time_base) if frame.pts is not None else next_at
                if moment < next_at:
                    continue
                next_at = moment + step
                picture = frame.to_ndarray(format="bgr24")
                for engine in engines:
                    for line in self._lines(engine(picture)):
                        self._keep(kept, line)
        return "\n".join(line for _, line in kept)

    # ---- steps -----------------------------------------------------------
    def _load(self):
        with self._lock:
            if self._engines is None:
                from rapidocr import LangRec, RapidOCR
                logging.getLogger("RapidOCR").setLevel(logging.WARNING)
                self._engines = [RapidOCR(params={"Rec.lang_type": LangRec(name.strip())})
                                 for name in self.config.OCR_LANGS.split(",") if name.strip()]
            return self._engines

    def _lines(self, result):
        texts, scores = result.txts or (), result.scores or ()
        for text, score in zip(texts, scores):
            text = re.sub(r"\s+", " ", text).strip()
            if float(score) >= self.MIN_SCORE and len(text) >= self.MIN_CHARS and re.search(r"\w", text):
                yield text

    def _keep(self, kept, line):
        form = re.sub(r"\W+", "", line).lower()
        if not form:
            return
        for known, _ in kept:
            if known == form or SequenceMatcher(None, known, form).ratio() >= self.SAME:
                return
        kept.append((form, line))
