"""The device ledger on PostgreSQL, alone and shared by two backends.

Runs only when TEST_POSTGRES_URL is set. Every test works in a new schema that is dropped afterwards.
"""
import base64
import os
import secrets
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from pydantic import ValidationError

from app.core.config import Settings, settings
from app.device import mqtt as device_mqtt
from app.device.authorization import Authorization
from tests import test_authorization as cases

URL = os.environ.get("TEST_POSTGRES_URL")
KEY = b"test-only-key-material-32-bytes!!"
setUpModule = cases.setUpModule


class SharedModeSettingsTests(unittest.TestCase):
    def test_hosted_url_is_normalized_and_holds_the_ledger(self):
        value = Settings(_env_file=None, DATABASE_URL="postgres://u:p@db.example:5432/x?sslmode=require")
        self.assertEqual(value.ledger_target, "postgresql://u:p@db.example:5432/x?sslmode=require")
        self.assertEqual(Settings(_env_file=None, DATABASE_URL="sqlite:///./a.db").ledger_target, "data/device.sqlite3")

    def test_shared_file_wins_and_holds_connection_parts_and_key(self):
        with tempfile.TemporaryDirectory() as folder:
            own, shared = Path(folder)/".env", Path(folder)/"shared"
            own.write_text("MQTT_BROKER_HOST=127.0.0.1\nADMIN_EMAIL=me@example.com\n")
            shared.write_text("DB_HOST=db.example\nDB_PORT=20102\nDB_USER=u\nDB_PASSWORD=p@/#1\nMQTT_BROKER_HOST=broker.example\n"
                              "MQTT_SHARED_GROUP=lockers\nDEVICE_KEY="+base64.b64encode(KEY).decode()+"\n")
            with mock.patch.dict(os.environ, clear=True):
                value = Settings(_env_file=(own, shared))
        self.assertEqual(value.ledger_target, "postgresql://u:p%40%2F%231@db.example:20102/defaultdb?sslmode=require")
        self.assertEqual((value.MQTT_BROKER_HOST, value.ADMIN_EMAIL), ("broker.example", "me@example.com"))
        with mock.patch.object(settings, "DEVICE_KEY", value.DEVICE_KEY):
            self.assertEqual(device_mqtt.device_key(), KEY)
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, DEVICE_KEY="c2hvcnQ=")

    def test_shared_group_needs_postgres(self):
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, DATABASE_URL="sqlite:///./a.db", MQTT_SHARED_GROUP="lockers")

    def test_shared_group_changes_client_id_and_subscriptions(self):
        with mock.patch.object(settings, "MQTT_SHARED_GROUP", None):
            self.assertEqual(device_mqtt.client_id(), device_mqtt.client_id())
            self.assertFalse(any(topic.startswith("$share") for topic in device_mqtt.subscriptions()))
        with mock.patch.object(settings, "MQTT_SHARED_GROUP", "lockers"):
            self.assertNotEqual(device_mqtt.client_id(), device_mqtt.client_id())
            topics = device_mqtt.subscriptions()
        self.assertIn(f"locker/{settings.DEFAULT_DEVICE_ID}/state", topics)
        self.assertIn(f"$share/lockers/locker/{settings.DEFAULT_DEVICE_ID}/auth_request", topics)


class PostgresCase:
    def setUp(self):
        import psycopg
        schema = "test_" + secrets.token_hex(6)
        self.admin = psycopg.connect(URL, autocommit=True)
        self.admin.execute(f"CREATE SCHEMA {schema}")
        self.addCleanup(self.admin.close)
        self.addCleanup(lambda: self.admin.execute(f"DROP SCHEMA {schema} CASCADE"))
        self.path = f"{URL}{'&' if '?' in URL else '?'}options=-csearch_path%3D{schema}"
        self.key, self.now = KEY, 1900000000
        self.auth = Authorization(self.path, self.key)

    def tearDown(self):
        self.auth.db.close()


@unittest.skipUnless(URL, "TEST_POSTGRES_URL is not set")
class PostgresAuthorizationTests(PostgresCase, cases.AuthorizationTests):
    """Every ledger case again, on PostgreSQL."""

    def test_delivery_after_commit_and_restart(self):
        with mock.patch.object(Authorization, "CLAIM_SECONDS", 0):  # do not wait for the old claim
            super().test_delivery_after_commit_and_restart()


@unittest.skipUnless(URL, "TEST_POSTGRES_URL is not set")
class TwoBackendTests(PostgresCase, unittest.TestCase):
    ready, request = cases.AuthorizationTests.ready, cases.AuthorizationTests.request

    def setUp(self):
        super().setUp()
        self.other = Authorization(self.path, self.key)
        self.addCleanup(lambda: self.other.db.close())

    def test_code_from_one_backend_opens_through_the_other_once(self):
        notice = self.ready()
        request = self.request(notice["code"])
        first = self.other.handle(request, self.now)
        self.assertEqual(first["decision"], "granted")
        self.assertEqual(self.auth.handle(request, self.now), first)
        self.assertEqual(self.auth.handle(self.request(notice["code"], "r2"), self.now)["decision"], "denied")

    def test_only_one_backend_sends_the_code(self):
        notice = self.ready()  # taken by the first backend
        self.assertEqual(self.other.take_notifications(), [])
        self.assertEqual(self.auth.take_notifications(), [notice])  # the owner may retry
        with mock.patch.object(time, "time", return_value=time.time()+Authorization.CLAIM_SECONDS+1):
            self.assertEqual(self.other.take_notifications(), [notice])  # the owner died

    def test_simultaneous_deposits_get_different_compartments(self):
        for auth in (self.auth, self.other):
            auth.observe(cases.snapshot(), self.now)
        commands, start = [], threading.Barrier(2)

        def deposit(auth):
            start.wait()
            commands.append(auth.issue_deposit(now=self.now))
        threads = [threading.Thread(target=deposit, args=(auth,)) for auth in (self.auth, self.other)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertEqual({command["locker"] for command in commands}, {1, 2})

    def test_history_status_and_admin_commands_are_handed_out_once(self):
        self.ready()
        self.assertEqual([row[2] for row in self.auth.take_unlogged_history()], ["pending", "ready"])
        self.assertEqual(self.other.take_unlogged_history(), [])
        self.assertTrue(self.auth.set_online(True))
        self.assertFalse(self.other.set_online(True))
        self.assertTrue(self.other.set_online(False))
        self.auth.add_admin_command("c1", 2)
        self.assertEqual(self.other.take_admin_command("c1"), 2)
        self.assertIsNone(self.auth.take_admin_command("c1"))

    def test_a_different_key_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "DEVICE_KEY"):
            Authorization(self.path, b"another-key-material-of-32-bytes!")

    def test_reconnects_after_the_server_drops_the_connection(self):
        notice = self.ready()
        pid = self.auth.db.execute("SELECT pg_backend_pid()").fetchone()[0]
        self.admin.execute("SELECT pg_terminate_backend(%s)", (pid,))
        time.sleep(.2)
        self.assertEqual(self.auth.packages()[0]["shipment_id"], notice["shipment_id"])
        pid = self.auth.db.execute("SELECT pg_backend_pid()").fetchone()[0]
        self.admin.execute("SELECT pg_terminate_backend(%s)", (pid,))
        time.sleep(.2)
        self.assertEqual(self.auth.handle(self.request(notice["code"]), self.now)["decision"], "granted")


if __name__ == "__main__":
    unittest.main()
