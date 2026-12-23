"""Schema-v4 integration boundary shared by MQTT and integration tests."""
import time
from datetime import datetime, timezone
from app.db.models import LockerSlot, DeviceRegistry
from app.device import events
from app.device.protocol import decode


class DeviceGateway:
    def __init__(self, authorization, sessions, publish, allow_demo=False):
        self.auth, self.sessions, self.publish = authorization, sessions, publish
        self.allow_demo = allow_demo
        self.device_online = None  # unknown until the first /online message

    def receive(self, topic, payload, retained=False, now=None):
        now = int(time.time()) if now is None else now
        kind, value = decode(topic, payload, self.auth.device, retained)
        prefix = f"locker/{self.auth.device}"
        if kind == "online":
            if value is False:
                self.auth.live_at = 0
            # A retained status only seeds the state: it is old news, not a new outage.
            if self.device_online is not None and value != self.device_online or self.device_online is None and not retained:
                events.record(self.sessions, events.DEVICE_ONLINE if value else events.DEVICE_OFFLINE, self.auth.device)
            self.device_online = bool(value)
            return
        if kind == "auth_request":
            if value.get("operation") == "deposit" and not self.allow_demo:
                response = {"schema_version":4,"type":"access_response","device_id":self.auth.device,
                            "request_id":value.get("request_id", ""),"decision":"unavailable"}
            else:
                response = self.auth.handle(value, now)
            if response:
                self.publish(prefix+"/auth_response", response)
            return
        self.auth.observe(value, now, retained)
        if kind == "state":
            with self.sessions() as db:
                dev = db.get(DeviceRegistry, self.auth.device)
                if dev is None:
                    dev = DeviceRegistry(device_id=self.auth.device)
                    db.add(dev)
                dev.fw_ver = value.get("firmware")
                dev.total_slots = len(value["lockers"])
                if not retained:
                    dev.last_heartbeat = datetime.fromtimestamp(now, timezone.utc)
                for item in value["lockers"]:
                    slot = db.get(LockerSlot, item["id"])
                    if slot is None:
                        slot = LockerSlot(slot_id=item["id"])
                        db.add(slot)
                    slot.status = item["state"]
                    slot.door = "CLOSED" if item["door_closed"] else "OPEN"
                    slot.package = item["parcel_present"]
                    slot.lock = "UNLOCKED" if item["lock_command_active"] else "LOCKED"
                    slot.rssi = value.get("network", {}).get("rssi_dbm", 0)
                    slot.last_update = value.get("timestamp") or 0
                db.commit()
        if kind == "events":
            self.publish(prefix+"/event_ack", {"event_id":value["event_id"]})
