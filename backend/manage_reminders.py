# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
"""Send the reminder e-mails that are due, once, then stop. For hosts that run a task on a schedule (alwaysdata: every 5 minutes):

    python manage_reminders.py send --hosted

--hosted = use the data folder of the hosting (~/mynotesplus-data, where notes.db and mail.env live), like wsgi.py does.
At home the running app does the same by itself every minute."""
import os
import sys

if "--hosted" in sys.argv:      # the same folder wsgi.py uses; must be set before the settings are read
    os.environ.setdefault("MYNOTES_DATA_DIR", os.path.expanduser("~/mynotesplus-data"))

from mynotes.config import Config  # noqa: E402
from mynotes.database import Database  # noqa: E402
from mynotes.mailer import Mailer  # noqa: E402
from mynotes.reminder_worker import ReminderWorker  # noqa: E402


def main():
    if [a for a in sys.argv[1:] if a != "--hosted"] != ["send"]:
        print(__doc__)
        return 2
    mailer = Mailer(Config)
    if not mailer.enabled():
        print("E-mail is not set up (the file mail.env in the data folder, or MYNOTES_SMTP_* variables).")
        return 1
    worker = ReminderWorker(Database(Config.DB_FILE), mailer)
    sent = worker.send_due()
    print(f"{sent} e-mail(s) sent." + (f" Problem: {worker.last_error}" if worker.last_error else ""))
    return 1 if worker.last_error else 0


if __name__ == "__main__":
    sys.exit(main())
