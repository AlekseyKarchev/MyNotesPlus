# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import queue
import threading

from .transcriber import TranscriptError
from .transcript_repository import TranscriptRepository


class TranscriptWorker:
    """One background thread that makes the transcripts one after another (Whisper is heavy).
    Jobs that a restart interrupted are queued again when the app starts."""

    def __init__(self, db, transcriber):
        self.db = db
        self.transcriber = transcriber
        self.jobs = queue.Queue()
        self.thread = None
        self.lock = threading.Lock()

    def start(self):
        for user_id, note_id in TranscriptRepository(self.db).unfinished():
            self.submit(user_id, note_id)

    def submit(self, user_id, note_id):
        self.jobs.put((user_id, note_id))
        with self.lock:
            if not self.thread or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._loop, name="transcripts", daemon=True)
                self.thread.start()

    def _loop(self):
        while True:
            try:
                user_id, note_id = self.jobs.get(timeout=30)
            except queue.Empty:
                return                                         # nothing to do: the thread ends, the next job starts a new one
            try:
                self._work(TranscriptRepository(self.db, user_id), note_id)
            except Exception:                                  # a broken job must never stop the queue
                pass

    def _work(self, repository, note_id):
        state = repository.get(note_id)
        link = repository.link_of(note_id)
        if not state or state["status"] not in TranscriptRepository.ACTIVE or not link:
            return                                             # deleted or changed while waiting
        repository.start(note_id)
        try:
            text, source, language = self.transcriber.run(link)
        except TranscriptError as error:
            message, result = str(error), None
        except Exception as error:                             # unknown problem: say something short, no stack trace to the page
            message, result = f"Could not transcribe: {type(error).__name__}", None
        else:
            message, result = "", (text, source, language)
        if repository.link_of(note_id) != link:
            return                                             # the link was edited meanwhile: the old result is not valid
        if result:
            repository.save_text(note_id, *result)
        else:
            repository.save_error(note_id, message)
