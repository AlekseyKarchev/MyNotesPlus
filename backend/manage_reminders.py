# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Send the reminder e-mails that are due, once, then stop. For hosts that run a task on a schedule (alwaysdata: every 5 minutes):

    python manage_reminders.py send

At home the running app does the same by itself every minute."""
import sys

from mynotes.config import Config
from mynotes.database import Database
from mynotes.mailer import Mailer
from mynotes.reminder_worker import ReminderWorker


def main():
    if sys.argv[1:] != ["send"]:
        print(__doc__)
        return 2
    mailer = Mailer(Config)
    if not mailer.enabled():
        print("E-mail is not set up (MYNOTES_SMTP_HOST ...).")
        return 1
    worker = ReminderWorker(Database(Config.DB_FILE), mailer)
    sent = worker.send_due()
    print(f"{sent} e-mail(s) sent." + (f" Problem: {worker.last_error}" if worker.last_error else ""))
    return 1 if worker.last_error else 0


if __name__ == "__main__":
    sys.exit(main())
