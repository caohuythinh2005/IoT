"""Shipment history, connectivity events and the admin statistics built from them."""
import json
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.models import SystemLog
from app.db.session import Base
from app.device import events
from app.device.authorization import Authorization
from app.device.handlers import DeviceGateway
from app.services import stats

DEVICE = "smart-locker-01"


def setUpModule():
    """These cases cover several compartments, whatever config/cabinet.json says."""
    patcher = mock.patch.object(settings, "TOTAL_SLOTS", 4)
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def snapshot(occupied=None):
    occupied = occupied or {}
    return {"schema_version": 4, "type": "telemetry", "device_id": DEVICE, "healthy": True,
            "lockers": [{"id": i, "state": "OCCUPIED" if i in occupied else "EMPTY", "door_closed": True,
                         "parcel_present": i in occupied, "lock_command_active": False,
                         "shipment_id": occupied.get(i, "")} for i in range(1, 5)]}


class StatsTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1] / "build/tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.auth = Authorization(str(Path(self.temp.name) / "device.sqlite3"), b"test-only-key-material-32-bytes!!")
        engine = create_engine(f"sqlite:///{Path(self.temp.name) / 'app.db'}")
        Base.metadata.create_all(engine)
        self.sessions = sessionmaker(bind=engine)
        # Triggers stamp history with the wall clock, so the flow runs at real time.
        self.now = int(time.time())

    def tearDown(self):
        self.auth.db.close()
        self.temp.cleanup()

    def deposit(self, slot):
        self.auth.observe(snapshot(), self.now)
        command = self.auth.issue_deposit(selected=slot, now=self.now, email="r@example.com")
        self.auth.observe(snapshot({slot: command["shipment_id"]}), self.now)
        return command["shipment_id"]

    def test_history_records_every_state_change(self):
        shipment = self.deposit(2)
        states = [row[2] for row in self.auth.history(0) if row[0] == shipment]
        self.assertEqual(states, ["pending", "ready"])

    def test_daily_counts_uncollected_and_connection_failures(self):
        collected = self.deposit(1)
        self.deposit(2)
        with self.auth.transaction():
            self.auth.db.execute("UPDATE shipments SET state='completed' WHERE shipment=?", (collected,))
            self.auth.db.execute("UPDATE shipments SET expires=? WHERE state='ready'", (self.now - 60,))
        with self.sessions() as db:
            db.add(SystemLog(event_type=events.DEVICE_OFFLINE))
            db.add(SystemLog(event_type=events.DEVICE_ONLINE))
            db.add(SystemLog(event_type="CABINET_UPDATED"))
            db.commit()
            result = stats.build(db, self.auth, days=7, tz_minutes=420, now=self.now)

        self.assertEqual(len(result.daily), 7)
        today = result.daily[-1]
        self.assertEqual((today.deposits, today.pickups, today.uncollected, today.connection_failures), (2, 1, 1, 1))
        self.assertEqual((result.today.deposits, result.month.pickups, result.uncollected_now), (2, 1, 1))
        self.assertEqual([(s.slot_id, s.deposits) for s in result.by_slot], [(1, 1), (2, 1)])
        self.assertEqual([e.event_type for e in result.recent_connection_events], [events.DEVICE_ONLINE, events.DEVICE_OFFLINE])
        self.assertIsNotNone(result.today.avg_pickup_minutes)

    def test_days_follow_the_callers_time_zone(self):
        self.deposit(1)
        with self.sessions() as db:
            result = stats.build(db, self.auth, days=1, tz_minutes=420, now=self.now)
        local_today = datetime.fromtimestamp(self.now, timezone(timedelta(hours=7))).date()
        self.assertEqual(result.daily[0].date, local_today)

    def test_online_status_logs_transitions_but_not_a_retained_seed(self):
        gateway = DeviceGateway(self.auth, self.sessions, lambda *_: None)
        topic = f"locker/{DEVICE}/online"
        gateway.receive(topic, json.dumps(True), retained=True)
        gateway.receive(topic, json.dumps(True))
        gateway.receive(topic, json.dumps(False))
        gateway.receive(topic, json.dumps(True))
        with self.sessions() as db:
            logged = [row.event_type for row in db.query(SystemLog).order_by(SystemLog.id)]
        self.assertEqual(logged, [events.DEVICE_OFFLINE, events.DEVICE_ONLINE])


if __name__ == "__main__":
    unittest.main()
