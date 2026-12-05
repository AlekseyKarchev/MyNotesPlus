# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Tags, pinned notes, the trash, the history of a note and templates."""
import io
import os
import tempfile
import unittest

from mynotes.config import Config
from mynotes.notes_app import NotesApp
from mynotes.tag_cleaner import TagCleaner
from mynotes.user_repository import UserRepository

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa7\x9a\xa0\xa0\x00\x00\x00\x00IEND\xaeB`\x82")


class NoteFeatureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

        class Cfg(Config):
            DATA_DIR = self.folder.name
            DB_FILE = os.path.join(self.folder.name, "notes.db")
            UPLOAD_DIR = os.path.join(self.folder.name, "uploads")
            SECRET_FILE = os.path.join(self.folder.name, "secret.key")
        self.cfg = Cfg
        self.app = NotesApp(Cfg)
        self.client = self.app.web.test_client()
        self.type_id = self.client.get("/api/data").get_json()["types"][0]["id"]

    def tearDown(self):
        self.folder.cleanup()

    def add(self, title="N", client=None, **more):
        data = {"title": title, "type_id": self.type_id, "link": "", "comment": "", **more}
        return (client or self.client).post("/api/notes", data=data).get_json()["id"]

    def notes(self, client=None):
        return (client or self.client).get("/api/data").get_json()["notes"]

    # ---- tags --------------------------------------------------------------
    def test_tag_cleaner(self):
        self.assertEqual(TagCleaner.clean("#Trip, trip , Food  &  Wine,, "), ["trip", "food & wine"])
        self.assertEqual(TagCleaner.clean(["A", "a", 5, None, "b" * 50]), ["a", "b" * 30])
        self.assertEqual(len(TagCleaner.clean(",".join(str(i) for i in range(30)))), 10)
        self.assertEqual(TagCleaner.clean({"x": 1}), [])

    def test_tags_are_saved_changed_counted_and_copied(self):
        note = self.add(tags="Japan, food")
        self.assertEqual(self.notes()[0]["tags"], ["food", "japan"])
        self.client.put(f"/api/notes/{note}", data={"title": "N", "type_id": self.type_id, "link": "", "comment": "", "tags": "japan,hotel"})
        self.assertEqual(self.notes()[0]["tags"], ["hotel", "japan"])
        self.client.put(f"/api/notes/{note}", data={"title": "N2", "type_id": self.type_id, "link": "", "comment": ""})      # no tags field: unchanged
        self.assertEqual(self.notes()[0]["tags"], ["hotel", "japan"])
        self.assertEqual(self.client.patch(f"/api/notes/{note}", json={"tags": ["x", "y"]}).status_code, 200)
        self.assertEqual(self.client.patch(f"/api/notes/{note}", json={"tags": 5}).status_code, 400)
        self.assertEqual(self.notes()[0]["tags"], ["x", "y"])
        counts = {t["tag"]: t["count"] for t in self.client.get("/api/data").get_json()["tags"]}
        self.assertEqual(counts, {"x": 1, "y": 1})
        copy = self.client.post(f"/api/notes/{note}/copy", json={"type_id": self.type_id}).get_json()["id"]
        self.assertEqual([n for n in self.notes() if n["id"] == copy][0]["tags"], ["x", "y"])

    # ---- pin -----------------------------------------------------------------
    def test_pin(self):
        note = self.add()
        self.assertFalse(self.notes()[0]["pinned"])
        self.assertTrue(self.client.patch(f"/api/notes/{note}", json={"pinned": True}).get_json()["note"]["pinned"])
        self.assertEqual(self.client.patch(f"/api/notes/{note}", json={"pinned": "yes"}).status_code, 400)
        self.assertFalse(self.client.patch(f"/api/notes/{note}", json={"pinned": False}).get_json()["note"]["pinned"])

    # ---- trash -----------------------------------------------------------------
    def test_trash_restore_and_delete_forever(self):
        keep = self.add("keep")
        note = self.add("picture", pictures=(io.BytesIO(PNG), "a.png"))
        files = os.listdir(self.cfg.UPLOAD_DIR)
        self.assertEqual(len(files), 1)
        self.client.patch(f"/api/notes/{note}", json={"pinned": True})
        self.assertEqual(self.client.delete(f"/api/notes/{note}").status_code, 200)
        self.assertEqual([n["id"] for n in self.notes()], [keep])                                 # gone from the list
        self.assertEqual(os.listdir(self.cfg.UPLOAD_DIR), files)                                  # the picture stays for a restore
        trash = self.client.get("/api/trash").get_json()
        self.assertEqual([n["id"] for n in trash["notes"]], [note])
        self.assertEqual(self.client.get("/api/data").get_json()["trash_count"], 1)
        self.assertEqual(self.client.delete(f"/api/notes/{note}").status_code, 404)               # already deleted
        self.assertEqual(self.client.post(f"/api/notes/{note}/restore").status_code, 200)
        restored = [n for n in self.notes() if n["id"] == note][0]
        self.assertEqual((len(restored["pictures"]), restored["pinned"]), (1, False))
        self.client.delete(f"/api/notes/{note}")
        self.assertEqual(self.client.delete(f"/api/trash/{keep}").status_code, 404)               # a note that is not in the trash cannot go
        self.assertEqual(self.client.delete(f"/api/trash/{note}").status_code, 200)               # for good, with its picture
        self.assertEqual(os.listdir(self.cfg.UPLOAD_DIR), [])
        self.assertEqual(self.client.get("/api/trash").get_json()["notes"], [])

    def test_empty_trash_and_old_notes_go(self):
        a, b = self.add("a"), self.add("b")
        self.client.delete(f"/api/notes/{a}")
        self.client.delete(f"/api/notes/{b}")
        db = self.app.worker.db
        db.run("UPDATE notes SET deleted_at = datetime('now', '-31 days') WHERE id = ?", (a,))
        self.assertEqual([n["id"] for n in self.client.get("/api/trash").get_json()["notes"]], [b])      # a was older than 30 days
        self.assertEqual(self.client.delete("/api/trash").status_code, 200)
        self.assertEqual(self.client.get("/api/trash").get_json()["notes"], [])

    def test_deleting_a_folder_also_removes_its_trash(self):
        folder = self.client.post("/api/types", json={"name": "Temp", "color": "#378ADD"}).get_json()["id"]
        note = self.client.post("/api/notes", data={"title": "x", "type_id": folder, "link": "", "comment": "", "pictures": (io.BytesIO(PNG), "a.png")}).get_json()["id"]
        self.client.delete(f"/api/notes/{note}")
        self.assertEqual(self.client.delete(f"/api/types/{folder}").status_code, 200)
        self.assertEqual(self.client.get("/api/trash").get_json()["notes"], [])
        self.assertEqual(os.listdir(self.cfg.UPLOAD_DIR), [])                                       # no picture file is left behind

    # ---- history ------------------------------------------------------------------
    def test_history_and_restore_of_a_version(self):
        note = self.add("first", comment="<b>one</b>")
        self.assertEqual(self.client.get(f"/api/notes/{note}/versions").get_json()["versions"], [])
        self.client.put(f"/api/notes/{note}", data={"title": "second", "type_id": self.type_id, "link": "", "comment": "two"})
        self.client.patch(f"/api/notes/{note}", json={"comment": "three"})
        self.client.patch(f"/api/notes/{note}", json={"favorite": True})                           # not a text change: no new version
        versions = self.client.get(f"/api/notes/{note}/versions").get_json()["versions"]
        self.assertEqual([(v["title"], v["comment"]) for v in versions], [("second", "two"), ("first", "<b>one</b>")])
        first = versions[-1]["id"]
        self.assertEqual(self.client.post(f"/api/notes/{note}/versions/{first}/restore").status_code, 200)
        now = self.notes()[0]
        self.assertEqual((now["title"], now["comment"]), ("first", "<b>one</b>"))
        self.assertEqual(len(self.client.get(f"/api/notes/{note}/versions").get_json()["versions"]), 3)    # "three" is kept too
        self.assertEqual(self.client.post(f"/api/notes/{note}/versions/9999/restore").status_code, 404)

    def test_history_is_limited(self):
        note = self.add("t0")
        for i in range(1, 30):
            self.client.patch(f"/api/notes/{note}", json={"title": f"t{i}"})
        self.assertEqual(len(self.client.get(f"/api/notes/{note}/versions").get_json()["versions"]), 20)

    # ---- templates ------------------------------------------------------------------
    def test_templates(self):
        made = self.client.post("/api/templates", json={"name": "Recipe", "title": "Recipe: ", "comment": "<b>Ingredients</b><script>x</script>", "tags": ["Food", "food"]})
        self.assertEqual(made.status_code, 201)
        template = self.client.get("/api/templates").get_json()["templates"][0]
        self.assertEqual((template["name"], template["tags"]), ("Recipe", ["food"]))
        self.assertNotIn("script", template["comment"])
        for bad in ({"name": ""}, {"name": 5}, {"name": "x" * 61}, {"name": "ok", "comment": 5}, [1]):
            self.assertEqual(self.client.post("/api/templates", json=bad).status_code, 400, bad)
        self.assertEqual(self.client.delete(f"/api/templates/{template['id']}").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/templates/{template['id']}").status_code, 404)

    # ---- every user has their own ----------------------------------------------------
    def test_users_do_not_see_each_others_trash_versions_templates(self):
        repo = UserRepository(self.app.worker.db)
        repo.add("anna", "Anna", "user", "Anna-pass-1234", False)
        repo.add("boris", "Boris", "user", "Boris-pass-1234", False)
        anna, boris = self.app.web.test_client(), self.app.web.test_client()
        for client, name, password in ((anna, "anna", "Anna-pass-1234"), (boris, "boris", "Boris-pass-1234")):
            client.post("/api/login", json={"username": name, "password": password})
            client.post("/api/types", json={"name": "F", "color": "#378ADD"})
        folder = anna.get("/api/data").get_json()["types"][0]["id"]
        note = anna.post("/api/notes", data={"title": "secret", "type_id": folder, "link": "", "comment": "", "tags": "private"}).get_json()["id"]
        anna.patch(f"/api/notes/{note}", json={"title": "secret 2"})
        anna.post("/api/templates", json={"name": "mine"})
        self.assertEqual(boris.get("/api/data").get_json()["tags"], [])
        self.assertEqual(boris.get(f"/api/notes/{note}/versions").status_code, 404)
        self.assertEqual(boris.get("/api/templates").get_json()["templates"], [])
        anna.delete(f"/api/notes/{note}")
        self.assertEqual(boris.get("/api/trash").get_json()["notes"], [])
        self.assertEqual(boris.post(f"/api/notes/{note}/restore").status_code, 404)
        self.assertEqual(boris.delete(f"/api/trash/{note}").status_code, 404)
        self.assertEqual(len(anna.get("/api/trash").get_json()["notes"]), 1)


class TlsCertificateTests(unittest.TestCase):
    def test_certificate_is_made_once_and_again_when_the_address_changes(self):
        import subprocess
        from mynotes.tls_certificate import TlsCertificate
        with tempfile.TemporaryDirectory() as folder:
            tls = TlsCertificate(os.path.join(folder, "tls"))
            cert, key = tls.ensure(["192.168.1.50"])
            first = os.stat(cert).st_mtime_ns
            self.assertEqual(oct(os.stat(key).st_mode & 0o777), "0o600")
            self.assertEqual(tls.ensure(["192.168.1.50"]), (cert, key))
            self.assertEqual(os.stat(cert).st_mtime_ns, first)                                  # same addresses: not made again
            text = subprocess.run(["openssl", "x509", "-in", cert, "-noout", "-text"], capture_output=True, text=True).stdout
            self.assertIn("IP Address:192.168.1.50", text)
            self.assertIn("IP Address:127.0.0.1", text)
            self.assertIn("DNS:localhost", text)
            tls.ensure(["192.168.1.77"])                                                         # the Wi-Fi address changed
            text = subprocess.run(["openssl", "x509", "-in", cert, "-noout", "-text"], capture_output=True, text=True).stdout
            self.assertIn("IP Address:192.168.1.77", text)


if __name__ == "__main__":
    unittest.main()
