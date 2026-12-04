# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import datetime
import re

from flask import jsonify

from .appointment_repository import AppointmentRepository
from .http import fail
from .mailer import MailError
from .validation import is_id, json_object
from .workspace_api import WorkspaceApi

EMAIL = re.compile(r"^[^@\s<>\",;]+@[^@\s<>\",;]+\.[^@\s<>\",;]+$")
PHONE = re.compile(r"^[0-9+\-()*#. ]{0,40}$")


class AppointmentsApi(WorkspaceApi):
    """Meetings and doctor visits, their reminders and the address that gets the reminder e-mails."""

    def __init__(self, workspaces, mailer):
        super().__init__(workspaces)
        self.mailer = mailer

    @property
    def appointments(self):
        return self.workspaces.current().appointments

    def register(self, add):
        add("/api/appointments", view_func=self.all, endpoint="appointments_all")
        add("/api/appointments", view_func=self.create, methods=["POST"], endpoint="appointments_create")
        add("/api/appointments/<int:appointment_id>", view_func=self.change, methods=["PUT"], endpoint="appointments_change")
        add("/api/appointments/<int:appointment_id>", view_func=self.remove, methods=["DELETE"], endpoint="appointments_remove")
        add("/api/appointments/<int:appointment_id>/done", view_func=self.done, methods=["POST"], endpoint="appointments_done")
        add("/api/appointments/<int:appointment_id>/dismiss", view_func=self.dismiss, methods=["POST"], endpoint="appointments_dismiss")
        add("/api/reminders/due", view_func=self.due, endpoint="reminders_due")
        add("/api/appointment-settings", view_func=self.settings, endpoint="appointment_settings")
        add("/api/appointment-settings", view_func=self.save_settings, methods=["PUT"], endpoint="appointment_settings_save")
        add("/api/appointment-settings/test", view_func=self.test_mail, methods=["POST"], endpoint="appointment_settings_test")

    # ---- checks -----------------------------------------------------------
    @staticmethod
    def _text(body, name, limit, required=False):
        value = body.get(name, "")
        if value is None:
            value = ""
        if not isinstance(value, str):
            return None, f"{name.capitalize()} must be text"
        value = value.strip()
        if required and not value:
            return None, "Enter a title" if name == "title" else f"Enter the {name}"
        if len(value) > limit:
            return None, f"{name.capitalize()} is too long"
        return value, None

    def _read(self):
        """The JSON body -> (fields ready for the database, None) or (None, error response)."""
        body = json_object()
        if not body:
            return None, fail("Nothing to save")
        fields = {}
        for name, limit, required in (("title", 200, True), ("address", 300, False), ("comment", 2000, False)):
            fields[name], error = self._text(body, name, limit, required)
            if error:
                return None, fail(error)
        phone, error = self._text(body, "phone", 40)
        if error or not PHONE.match(phone):
            return None, fail("Phone may have digits, + - ( ) and spaces only")
        fields["phone"] = phone
        fields["kind"], error = self._text(body, "kind", 40)       # any short word: Doctor, Dentist, Lawyer, Meeting ...
        if error:
            return None, fail(error.replace("Kind", "Type"))
        fields["kind"] = fields["kind"] or "other"
        tz = body.get("tz") or "UTC"
        if not isinstance(tz, str) or not isinstance(body.get("date"), str) or not isinstance(body.get("time"), str):
            return None, fail("Choose the date and the time")
        try:
            fields["starts_at"] = AppointmentRepository.to_utc(body["date"], body["time"], tz)
        except ValueError as error:
            return None, fail("Choose the date and the time" if "time zone" not in str(error) else str(error))
        fields["tz"] = tz
        remind = body.get("remind_minutes")
        if remind is not None and (not isinstance(remind, int) or isinstance(remind, bool)
                                   or not 0 <= remind <= AppointmentRepository.MAX_REMIND_MINUTES):
            return None, fail("The reminder must be a number of minutes, 60 days at most")
        fields["remind_minutes"] = remind
        return fields, None

    # ---- routes -----------------------------------------------------------
    def all(self):
        return jsonify({"appointments": self.appointments.all(), "email": self.appointments.email(),
                        "email_enabled": self.mailer.enabled(), "now": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})

    def create(self):
        fields, error = self._read()
        if error:
            return error
        return jsonify({"id": self.appointments.add(fields)}), 201

    def change(self, appointment_id):
        if not self.appointments.exists(appointment_id):
            return fail("Appointment not found", 404)
        fields, error = self._read()
        if error:
            return error
        self.appointments.update(appointment_id, fields)
        return jsonify({"ok": True, "appointment": self.appointments.get(appointment_id)})

    def remove(self, appointment_id):
        if not self.appointments.exists(appointment_id):
            return fail("Appointment not found", 404)
        self.appointments.delete(appointment_id)
        return jsonify({"ok": True})

    def done(self, appointment_id):
        if not self.appointments.exists(appointment_id):
            return fail("Appointment not found", 404)
        body = json_object()
        if body is None or not isinstance(body.get("done", True), bool):
            return fail("done must be true or false")
        self.appointments.set_done(appointment_id, body.get("done", True))
        return jsonify({"ok": True, "appointment": self.appointments.get(appointment_id)})

    def dismiss(self, appointment_id):
        if not self.appointments.exists(appointment_id):
            return fail("Appointment not found", 404)
        self.appointments.dismiss(appointment_id)
        return jsonify({"ok": True})

    def due(self):
        return jsonify({"due": self.appointments.due()})

    def settings(self):
        return jsonify({"email": self.appointments.email(), "email_enabled": self.mailer.enabled()})

    def save_settings(self):
        body = json_object()
        if not body or not isinstance(body.get("email", ""), str):
            return fail("E-mail must be text")
        email = body.get("email", "").strip()
        if email and (len(email) > 254 or not EMAIL.match(email)):
            return fail("This is not an e-mail address")
        self.appointments.set_email(email)
        return jsonify({"ok": True, "email": email})

    def test_mail(self):
        email = self.appointments.email()
        if not email:
            return fail("Save an e-mail address first")
        try:
            self.mailer.send(email, "MyNotesPlus: test", "This is a test. Reminders about your appointments will come to this address.")
        except MailError as error:
            return fail(str(error), 502)
        return jsonify({"ok": True})
