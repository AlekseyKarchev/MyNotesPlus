# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import smtplib
import ssl
from email.message import EmailMessage


def _tls():
    """TLS settings that check the mail server. Some Pythons (macOS python.org) have no root certificates: then certifi's list is used."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


class MailError(Exception):
    """The e-mail could not be sent (one sentence the person can understand)."""


class Mailer:
    """Sends a plain e-mail through any SMTP service (Gmail with an app password, Brevo, Mailjet ... all have a free plan).
    The settings come from the environment, the password is never written into the database."""

    def __init__(self, config):
        self.config = config

    def enabled(self):
        c = self.config
        return bool(c.SMTP_HOST and (c.SMTP_FROM or c.SMTP_USER) and (c.SMTP_PASSWORD or not c.SMTP_USER))

    def send(self, to, subject, body):
        if not self.enabled():
            raise MailError("E-mail is not set up on this server (MYNOTES_SMTP_HOST), see docs/APPOINTMENTS.md")
        message = EmailMessage()                         # the library refuses line breaks in headers: no header injection
        message["From"] = self.config.SMTP_FROM or self.config.SMTP_USER
        message["To"] = to
        message["Subject"] = " ".join(subject.split())[:200]
        message.set_content(body)
        try:
            if self.config.SMTP_SECURITY == "ssl":
                server = smtplib.SMTP_SSL(self.config.SMTP_HOST, self.config.SMTP_PORT, timeout=20, context=_tls())
            else:
                server = smtplib.SMTP(self.config.SMTP_HOST, self.config.SMTP_PORT, timeout=20)
            with server:
                if self.config.SMTP_SECURITY != "ssl":
                    server.starttls(context=_tls())
                if self.config.SMTP_USER:
                    server.login(self.config.SMTP_USER, self.config.SMTP_PASSWORD)
                server.send_message(message)
        except smtplib.SMTPAuthenticationError:
            raise MailError("The mail server refused the user name or password")
        except (smtplib.SMTPException, OSError) as error:
            raise MailError("Could not send the e-mail: " + str(error)[:150])
