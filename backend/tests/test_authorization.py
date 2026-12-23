import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.core.config import settings
from app.device.authorization import Authorization
from app.device.protocol import decode

DEVICE = "smart-locker-01"


def setUpModule():
    """These cases cover several compartments, whatever config/cabinet.json says."""
    patcher = mock.patch.object(settings, "TOTAL_SLOTS", 4)
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def snapshot():
    return {"schema_version":4,"type":"telemetry","device_id":DEVICE,"healthy":True,
            "lockers":[{"id":i,"state":"EMPTY","door_closed":True,"parcel_present":False,
                        "lock_command_active":False,"shipment_id":""} for i in range(1,5)]}


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1]/"build/tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.path = str(Path(self.temp.name)/"device.sqlite3")
        self.key = b"test-only-key-material-32-bytes!!"
        self.auth = Authorization(self.path, self.key)
        self.now = 1900000000

    def tearDown(self):
        self.auth.db.close()
        self.temp.cleanup()

    def ready(self):
        self.auth.observe(snapshot(), self.now)
        command = self.auth.issue_deposit(now=self.now, phone="123", email="test@example.com")
        self.assertEqual(self.auth.take_notifications(), [])
        data = snapshot()
        data["lockers"][0].update(state="OCCUPIED",parcel_present=True,shipment_id=command["shipment_id"])
        self.auth.observe(data, self.now)
        return self.auth.take_notifications()[0]

    def request(self, code, identifier="r1"):
        return {"schema_version":4,"type":"access_request","device_id":DEVICE,
                "request_id":identifier,"operation":"pickup","code":code,"expires_at":self.now+10}

    def test_delivery_after_commit_and_restart(self):
        notice = self.ready()
        row = self.auth.db.execute("SELECT payload FROM deliveries").fetchone()[0]
        self.assertNotIn(notice["code"].encode(), row)
        self.auth.db.close()
        self.auth = Authorization(self.path, self.key)
        self.assertEqual(self.auth.take_notifications()[0], notice)
        self.auth.delivered(notice["shipment_id"])
        self.assertEqual(self.auth.take_notifications(), [])

    def test_single_use_and_retry(self):
        notice = self.ready()
        request = self.request(notice["code"])
        first = self.auth.handle(request, self.now)
        self.assertEqual(first["decision"], "granted")
        self.assertEqual(first, self.auth.handle(request, self.now))
        self.assertEqual(self.auth.handle(self.request(notice["code"], "r2"), self.now)["decision"], "denied")

    def test_device_clock_offset_is_compensated(self):
        behind = 40  # the device clock is 40 s behind the server
        self.auth.observe(dict(snapshot(), timestamp=self.now-behind), self.now)
        command = self.auth.issue_deposit(now=self.now)
        self.assertEqual(command["expires_at"], self.now-behind+self.auth.config.grant_seconds)
        request = {"schema_version":4,"type":"access_request","device_id":DEVICE,"request_id":"clk1",
                   "operation":"deposit","expires_at":self.now-behind+10}
        self.assertNotEqual(self.auth.handle(request, self.now)["decision"], "unavailable")

    def test_clock_offset_ignores_retained_and_implausible_timestamps(self):
        self.auth.observe(dict(snapshot(), timestamp=self.now-40), self.now, retained=True)
        self.auth.observe(dict(snapshot(), timestamp=1), self.now)
        self.auth.observe(dict(snapshot(), timestamp=self.now-7200), self.now)
        self.auth.observe(dict(snapshot(), timestamp=None), self.now)
        self.assertEqual(self.auth.clock_offset, 0)
        request = {"schema_version":4,"type":"access_request","device_id":DEVICE,"request_id":"clk2",
                   "operation":"deposit","expires_at":self.now-40+10}
        self.assertEqual(self.auth.handle(request, self.now)["decision"], "unavailable")

    def test_retained_and_stale_snapshot_cannot_allocate(self):
        self.auth.observe(snapshot(), self.now, retained=True)
        self.assertIsNone(self.auth.issue_deposit(now=self.now))
        self.auth.observe(snapshot(), self.now)
        self.assertIsNone(self.auth.issue_deposit(now=self.now+61))

    def test_lockout_survives_restart(self):
        for i in range(3):
            result = self.auth.handle(self.request("000000", f"bad{i}"), self.now)
        self.assertEqual(result["decision"], "locked")
        self.auth.db.close()
        self.auth = Authorization(self.path, self.key)
        self.assertEqual(self.auth.handle(self.request("000000", "again"), self.now)["decision"], "locked")

    def test_protocol_rejects_identity_retained_and_invalid_slots(self):
        with self.assertRaises(ValueError):
            decode("locker/other/state", json.dumps(snapshot()), DEVICE)
        with self.assertRaises(ValueError):
            decode(f"locker/{DEVICE}/auth_request", json.dumps(self.request("123456")), DEVICE, True)
        value = snapshot()
        value["lockers"][0]["id"] = True
        with self.assertRaises(ValueError):
            decode(f"locker/{DEVICE}/state", json.dumps(value), DEVICE)
