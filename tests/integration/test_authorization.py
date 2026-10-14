import sys
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "simulation/server"))
from authorization import Authorization


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "build/test-server"
        folder.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=folder)
        self.path = str(Path(self.temp.name) / "auth.sqlite3")
        self.key = b"test-server-key-material-32-bytes!!"
        self.server = Authorization(self.path, self.key)
        self.now = 1900000000
        self.device = "smart-locker-01"
        self.server.observe({"schema_version": 4, "type": "telemetry", "device_id": self.device,
            "healthy": True, "lockers": [{"id": 1, "state": "EMPTY", "door_closed": True,
              "parcel_present": False, "lock_command_active": False}]}, self.now)
        self.deposit = self.server.issue_deposit(now=self.now)
        self.assertFalse(self.server.take_notifications())
        self.server.observe({"schema_version": 4, "type": "event", "device_id": self.device,
            "event": "state_changed", "shipment_id": self.deposit["shipment_id"], "to": "OCCUPIED"}, self.now)
        self.code = self.server.take_notifications()[0]["code"]

    def tearDown(self):
        self.server.db.close()
        self.temp.cleanup()

    def request(self, identifier="request1", code=None):
        return {"schema_version": 4, "type": "access_request", "device_id": self.device,
                "request_id": identifier, "operation": "pickup", "code": self.code if code is None else code,
                "expires_at": self.now+10}

    def test_grant_retry_and_single_use(self):
        value = self.server.handle(self.request(), self.now)
        self.assertEqual(value["decision"], "granted")
        self.assertEqual(value, self.server.handle(self.request(), self.now))
        self.assertEqual(self.server.handle(self.request("other"), self.now)["decision"], "denied")
        self.assertNotEqual(self.code, self.server.db.execute("SELECT digest FROM shipments").fetchone()[0])
        self.assertNotIn('"code"', str(self.server.db.execute("SELECT response FROM access_cache").fetchall()))

    def test_restart_preserves_code_reservation_and_key(self):
        grant = self.server.handle(self.request(), self.now)
        second = Authorization(self.path, self.key)
        try:
            self.assertEqual(grant, second.handle(self.request(), self.now))
            self.assertEqual(second.handle(self.request("other"), self.now)["decision"], "denied")
        finally:
            second.db.close()

    def test_cross_connection_race_only_one_grant(self):
        second = Authorization(self.path, self.key)
        try:
            with ThreadPoolExecutor(2) as pool:
                futures = [pool.submit(s.handle, self.request(str(i)), self.now)
                           for i, s in enumerate((self.server, second))]
                decisions = [f.result()["decision"] for f in futures]
            self.assertEqual(sorted(decisions), ["denied", "granted"])
        finally:
            second.db.close()

    def test_rate_limit_survives_new_request_ids(self):
        wrong = "000000" if self.code != "000000" else "111111"
        for i in range(3):
            value = self.server.handle(self.request(str(i), wrong), self.now)
        self.assertEqual(value["decision"], "locked")
        self.assertEqual(self.server.handle(self.request("correct"), self.now)["decision"], "locked")
        self.assertEqual(self.server.db.execute("SELECT failures FROM access_limits").fetchone()[0], 3)

    def test_expired_request_changed_retry_and_wrong_device(self):
        self.assertEqual(self.server.handle(self.request(), self.now+10)["decision"], "unavailable")
        value = self.server.handle(self.request(), self.now)
        changed = self.request(code="000000")
        changed["operation"] = "deposit"
        self.assertEqual(self.server.handle(changed, self.now)["decision"], "unavailable")
        wrong = self.request("wrong-device"); wrong["device_id"] = "other"
        self.assertIsNone(self.server.handle(wrong, self.now))
        self.assertEqual(value["decision"], "granted")

    def test_stale_occupied_event_does_not_reactivate_consumed_code(self):
        self.server.handle(self.request(), self.now)
        self.server.observe({"schema_version": 4, "type": "event", "device_id": self.device,
            "event": "state_changed", "shipment_id": self.deposit["shipment_id"], "to": "OCCUPIED"}, self.now)
        self.assertFalse(self.server.take_notifications())
        self.assertEqual(self.server.handle(self.request("other"), self.now)["decision"], "denied")

    def test_expired_code_and_full_device(self):
        self.server.db.execute("UPDATE shipments SET expires=?", (self.now,))
        self.server.db.commit()
        self.assertEqual(self.server.handle(self.request(), self.now)["decision"], "denied")
        request = self.request("deposit-full");request["operation"] = "deposit";request.pop("code")
        self.assertEqual(self.server.handle(request, self.now)["decision"], "full")

    def test_online_status_payload_is_not_a_snapshot(self):
        self.server.observe(True, self.now)
        self.server.observe(False, self.now)
        self.assertIsNone(self.server.handle([], self.now))


if __name__ == "__main__":
    unittest.main()
