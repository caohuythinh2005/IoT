"""SMTP delivery against a server that, like Gmail, needs STARTTLS and a login."""
import unittest
from unittest import mock

from app.core.config import settings
from app.services import email_service


class GmailLikeServer:
    """Extensions are known only after a greeting, and AUTH is offered only over TLS."""

    def __init__(self, *args, **kwargs):
        self.features, self.steps = set(), []

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return False

    def ehlo(self):
        self.features = {"AUTH"} if "starttls" in self.steps else {"STARTTLS"}

    def has_extn(self, name):
        return name in self.features

    def starttls(self, context):
        self.steps.append("starttls")
        self.features = set()

    def login(self, user, password):
        self.steps.append("login")

    def send_message(self, message):
        self.steps.append("send")


class EmailTests(unittest.TestCase):
    def test_encrypts_and_logs_in_before_sending(self):
        server = GmailLikeServer()
        with mock.patch.object(email_service.smtplib, "SMTP", return_value=server), \
             mock.patch.multiple(settings, DEMO_EMAIL=False, SMTP_HOST="smtp.example.com",
                                 SMTP_USER="locker@example.com", SMTP_PASSWORD="secret"):
            email_service._send_email_sync("to@example.com", "Subject", "Text")
        self.assertEqual(server.steps, ["starttls", "login", "send"])


if __name__ == "__main__":
    unittest.main()
