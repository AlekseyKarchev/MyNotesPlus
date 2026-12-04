# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Appointments: validation, time zones, reminders that are due, other users' data, the reminder e-mail. No network (a fake mailer)."""
import datetime
import os
import tempfile
import unittest

from mynotes.appointment_repository import AppointmentRepository
from mynotes.config import Config
from mynotes.database import Database
from mynotes.mailer import MailError, Mailer
from mynotes.notes_app import NotesApp
from mynotes.reminder_worker import ReminderWorker
from mynotes.user_repository import UserRepository


class FakeMailer:
    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def enabled(self):
        return True

    def send(self, to, subject, body):
        if self.fail:
            raise MailError("no internet")
        self.sent.append((to, subject, body))


class AppointmentTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

        class Cfg(Config):
            DATA_DIR = self.folder.name
            DB_FILE = os.path.join(self.folder.name, "notes.db")
            UPLOAD_DIR = os.path.join(self.folder.name, "uploads")
            SECRET_FILE = os.path.join(self.folder.name, "secret.key")
            SMTP_HOST = ""                      # never the real e-mail settings of this computer
        self.app = NotesApp(Cfg)
        self.client = self.app.web.test_client()
        self.db = Database(Cfg.DB_FILE)

    def tearDown(self):
        self.folder.cleanup()

    @staticmethod
    def soon(minutes):
        """a local-time form body for a meeting `minutes` from now (the time zone is UTC)"""
        moment = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=minutes)
        return {"date": moment.strftime("%Y-%m-%d"), "time": moment.strftime("%H:%M")}

    def body(self, **more):
        body = {"title": "Dr. Cohen", "kind": "doctor", "date": "2030-12-24", "time": "10:30", "tz": "Asia/Jerusalem",
                "address": "Herzl 5", "phone": "+972 3-123 4567", "comment": "Bring the papers", "remind_minutes": 1440}
        body.update(more)
        return body

    def test_create_read_change_delete(self):
        made = self.client.post("/api/appointments", json=self.body())
        self.assertEqual(made.status_code, 201)
        listed = self.client.get("/api/appointments").get_json()
        item = listed["appointments"][0]
        self.assertEqual((item["date"], item["time"], item["tz"]), ("2030-12-24", "10:30", "Asia/Jerusalem"))
        self.assertEqual(item["starts_at"], "2030-12-24T08:30:00Z")             # Jerusalem is UTC+2 in winter
        self.assertEqual(self.client.put(f"/api/appointments/{item['id']}", json=self.body(title="Dr. Levi", time="11:00")).status_code, 200)
        self.assertEqual(self.client.get("/api/appointments").get_json()["appointments"][0]["title"], "Dr. Levi")
        self.assertEqual(self.client.delete(f"/api/appointments/{item['id']}").status_code, 200)
        self.assertEqual(self.client.get("/api/appointments").get_json()["appointments"], [])
        self.assertEqual(self.client.delete("/api/appointments/999").status_code, 404)

    def test_summer_time_is_respected(self):
        self.assertEqual(AppointmentRepository.to_utc("2030-07-01", "10:30", "Asia/Jerusalem"), "2030-07-01 07:30:00")   # UTC+3 in summer

    def test_bad_input_is_a_400(self):
        for bad in (self.body(title=""), self.body(title=5), self.body(date="tomorrow"), self.body(time="25:99"), self.body(tz="Mars/Base"),
                    self.body(kind="x" * 41), self.body(kind=5), self.body(phone="call me"), self.body(remind_minutes=-5), self.body(remind_minutes="1"),
                    self.body(remind_minutes=True), self.body(title="x" * 201), self.body(comment="x" * 2001)):
            self.assertEqual(self.client.post("/api/appointments", json=bad).status_code, 400, bad)
        self.assertEqual(self.client.post("/api/appointments", json=[1]).status_code, 400)
        self.assertEqual(self.client.post("/api/appointments", json=self.body(kind="Dentist")).status_code, 201)      # the type is any short word
        self.assertEqual(self.client.post("/api/appointments", json=self.body(kind="")).status_code, 201)
        self.assertEqual(self.client.post("/api/appointments", json=self.body(remind_minutes=None)).status_code, 201)   # no reminder is fine

    def test_reminder_is_due_only_when_its_time_has_come(self):
        far = self.client.post("/api/appointments", json=self.body(**self.soon(3 * 60), tz="UTC", remind_minutes=60)).get_json()["id"]
        near = self.client.post("/api/appointments", json=self.body(**self.soon(30), tz="UTC", remind_minutes=60, title="Near")).get_json()["id"]
        none = self.client.post("/api/appointments", json=self.body(**self.soon(10), tz="UTC", remind_minutes=None, title="No reminder")).get_json()["id"]
        due = [a["id"] for a in self.client.get("/api/reminders/due").get_json()["due"]]
        self.assertEqual(due, [near])
        self.client.post(f"/api/appointments/{near}/dismiss")                       # closing the message hides it
        self.assertEqual(self.client.get("/api/reminders/due").get_json()["due"], [])
        self.client.put(f"/api/appointments/{near}", json=self.body(**self.soon(40), tz="UTC", remind_minutes=60, title="Near"))
        self.assertEqual(len(self.client.get("/api/reminders/due").get_json()["due"]), 1)    # a changed meeting reminds again
        self.client.post(f"/api/appointments/{near}/done", json={"done": True})     # done = no more reminders
        self.assertEqual(self.client.get("/api/reminders/due").get_json()["due"], [])
        self.assertTrue({far, none})

    def test_old_meeting_is_not_a_reminder(self):
        self.client.post("/api/appointments", json=self.body(date="2020-01-01", time="10:00", tz="UTC", remind_minutes=60))
        self.assertEqual(self.client.get("/api/reminders/due").get_json()["due"], [])

    def test_every_user_sees_only_their_own(self):
        repo = UserRepository(self.db)
        repo.add("anna", "Anna", "user", "Anna-pass-1234", False)
        repo.add("boris", "Boris", "user", "Boris-pass-1234", False)
        anna, boris = self.app.web.test_client(), self.app.web.test_client()
        for client, name, password in ((anna, "anna", "Anna-pass-1234"), (boris, "boris", "Boris-pass-1234")):
            self.assertEqual(client.post("/api/login", json={"username": name, "password": password}).status_code, 200)
        mine = anna.post("/api/appointments", json=self.body()).get_json()["id"]
        anna.put("/api/appointment-settings", json={"email": "anna@example.com"})
        self.assertEqual(boris.get("/api/appointments").get_json()["appointments"], [])
        self.assertEqual(boris.get("/api/appointments").get_json()["email"], "")
        self.assertEqual(boris.put(f"/api/appointments/{mine}", json=self.body()).status_code, 404)
        self.assertEqual(boris.delete(f"/api/appointments/{mine}").status_code, 404)
        self.assertEqual(boris.post(f"/api/appointments/{mine}/done", json={"done": True}).status_code, 404)
        self.assertEqual(boris.post(f"/api/appointments/{mine}/dismiss").status_code, 404)
        self.assertEqual(len(anna.get("/api/appointments").get_json()["appointments"]), 1)
        self.assertEqual(UserRepository(self.db).get(repo.by_name("anna")["id"]) is not None, True)
        self.assertEqual(self.db.rows("SELECT email FROM users WHERE username = 'anna'")[0]["email"], "anna@example.com")   # in the account details
        self.assertEqual(self.db.rows("SELECT email FROM users WHERE username = 'boris'")[0]["email"], "")

    def test_email_address_is_checked_and_saved(self):
        for bad in ("nope", "a@b", "a b@c.com", "a@b.com\nBcc: x@y.com", "a@b.com, c@d.com", "<a@b.com>"):
            self.assertEqual(self.client.put("/api/appointment-settings", json={"email": bad}).status_code, 400, bad)
        self.assertEqual(self.client.put("/api/appointment-settings", json={"email": "me@example.com"}).status_code, 200)
        self.assertEqual(self.client.get("/api/appointments").get_json()["email"], "me@example.com")
        self.assertEqual(self.client.put("/api/appointment-settings", json={"email": ""}).status_code, 200)    # empty = no e-mails
        self.assertEqual(self.client.post("/api/appointment-settings/test").status_code, 400)     # no address saved
        self.client.put("/api/appointment-settings", json={"email": "me@example.com"})
        self.assertEqual(self.client.post("/api/appointment-settings/test").status_code, 502)     # e-mail is not set up on this server

    def test_reminder_email_is_sent_once(self):
        self.client.put("/api/appointment-settings", json={"email": "me@example.com"})
        self.client.post("/api/appointments", json=self.body(**self.soon(30), tz="UTC", remind_minutes=60, title="Dentist"))
        self.client.post("/api/appointments", json=self.body(**self.soon(300), tz="UTC", remind_minutes=60, title="Later"))
        mailer = FakeMailer()
        worker = ReminderWorker(self.db, mailer)
        self.assertEqual(worker.send_due(), 1)
        self.assertEqual(worker.send_due(), 0)                                         # not twice
        to, subject, text = mailer.sent[0]
        self.assertEqual(to, "me@example.com")
        self.assertIn("Dentist", subject)
        self.assertIn("Herzl 5", text)
        self.assertIn("+972 3-123 4567", text)

    def test_no_address_no_email_and_a_failure_is_retried_later(self):
        self.client.post("/api/appointments", json=self.body(**self.soon(30), tz="UTC", remind_minutes=60))
        mailer = FakeMailer()
        self.assertEqual(ReminderWorker(self.db, mailer).send_due(), 0)               # the person gave no address
        self.client.put("/api/appointment-settings", json={"email": "me@example.com"})
        broken = ReminderWorker(self.db, FakeMailer(fail=True))
        self.assertEqual(broken.send_due(), 0)
        self.assertEqual(broken.last_error, "no internet")
        self.assertEqual(broken.send_due(), 0)                                         # waits before the next try
        good = ReminderWorker(self.db, mailer)
        self.assertEqual(good.send_due(), 1)                                           # still not sent: nothing was lost

    def test_mailer_is_off_without_settings(self):
        class Off(Config):
            SMTP_HOST = ""

        class NoPassword(Config):
            SMTP_HOST, SMTP_USER, SMTP_PASSWORD, SMTP_FROM = "smtp.example.com", "me@example.com", "", ""
        self.assertFalse(Mailer(Off).enabled())
        self.assertFalse(Mailer(NoPassword).enabled())          # not set up until the password is there
        with self.assertRaises(MailError):
            Mailer(Off).send("a@b.com", "s", "b")


if __name__ == "__main__":
    unittest.main()
