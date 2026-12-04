# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC_FORMAT = "%Y-%m-%d %H:%M:%S"


class AppointmentRepository:
    """Meetings, doctor visits and so on of ONE user. Times are stored in UTC together with the time zone the person used,
    so a reminder is right after a clock change or a trip."""

    MAX_REMIND_MINUTES = 60 * 24 * 60            # 60 days

    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id

    # ---- time -------------------------------------------------------------
    @staticmethod
    def to_utc(date, time, tz):
        """local "2026-12-24", "10:30", "Asia/Jerusalem" -> "2026-12-24 08:30:00" (UTC). ValueError when anything is wrong."""
        try:
            zone = ZoneInfo(tz)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            raise ValueError("Unknown time zone")
        local = datetime.datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M").replace(tzinfo=zone)
        return local.astimezone(datetime.timezone.utc).strftime(UTC_FORMAT)

    @staticmethod
    def _show(row):
        """a database row -> what the client gets: the UTC time, and the local date and time to put back into the form"""
        row = dict(row)
        starts = datetime.datetime.strptime(row["starts_at"], UTC_FORMAT).replace(tzinfo=datetime.timezone.utc)
        try:
            local = starts.astimezone(ZoneInfo(row["tz"]))
        except (ZoneInfoNotFoundError, ValueError, OSError):
            local = starts
        row["starts_at"] = starts.strftime("%Y-%m-%dT%H:%M:%SZ")
        row["date"], row["time"] = local.strftime("%Y-%m-%d"), local.strftime("%H:%M")
        row["done"], row["dismissed"], row["emailed"] = bool(row["done"]), bool(row["dismissed"]), bool(row["emailed"])
        row.pop("user_id", None)
        return row

    # ---- reading ----------------------------------------------------------
    def all(self):
        rows = self.db.rows("SELECT * FROM appointments WHERE user_id IS ? ORDER BY starts_at, id", (self.user_id,))
        return [self._show(row) for row in rows]

    def get(self, appointment_id):
        rows = self.db.rows("SELECT * FROM appointments WHERE id = ? AND user_id IS ?", (appointment_id, self.user_id))
        return self._show(rows[0]) if rows else None

    def due(self):
        """Reminders whose time has come: not done, not closed, and the meeting is not more than a day behind us."""
        rows = self.db.rows(
            "SELECT * FROM appointments WHERE user_id IS ? AND remind_minutes IS NOT NULL AND done = 0 AND dismissed = 0 "
            "AND datetime(starts_at, '-' || remind_minutes || ' minutes') <= datetime('now') "
            "AND datetime(starts_at, '+1 day') > datetime('now') ORDER BY starts_at", (self.user_id,))
        return [self._show(row) for row in rows]

    # ---- writing ----------------------------------------------------------
    def add(self, fields):
        return self.db.run(
            "INSERT INTO appointments (user_id, title, kind, starts_at, tz, address, phone, comment, remind_minutes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (self.user_id, fields["title"], fields["kind"], fields["starts_at"], fields["tz"], fields["address"],
             fields["phone"], fields["comment"], fields["remind_minutes"]))

    def update(self, appointment_id, fields):
        """A changed time or reminder starts the reminder over (the message and the e-mail may come again)."""
        before = self.get(appointment_id)
        again = before is None or (fields["starts_at"], fields["remind_minutes"]) != (
            before["starts_at"].replace("T", " ").rstrip("Z"), before["remind_minutes"])
        self.db.run(
            "UPDATE appointments SET title = ?, kind = ?, starts_at = ?, tz = ?, address = ?, phone = ?, comment = ?, "
            "remind_minutes = ?, dismissed = CASE WHEN ? THEN 0 ELSE dismissed END, emailed = CASE WHEN ? THEN 0 ELSE emailed END "
            "WHERE id = ? AND user_id IS ?",
            (fields["title"], fields["kind"], fields["starts_at"], fields["tz"], fields["address"], fields["phone"],
             fields["comment"], fields["remind_minutes"], again, again, appointment_id, self.user_id))

    def set_done(self, appointment_id, done):
        self.db.run("UPDATE appointments SET done = ? WHERE id = ? AND user_id IS ?", (1 if done else 0, appointment_id, self.user_id))

    def dismiss(self, appointment_id):
        self.db.run("UPDATE appointments SET dismissed = 1 WHERE id = ? AND user_id IS ?", (appointment_id, self.user_id))

    def delete(self, appointment_id):
        self.db.run("DELETE FROM appointments WHERE id = ? AND user_id IS ?", (appointment_id, self.user_id))

    def exists(self, appointment_id):
        return bool(self.db.rows("SELECT 1 FROM appointments WHERE id = ? AND user_id IS ?", (appointment_id, self.user_id)))

    # ---- the e-mail address ----------------------------------------------
    def email(self):
        """The address of the person (their account details). The single-user mode, with no account, keeps it in appointment_settings."""
        if self.user_id is not None:
            rows = self.db.rows("SELECT email FROM users WHERE id = ?", (self.user_id,))
        else:
            rows = self.db.rows("SELECT email FROM appointment_settings WHERE user_id = 0")
        return rows[0]["email"] if rows else ""

    def set_email(self, email):
        if self.user_id is not None:
            self.db.run("UPDATE users SET email = ? WHERE id = ?", (email, self.user_id))
        else:
            self.db.run("INSERT INTO appointment_settings (user_id, email) VALUES (0, ?) "
                        "ON CONFLICT(user_id) DO UPDATE SET email = excluded.email", (email,))

    # ---- for the e-mail sender (looks at everybody) -----------------------
    @staticmethod
    def waiting_for_email(db):
        """[(user_id, e-mail, appointment)] of reminders that are due, not sent yet, for people who gave an address."""
        rows = db.rows(
            "SELECT a.*, COALESCE(u.email, s.email) AS to_email FROM appointments a "
            "LEFT JOIN users u ON u.id = a.user_id LEFT JOIN appointment_settings s ON s.user_id = 0 AND a.user_id IS NULL "
            "WHERE COALESCE(u.email, s.email, '') != '' AND a.remind_minutes IS NOT NULL AND a.done = 0 AND a.emailed = 0 "
            "AND datetime(a.starts_at, '-' || a.remind_minutes || ' minutes') <= datetime('now') "
            "AND datetime(a.starts_at, '+1 day') > datetime('now') ORDER BY a.starts_at")
        return [(row["user_id"], row["to_email"], AppointmentRepository._show(row)) for row in rows]

    @staticmethod
    def mark_emailed(db, appointment_id):
        db.run("UPDATE appointments SET emailed = 1 WHERE id = ?", (appointment_id,))
