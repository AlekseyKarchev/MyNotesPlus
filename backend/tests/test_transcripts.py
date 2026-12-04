# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Transcripts and their search. Run from the backend folder:  python -m unittest discover -s tests -t . -v
A fake Transcriber is used, so no network and no Whisper are needed."""
import os
import tempfile
import time
import unittest

from mynotes.config import Config
from mynotes.notes_app import NotesApp
from mynotes.screen_reader import ScreenReader
from mynotes.transcriber import TranscriptError, Transcriber
from mynotes.user_repository import UserRepository
from mynotes.video_link import VideoLink


class FakeTranscriber:
    def __init__(self):
        self.texts = {}

    def run(self, link):
        if "bad" in link:
            raise TranscriptError("The video is not available")
        return self.texts.get(link, "hello world from the video"), "auto-captions", "en"


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

        class Cfg(Config):
            DATA_DIR = self.folder.name
            DB_FILE = os.path.join(self.folder.name, "notes.db")
            UPLOAD_DIR = os.path.join(self.folder.name, "uploads")
            SECRET_FILE = os.path.join(self.folder.name, "secret.key")
        self.fake = FakeTranscriber()
        self.app = NotesApp(Cfg)
        self.app.worker.transcriber = self.fake
        self.client = self.app.web.test_client()

    def tearDown(self):
        self.folder.cleanup()

    def folder_id(self, client):
        return client.get("/api/data").get_json()["types"][0]["id"]

    def note(self, link="https://www.youtube.com/watch?v=abc", client=None, title="T"):
        client = client or self.client
        reply = client.post("/api/notes", data={"title": title, "type_id": self.folder_id(client), "link": link, "comment": ""})
        return reply.get_json()["id"]

    def wait(self, note_id, client=None):
        client = client or self.client
        for _ in range(100):
            reply = client.get(f"/api/notes/{note_id}/transcript")
            if reply.status_code == 200 and reply.get_json()["status"] in ("done", "error"):
                return reply.get_json()
            time.sleep(0.05)
        self.fail("the transcript did not finish")

    def make(self, note_id, client=None):
        (client or self.client).post(f"/api/notes/{note_id}/transcript")
        return self.wait(note_id, client)

    def test_make_read_and_search(self):
        note = self.note()
        self.assertEqual(self.client.post(f"/api/notes/{note}/transcript").status_code, 202)
        done = self.wait(note)
        self.assertEqual((done["status"], done["source"], done["language"]), ("done", "auto-captions", "en"))
        hits = self.client.get("/api/search?q=wor").get_json()["hits"]      # the beginning of a word is enough
        self.assertEqual([h["note_id"] for h in hits], [note])
        self.assertIn("\x02", hits[0]["snippet"])
        self.assertEqual(self.client.get("/api/search?q=nothinghere").get_json()["hits"], [])
        self.assertEqual(self.client.get("/api/search?q=").get_json()["hits"], [])
        self.assertEqual(self.client.get("/api/search", query_string={"q": '" OR *'}).get_json()["hits"], [])   # no FTS syntax
        listed = self.client.get("/api/data").get_json()["notes"][0]["transcript"]
        self.assertEqual(listed["status"], "done")
        self.assertNotIn("text", listed)                                      # the lists never carry the long text

    def test_hebrew_and_russian_search(self):
        self.fake.texts["https://youtu.be/he"] = "שלום עולם זה סרטון"
        self.fake.texts["https://youtu.be/ru"] = "Привет мир это видео"
        a, b = self.note("https://youtu.be/he"), self.note("https://youtu.be/ru")
        self.make(a)
        self.make(b)
        self.assertEqual([h["note_id"] for h in self.client.get("/api/search", query_string={"q": "עולם"}).get_json()["hits"]], [a])
        self.assertEqual([h["note_id"] for h in self.client.get("/api/search", query_string={"q": "приве"}).get_json()["hits"]], [b])

    def test_errors_and_rules(self):
        self.assertEqual(self.client.post("/api/notes/9999/transcript").status_code, 404)
        self.assertEqual(self.client.post(f"/api/notes/{self.note('')}/transcript").status_code, 400)
        self.assertEqual(self.client.post(f"/api/notes/{self.note('https://example.com/a')}/transcript").status_code, 400)
        failed = self.make(self.note("https://www.youtube.com/watch?v=bad"))
        self.assertEqual((failed["status"], failed["error"]), ("error", "The video is not available"))
        self.assertEqual(self.client.get("/api/search?q=video").get_json()["hits"], [])

    def test_link_change_deletes_transcript(self):
        note = self.note()
        self.make(note)
        self.client.patch(f"/api/notes/{note}", json={"title": "new title"})              # other fields keep it
        self.assertEqual(self.client.get(f"/api/notes/{note}/transcript").status_code, 200)
        self.client.patch(f"/api/notes/{note}", json={"link": "https://youtu.be/other"})
        self.assertEqual(self.client.get(f"/api/notes/{note}/transcript").status_code, 404)
        self.assertEqual(self.client.get("/api/search?q=hello").get_json()["hits"], [])
        self.make(note)                                                                    # and the whole-form edit does the same
        self.client.put(f"/api/notes/{note}", data={"title": "x", "type_id": self.folder_id(self.client), "link": "https://youtu.be/third", "comment": ""})
        self.assertEqual(self.client.get(f"/api/notes/{note}/transcript").status_code, 404)

    def test_delete_note_and_transcript_clean_the_index(self):
        a, b = self.note(), self.note()
        self.make(a)
        self.make(b)
        self.client.delete(f"/api/notes/{a}")
        self.assertEqual([h["note_id"] for h in self.client.get("/api/search?q=hello").get_json()["hits"]], [b])
        self.client.delete(f"/api/notes/{b}/transcript")
        self.assertEqual(self.client.get("/api/search?q=hello").get_json()["hits"], [])
        self.assertEqual(self.app.worker.db.rows("SELECT count(*) AS c FROM transcript_index")[0]["c"], 1)     # a is in the trash: kept for a restore
        self.client.delete(f"/api/trash/{a}")                                                                   # gone for good
        self.assertEqual(self.app.worker.db.rows("SELECT count(*) AS c FROM transcript_index")[0]["c"], 0)

    def test_users_do_not_see_each_other(self):
        repo = UserRepository(self.app.worker.db)
        repo.add("anna", "Anna", "user", "Anna-pass-1234", False)
        repo.add("boris", "Boris", "user", "Boris-pass-1234", False)
        anna, boris = self.app.web.test_client(), self.app.web.test_client()
        for client, name, password in ((anna, "anna", "Anna-pass-1234"), (boris, "boris", "Boris-pass-1234")):
            self.assertEqual(client.post("/api/login", json={"username": name, "password": password}).status_code, 200)
            self.assertEqual(client.post("/api/types", json={"name": "F", "color": "#378ADD"}).status_code, 201)
        note = self.note(client=anna)
        self.make(note, anna)
        self.assertEqual(boris.get("/api/search?q=hello").get_json()["hits"], [])
        self.assertEqual(boris.get(f"/api/notes/{note}/transcript").status_code, 404)
        self.assertEqual(boris.post(f"/api/notes/{note}/transcript").status_code, 404)
        self.assertEqual(boris.delete(f"/api/notes/{note}/transcript").status_code, 404)
        self.assertEqual(boris.get("/api/transcripts").get_json()["transcripts"], {})
        self.assertEqual(anna.get("/api/search?q=hello").get_json()["hits"][0]["note_id"], note)
        self.assertEqual(anna.get(f"/api/notes/{note}/transcript").status_code, 200)

    def test_text_written_by_hand(self):
        note = self.note("")                                                               # no link at all
        self.assertEqual(self.client.put(f"/api/notes/{note}/transcript", json={"text": "  my own words  "}).status_code, 200)
        self.assertEqual(self.client.get(f"/api/notes/{note}/transcript").get_json()["text"], "my own words")
        self.assertEqual(self.client.get("/api/search?q=words").get_json()["hits"][0]["note_id"], note)
        self.client.put(f"/api/notes/{note}/transcript", json={"text": "other text"})      # replaces, the old text is not found
        self.assertEqual(self.client.get("/api/search?q=words").get_json()["hits"], [])
        self.client.patch(f"/api/notes/{note}", json={"link": "https://youtu.be/x"})        # hand-written text survives a link change
        self.assertEqual(self.client.get(f"/api/notes/{note}/transcript").get_json()["source"], "manual")
        for bad in ({}, {"text": 5}, {"text": "   "}, {"text": "x" * 500_001}):
            self.assertEqual(self.client.put(f"/api/notes/{note}/transcript", json=bad).status_code, 400)
        self.assertEqual(self.client.put("/api/notes/9999/transcript", json={"text": "a"}).status_code, 404)
        self.app.worker.db.run("UPDATE transcripts SET status = 'working' WHERE note_id = ?", (note,))
        self.assertEqual(self.client.put(f"/api/notes/{note}/transcript", json={"text": "late"}).status_code, 409)

    def test_restart_queues_unfinished_again(self):
        note = self.note()
        self.app.worker.db.run("INSERT INTO transcripts (note_id, status) VALUES (?, 'working')", (note,))
        self.app.worker.start()
        self.assertEqual(self.wait(note)["status"], "done")


class PageTextTests(unittest.TestCase):
    def test_title_description_links_comments_then_speech(self):
        info = {"title": "Trip to Japan", "uploader": "Anna", "description": "Map: https://maps.example/x\nBuy: https://shop.example/y",
                "comments": [{"author": "Bob", "text": "Great video!"}, {"author": "Eve", "text": ""}]}
        text = Transcriber(Config)._with_page_text(info, "we are in Tokyo")
        self.assertEqual(text, "Trip to Japan\nBy: Anna\n\nDescription:\nMap: https://maps.example/x\nBuy: https://shop.example/y\n\n"
                               "Comments:\n- Bob: Great video!\n\nSpeech:\nwe are in Tokyo")
        self.assertEqual(Transcriber(Config)._with_page_text({}, "only speech"), "Speech:\nonly speech")
        self.assertEqual(Transcriber(Config)._with_page_text({}, "", "4 hotels\n$76/night"), "On screen:\n4 hotels\n$76/night")
        facebook = {"title": "32K reactions | You are done with teachers who only teach Japanese. More", "uploader": "Sensei",
                    "description": "You are done with teachers who only teach Japanese.\nMore"}
        self.assertTrue(Transcriber(Config)._with_page_text(facebook, "x").startswith("By: Sensei\n\nDescription:"))
        long = Transcriber(Config)._with_page_text({"description": "x" * 9000}, "s")
        self.assertLess(len(long), 5200)

class ScreenReaderTests(unittest.TestCase):
    def test_keeps_each_line_once_even_when_the_ocr_reads_it_a_little_differently(self):
        reader = ScreenReader(Config)
        kept = []
        for line in ("2.Showa Hotel Tachikawa", "$76/night", "2.Showa Hotel Tachikawa", "2.Showa Hotel Tachikawa!", "$76/night", "3.Grand Prince"):
            reader._keep(kept, line)
        self.assertEqual([line for _, line in kept], ["2.Showa Hotel Tachikawa", "$76/night", "3.Grand Prince"])

    def test_noise_is_dropped(self):
        class Result:
            txts = ["Hello world", "ab", "...", "unsure text"]
            scores = [0.99, 0.99, 0.99, 0.5]
        self.assertEqual(list(ScreenReader(Config)._lines(Result)), ["Hello world"])


class LinkAndParserTests(unittest.TestCase):
    def test_only_youtube_and_facebook(self):
        ok = ["https://www.youtube.com/watch?v=1", "youtu.be/abc", "https://m.facebook.com/x/videos/1", "https://fb.watch/abc/",
              "https://web.facebook.com/watch/?v=1"]
        no = ["https://example.com", "http://localhost:5001/", "http://127.0.0.1/x", "file:///etc/passwd",
              "https://youtube.com.evil.com/x", "https://evilyoutube.com/x", "https://youtube.com@evil.com/", "ftp://youtube.com/x",
              "https://www.youtube.com:8080/x", ""]
        for link in ok:
            self.assertIsNotNone(VideoLink.platform(link), link)
        for link in no:
            self.assertIsNone(VideoLink.platform(link), link)

    def test_vtt_and_json3_parsers(self):
        vtt = ("WEBVTT\nKind: captions\nLanguage: en\n\n00:00:00.000 --> 00:00:02.000\nHello <00:00:00.500><c>there</c>\n\n"
               "00:00:02.000 --> 00:00:03.000\nHello there\nmy friend\n")
        self.assertEqual(Transcriber._parse_vtt(vtt), "Hello there my friend")
        raw = '{"events":[{"segs":[{"utf8":"One "},{"utf8":"two"}]},{"tStartMs":1},{"segs":[{"utf8":"\\n"}]},{"segs":[{"utf8":"three"}]}]}'
        self.assertEqual(Transcriber._parse_json3(raw), "One two three")


if __name__ == "__main__":
    unittest.main()
