"""Schema-v4 integration boundary shared by MQTT and integration tests."""
import time
from datetime import datetime, timezone
from app.db.models import LockerSlot, DeviceRegistry
from app.device import audit, events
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
            changed = self.auth.set_online(value)
            outage_or_return = value != self.device_online if self.device_online is not None else not retained
            # With several backends, only the one that stores the change logs it.
            if outage_or_return and (changed or not self.auth.db.shared):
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
                audit.shipments(self.sessions, self.auth)
            return
        # Looked up before observe(), which stores the event and may cancel the shipment.
        changed = kind == "events" and value.get("event") == "state_changed" and self.auth.is_new_event(value)
        deposit = self.auth.shipment_command(value.get("id")) if kind == "ack" else None
        first_result = deposit and not value.get("replay") and not self.auth.command_result(value["id"])
        self.auth.observe(value, now, retained)
        if changed:
            audit.compartment(self.sessions, value)
        slot_id = self.auth.take_admin_command(value["id"]) if kind == "ack" else None
        if slot_id is not None:
            accepted = value.get("result") == "accepted"
            events.record(self.sessions, audit.ADMIN_OPEN_ACCEPTED if accepted else audit.ADMIN_OPEN_REJECTED,
                          f"command={value['id']}" + ("" if accepted else f" · {value.get('result')}"), slot_id=slot_id)
        if first_result:
            accepted = value.get("result") == "accepted"
            events.record(self.sessions, audit.DEPOSIT_ACCEPTED if accepted else audit.DEPOSIT_REJECTED,
                          f"#{audit.short(deposit[0])}" + ("" if accepted else f" · {value.get('result')}"),
                          slot_id=deposit[1])
        audit.shipments(self.sessions, self.auth)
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
