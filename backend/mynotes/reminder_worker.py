# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import threading
import time

from .appointment_repository import AppointmentRepository
from .mailer import MailError


class ReminderWorker:
    """Sends the reminder e-mails. One background thread looks every minute; `send_due()` does one round
    (also used by manage_reminders.py, for hosts where a scheduled task is better than a thread)."""

    EVERY_SECONDS = 60
    RETRY_AFTER_SECONDS = 600          # after a failure (wrong password, no internet) wait before trying again

    def __init__(self, db, mailer):
        self.db = db
        self.mailer = mailer
        self.retry_at = 0
        self.last_error = ""

    def start(self):
        if self.mailer.enabled():
            threading.Thread(target=self._loop, name="reminders", daemon=True).start()

    def _loop(self):
        while True:
            try:
                self.send_due()
            except Exception:                          # nothing may stop the loop
                pass
            time.sleep(self.EVERY_SECONDS)

    def send_due(self):
        """Send every due reminder once. Returns how many e-mails went out."""
        if not self.mailer.enabled() or time.time() < self.retry_at:
            return 0
        sent = 0
        for _, to, item in AppointmentRepository.waiting_for_email(self.db):
            try:
                self.mailer.send(to, f"Reminder: {item['title']} on {item['date']} at {item['time']}", self.text(item))
            except MailError as error:
                self.last_error = str(error)
                self.retry_at = time.time() + self.RETRY_AFTER_SECONDS
                break
            AppointmentRepository.mark_emailed(self.db, item["id"])
            self.last_error = ""
            sent += 1
        return sent

    @staticmethod
    def text(item):
        lines = [item["title"], f"When: {item['date']} {item['time']} ({item['tz']})"]
        if item["address"]:
            lines.append("Where: " + item["address"])
        if item["phone"]:
            lines.append("Phone: " + item["phone"])
        if item["comment"]:
            lines += ["", item["comment"]]
        return "\n".join(lines) + "\n\n(MyNotesPlus)"
