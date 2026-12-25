"""Transactional schema-v4 authorization; independent of HTTP and MQTT clients."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import uuid
import base64
from cryptography.fernet import Fernet
from app.core.config import settings
from app.device.ledger import open_ledger


@dataclass(frozen=True)
class AuthConfig:
    code_ttl: int = 86400
    max_attempts: int = 3
    block_seconds: int = 120
    grant_seconds: int = 10

    def __post_init__(self):
        if not (1 <= self.code_ttl <= 604800 and 1 <= self.max_attempts <= 10 and
                1 <= self.block_seconds <= 600 and 1 <= self.grant_seconds <= 30):
            raise ValueError("Invalid authorization timing or attempt limits")


class Authorization:
    def __init__(self, path, key, device="smart-locker-01", config=AuthConfig(), max_age=60):
        if len(key) < 32:
            raise ValueError("Use at least 32 bytes of server key material")
        self.key, self.device, self.config = key, device, config
        self.cipher = Fernet(base64.urlsafe_b64encode(hashlib.sha256(key + b"delivery").digest()))
        self.max_age = max_age
        self.live_at = 0  # A retained snapshot after restart cannot authorize a deposit.
        # Device wall clock minus server wall clock, measured from live telemetry. Grants and the
        # request freshness window are expressed in the device's own clock, so a device whose clock
        # is off (for example the Wokwi simulator when it runs slower than real time) still works.
        self.clock_offset = 0
        self.alerts = []  # (subject, text) emails to the administrator, sent by the MQTT service
        self.lock = threading.Lock()
        self.owner = uuid.uuid4().hex  # this backend, when several share one ledger
        self.db = open_ledger(path)
        if self.db.shared:
            self._check_key()

    def _check_key(self):
        """Pickup codes are only valid with the key they were made with, so every backend needs the same one."""
        fingerprint = hmac.new(self.key, b"ledger-key", hashlib.sha256).hexdigest()
        self.db.execute("INSERT INTO ledger_key VALUES(1,?) ON CONFLICT(id) DO NOTHING", (fingerprint,))
        saved = self.db.execute("SELECT fingerprint FROM ledger_key WHERE id=1").fetchone()[0]
        if not hmac.compare_digest(saved, fingerprint):
            self.db.close()
            raise RuntimeError("DEVICE_KEY_FILE differs from the key this database was created with; "
                               "copy device.key from the first backend")

    @contextmanager
    def transaction(self):
        with self.lock:
            self.db.begin()
            try:
                yield
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise

    def digest(self, device, shipment, code):
        return hmac.new(self.key, f"{device}:{shipment}:{code}".encode(), hashlib.sha256).hexdigest()

    def device_now(self, now=None):
        """Current time on the device's clock (server time plus the measured offset)."""
        return (int(time.time()) if now is None else now) + self.clock_offset

    SAVE_LIMIT = ("INSERT INTO access_limits VALUES(?,?,?) ON CONFLICT(device) "
                  "DO UPDATE SET failures=excluded.failures, blocked_until=excluded.blocked_until")
    CLAIM_SECONDS = 60  # another backend takes over an unsent code after this long
    UNACTED_SECONDS = 30  # well past the grant lifetime: the device can no longer act on it

    def take_alerts(self):
        with self.lock:
            alerts, self.alerts = self.alerts, []
            return alerts

    def device_live(self, now=None):
        """True while the device has sent live telemetry recently enough to act on it."""
        now = int(time.time()) if now is None else now
        return bool(self.live_at) and 0 <= now-self.live_at <= self.max_age

    def refusal(self, selected=0, now=None):
        """Why no deposit can be allocated (to the given compartment, or to any), for the shipper."""
        if not self.device_live(now):
            return "Tủ đang mất kết nối, hãy thử lại sau"
        with self.lock:
            saved = self.db.execute("SELECT payload FROM auth_snapshots WHERE device=?", (self.device,)).fetchone()
            busy = {row[0] for row in self.db.execute(
                "SELECT slot FROM shipments WHERE device=? AND state IN ('pending','ready','reserved','opening')", (self.device,))}
        snapshot = json.loads(saved[0]) if saved else {}
        if not snapshot.get("healthy"):
            return "Tủ đang lỗi thiết bị"
        reasons = []
        for slot in snapshot.get("lockers", []):
            number = slot.get("id")
            if selected and number != selected:
                continue
            if number in busy:
                why = "đang có đơn chưa xong"
            elif slot.get("state") == "FAULT":
                why = "đang lỗi, cần quản trị viên xử lý"
            elif slot.get("state") != "EMPTY":
                why = "đang bận"
            elif not slot.get("door_closed"):
                why = "cửa đang mở"
            elif slot.get("parcel_present"):
                why = "đang có vật bên trong"
            else:
                why = "đang bận"
            reasons.append(f"ngăn {number} {why}")
        return "Không còn ngăn nhận hàng: " + ", ".join(reasons) if reasons else "Không còn ngăn nhận hàng"

    def _deposit(self, now, selected=0):
        if not self.live_at or not 0 <= now-self.live_at <= self.max_age:
            return None
        saved = self.db.execute("SELECT payload FROM auth_snapshots WHERE device=?", (self.device,)).fetchone()
        if not saved:
            return None
        snapshot = json.loads(saved[0])
        if not snapshot.get("healthy"):
            return None
        for slot in snapshot.get("lockers", []):
            number = slot.get("id")
            if (type(number) is not int or not 1 <= number <= settings.TOTAL_SLOTS or
                (selected and number != selected) or slot.get("state") != "EMPTY" or
                slot.get("door_closed") is not True or slot.get("parcel_present") is not False or
                slot.get("lock_command_active") is not False):
                continue
            if self.db.execute("SELECT 1 FROM shipments WHERE device=? AND slot=? AND state IN ('pending','ready','reserved','opening')", (self.device, number)).fetchone():
                continue
            shipment, command_id = uuid.uuid4().hex, uuid.uuid4().hex
            self.db.execute("INSERT INTO shipments VALUES(?,?,?,?,?,?,?)",
                            (shipment, self.device, number, "pending", None, 0, command_id))
            self.db.execute("INSERT INTO timers(shipment,created) VALUES(?,?)", (shipment, now))
            return {"id": command_id, "op": "deposit", "locker": number,
                    "shipment_id": shipment, "expires_at": self.device_now(now) + self.config.grant_seconds}
        return None

    def issue_deposit(self, selected=0, now=None, phone="", email=None):
        with self.transaction():
            command = self._deposit(int(time.time()) if now is None else now, selected)
            if command:
                self.db.execute("INSERT INTO recipients VALUES(?,?,?)", (command["shipment_id"], phone, email))
            return command

    def handle(self, request, now=None):
        now = int(time.time()) if now is None else now
        if not isinstance(request, dict):
            return None
        identifier, operation = request.get("request_id"), request.get("operation")
        expires = request.get("expires_at")
        if (request.get("schema_version") != 4 or request.get("type") != "access_request" or
            request.get("device_id") != self.device or not isinstance(identifier, str) or
            not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", identifier) or
            operation not in ("deposit", "pickup") or type(expires) is not int):
            return None
        code = request.get("code", "")
        if operation == "pickup" and (not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code)):
            return None
        base = {"schema_version": 4, "type": "access_response", "device_id": self.device,
                "request_id": identifier, "decision": "unavailable"}
        fingerprint = hmac.new(self.key, json.dumps(request, sort_keys=True).encode(), hashlib.sha256).hexdigest()
        with self.transaction():
            cached = self.db.execute("SELECT fingerprint,response FROM access_cache WHERE device=? AND request=?", (self.device, identifier)).fetchone()
            dnow = self.device_now(now)  # `expires` comes from the device, so compare in its clock
            if cached:
                if not hmac.compare_digest(cached[0], fingerprint):
                    return base
                response = json.loads(cached[1])
                return response if dnow < expires and dnow < response.get("expires_at", expires) else base
            if not dnow < expires <= dnow + 30:
                return base
            response = dict(base)
            limit = self.db.execute("SELECT failures,blocked_until FROM access_limits WHERE device=?", (self.device,)).fetchone()
            failures, blocked = limit or (0, 0)
            if blocked > now:
                response.update(decision="locked", retry_after_ms=(blocked-now)*1000)
            elif operation == "deposit":
                command = self._deposit(now)
                response.update(decision="granted" if command else "full")
                if command:
                    response.update(command)
            else:
                if blocked:
                    failures = 0
                match = None
                for row in self.db.execute("SELECT shipment,slot,digest,expires FROM shipments WHERE device=? AND state='ready'", (self.device,)):
                    if now < row[3] and hmac.compare_digest(row[2], self.digest(self.device, row[0], code)):
                        match = row
                        break
                if match:
                    shipment, slot, _, _ = match
                    self.db.execute("UPDATE shipments SET state='reserved' WHERE shipment=? AND state='ready'", (shipment,))
                    self.db.execute(self.SAVE_LIMIT, (self.device, 0, 0))
                    response.update(decision="granted", id=uuid.uuid4().hex, op="pickup", locker=slot,
                                    shipment_id=shipment, expires_at=min(expires, dnow+self.config.grant_seconds))
                    self.db.execute("INSERT INTO timers(shipment,granted,grant_id) VALUES(?,?,?) ON CONFLICT(shipment) "
                                    "DO UPDATE SET granted=excluded.granted, grant_id=excluded.grant_id",
                                    (shipment, now, response["id"]))
                else:
                    failures += 1
                    blocked = now+self.config.block_seconds if failures >= self.config.max_attempts else 0
                    self.db.execute(self.SAVE_LIMIT, (self.device, failures, blocked))
                    response.update(decision="locked" if blocked else "denied")
                    if blocked:
                        response["retry_after_ms"] = self.config.block_seconds*1000
                        self.alerts.append(("Smart Locker security alert",
                                            f"Pickup blocked after {failures} wrong codes."))
            self.db.execute("INSERT INTO access_cache VALUES(?,?,?,?)",
                            (self.device, identifier, fingerprint, json.dumps(response)))
            return response

    def observe(self, message, now=None, retained=False):
        now = int(time.time()) if now is None else now
        if not isinstance(message, dict) or message.get("schema_version") != 4 or message.get("device_id") != self.device:
            return
        with self.transaction():
            if message.get("type") == "event":
                forced = (message.get("event") == "state_changed" and message.get("to") == "FAULT"
                          and message.get("from") in ("OCCUPIED", "EXPIRED") and message.get("door_closed") is False)
                unstable = message.get("event") == "sensor_unstable"
                new = (forced or unstable) and not self.db.execute("SELECT 1 FROM device_events WHERE event_id=?",
                                                                   (message["event_id"],)).fetchone()
                if forced and new:
                    self.alerts.append(("Smart Locker security alert",
                                        f"Compartment {message.get('locker')} was opened without authorization."))
                if unstable and new:
                    self.alerts.append(("Smart Locker sensor warning",
                                        f"The parcel sensor of compartment {message.get('locker')} does not give a steady reading."))
                self.db.execute("INSERT INTO device_events VALUES(?,?) ON CONFLICT(event_id) DO UPDATE SET payload=excluded.payload", (message["event_id"], json.dumps(message)))
            if message.get("type") == "command_result":
                self.db.execute("INSERT INTO device_results VALUES(?,?) ON CONFLICT(command) DO UPDATE SET payload=excluded.payload", (message["id"], json.dumps(message)))
            if message.get("type") == "telemetry":
                if not retained:
                    self.live_at = now
                    stamp = message.get("timestamp")
                    # Only trust a plausible, live device timestamp (null/0 means "clock unset").
                    if type(stamp) is int and stamp >= 1700000000 and abs(stamp - now) <= 3600:
                        self.clock_offset = stamp - now
                self.db.execute("INSERT INTO auth_snapshots VALUES(?,?) ON CONFLICT(device) DO UPDATE SET payload=excluded.payload", (self.device, json.dumps(message)))
                observations = [(slot.get("shipment_id"), slot.get("state")) for slot in message.get("lockers", [])]
            elif message.get("type") == "event" and message.get("event") == "state_changed":
                observations = [(message.get("shipment_id"), message.get("to"))]
            elif message.get("type") == "command_result":
                if message.get("result") != "accepted":
                    self.db.execute("UPDATE shipments SET state='cancelled' WHERE command=? AND state='pending'", (message.get("id"),))
                    # A refused pickup grant leaves the code usable.
                    self.db.execute("UPDATE shipments SET state='ready' WHERE state='reserved' AND shipment IN "
                                    "(SELECT shipment FROM timers WHERE grant_id=?)", (message.get("id"),))
                return
            elif message.get("type") == "event" and message.get("event") == "sensor_changed":
                observations = []
            else:
                return
            # An admin opening takes the compartment over once the door really moves: until then the
            # parcel is untouched. A retained snapshot is old news.
            if message.get("type") == "telemetry" and not retained:
                for slot in message.get("lockers", []):
                    if slot.get("state") == "ADMIN_OPEN" and slot.get("door_closed") is False:
                        # By slot, so that a shipment the device no longer knows about is released too.
                        self.db.execute("UPDATE shipments SET state='cancelled' WHERE device=? AND slot=? AND state IN ('pending','ready','reserved','opening','fault')",
                                        (self.device, slot.get("id")))
                    # A deposit the device never took up, and a pickup grant it never acted on.
                    self.db.execute("UPDATE shipments SET state='cancelled' WHERE device=? AND slot=? AND state='pending' AND shipment!=? "
                                    "AND COALESCE((SELECT created FROM timers t WHERE t.shipment=shipments.shipment),0)<=?",
                                    (self.device, slot.get("id"), slot.get("shipment_id") or "", now-self.UNACTED_SECONDS))
                    if slot.get("state") == "OCCUPIED":
                        self.db.execute("UPDATE shipments SET state='ready' WHERE shipment=? AND state='reserved' "
                                        "AND COALESCE((SELECT granted FROM timers t WHERE t.shipment=shipments.shipment),0)<=?",
                                        (slot.get("shipment_id"), now-self.UNACTED_SECONDS))
            # By shipment id as well: the queued events still arrive if the backend missed the opening.
            kind, source, target = message.get("event"), message.get("from"), message.get("to")
            if message.get("type") == "event" and (
                    (source == "ADMIN_OPEN" and target == "EMPTY") or
                    (target == "ADMIN_OPEN" and kind in ("state_changed", "sensor_changed") and message.get("door_closed") is False)):
                self.db.execute("UPDATE shipments SET state='cancelled' WHERE shipment=? AND device=? AND state IN ('pending','ready','reserved','opening','fault')",
                                (message.get("shipment_id"), self.device))
            # An admin order over a pickup whose door never moved: the parcel is still there.
            if message.get("type") == "event" and source == "ADMIN_OPEN" and target == "OCCUPIED":
                self.db.execute("UPDATE shipments SET state='ready' WHERE shipment=? AND device=? AND state='opening'",
                                (message.get("shipment_id"), self.device))
            for shipment, physical in observations:
                row = self.db.execute("SELECT state FROM shipments WHERE shipment=? AND device=?", (shipment, self.device)).fetchone()
                if not row:
                    continue
                state = row[0]
                # EXPIRED means the parcel was left in after an opening and no code can collect it.
                if state in ("pending", "ready", "reserved", "opening", "fault") and physical == "EXPIRED":
                    self.db.execute("UPDATE shipments SET state='cancelled' WHERE shipment=?", (shipment,))
                elif state == "pending" and physical == "OCCUPIED":
                    for _ in range(32):
                        code = f"{secrets.randbelow(1000000):06d}"
                        active = self.db.execute("SELECT shipment,digest FROM shipments WHERE device=? AND digest IS NOT NULL AND state IN ('ready','reserved','opening')", (self.device,)).fetchall()
                        if all(not hmac.compare_digest(digest,self.digest(self.device,other,code)) for other,digest in active):
                            break
                    else:
                        raise RuntimeError("Unable to allocate a unique active pickup code")
                    self.db.execute("UPDATE shipments SET state='ready',digest=?,expires=? WHERE shipment=?",
                                    (self.digest(self.device, shipment, code), now+self.config.code_ttl, shipment))
                    delivery = {"device_id": self.device, "shipment_id": shipment, "code": code,
                                "slot_id": self.db.execute("SELECT slot FROM shipments WHERE shipment=?", (shipment,)).fetchone()[0],
                                "expires_at": now+self.config.code_ttl}
                    encrypted = self.cipher.encrypt(json.dumps(delivery).encode())
                    self.db.execute("INSERT INTO deliveries(shipment,payload) VALUES(?,?)", (shipment, encrypted))
                elif state in ("reserved", "opening") and physical == "PICKING_UP":
                    self.db.execute("UPDATE shipments SET state='opening' WHERE shipment=?", (shipment,))
                elif state in ("reserved", "opening") and physical == "EMPTY":
                    self.db.execute("UPDATE shipments SET state='completed' WHERE shipment=?", (shipment,))
                elif state in ("pending", "ready", "reserved", "opening") and physical == "FAULT":
                    self.db.execute("UPDATE shipments SET state='fault' WHERE shipment=?", (shipment,))

    def take_notifications(self):
        with self.lock:
            rows = self.db.execute("SELECT d.payload,r.email FROM deliveries d JOIN shipments s ON s.shipment=d.shipment LEFT JOIN recipients r ON r.shipment=d.shipment WHERE d.sent=0 AND s.state='ready' AND s.expires>?", (int(time.time()),)).fetchall()
        if self.db.shared:
            rows = [row for row in rows if self._claim(json.loads(self.cipher.decrypt(row[0]))["shipment_id"])]
        return [dict(json.loads(self.cipher.decrypt(payload)), email=email) for payload,email in rows]

    def _claim(self, shipment):
        """True while this backend is the one that sends the pickup code of a shipment."""
        now = int(time.time())
        with self.transaction():
            if self.db.execute("SELECT 1 FROM deliveries WHERE shipment=? AND sent=1", (shipment,)).fetchone():
                return False
            return self.db.execute("INSERT INTO delivery_claims VALUES(?,?,?) ON CONFLICT(shipment) "
                                   "DO UPDATE SET owner=excluded.owner, until=excluded.until "
                                   "WHERE delivery_claims.owner=excluded.owner OR delivery_claims.until<=?",
                                   (shipment, self.owner, now+self.CLAIM_SECONDS, now)).rowcount == 1

    def delivered(self, shipment):
        with self.transaction():
            self.db.execute("UPDATE deliveries SET sent=1,payload=NULL WHERE shipment=?", (shipment,))

    def packages(self):
        with self.lock:
            # delivery_overdue: the code has been ready for 5 minutes and still has not been sent.
            rows = self.db.execute("SELECT s.shipment,s.slot,s.state,s.expires,r.phone,r.email,"
                                   "s.state='ready' AND d.sent=0 AND ?>s.expires-?+300 "
                                   "FROM shipments s LEFT JOIN recipients r ON s.shipment=r.shipment "
                                   "LEFT JOIN deliveries d ON s.shipment=d.shipment WHERE s.device=? ORDER BY s.rowid DESC",
                                   (int(time.time()), self.config.code_ttl, self.device)).fetchall()
            keys = ("shipment_id","slot_id","state","expires_at","receiver_phone","receiver_email","delivery_overdue")
            return [dict(zip(keys, row), delivery_overdue=bool(row[-1])) for row in rows]

    def history(self, since):
        """State changes since `since` (epoch seconds), oldest first: (shipment, slot, state, at)."""
        with self.lock:
            return self.db.execute("SELECT shipment,slot,state,at FROM shipment_history WHERE device=? AND at>=? ORDER BY at,rowid",
                                   (self.device, since)).fetchall()

    UNLOGGED = ("SELECT rowid,shipment,slot,state,at FROM shipment_history WHERE device=? AND rowid>"
                "COALESCE((SELECT position FROM log_cursor WHERE id=1),0) ORDER BY rowid")

    def take_unlogged_history(self):
        """State changes not yet in the admin log, handed out once: (shipment, slot, state, at)."""
        with self.lock:
            if not self.db.execute(self.UNLOGGED, (self.device,)).fetchone():
                return []
        with self.transaction():
            rows = self.db.execute(self.UNLOGGED, (self.device,)).fetchall()
            if rows:
                self.db.execute("UPDATE log_cursor SET position=? WHERE id=1", (rows[-1][0],))
            return [row[1:] for row in rows]

    def set_online(self, online):
        """Stores the connection status; True if it differs from the stored one."""
        with self.transaction():
            return self.db.execute("INSERT INTO device_status VALUES(?,?) ON CONFLICT(device) "
                                   "DO UPDATE SET online=excluded.online WHERE device_status.online<>excluded.online",
                                   (self.device, int(online))).rowcount == 1

    def add_admin_command(self, command, slot):
        with self.transaction():
            self.db.execute("INSERT INTO admin_commands VALUES(?,?)", (command, slot))

    def take_admin_command(self, command):
        """The compartment of an opening an administrator asked for, once; None for other commands."""
        with self.transaction():
            row = self.db.execute("SELECT slot FROM admin_commands WHERE command=?", (command,)).fetchone()
            self.db.execute("DELETE FROM admin_commands WHERE command=?", (command,))
            return row[0] if row else None

    def is_new_event(self, message):
        """False for a retransmission. Compares the content, because event numbers restart when a
        board's flash is erased."""
        with self.lock:
            row = self.db.execute("SELECT payload FROM device_events WHERE event_id=?",
                                  (message.get("event_id"),)).fetchone()
        return row is None or json.loads(row[0]) != message

    def shipment_command(self, command):
        """(shipment, slot) of the deposit a command belongs to, or None."""
        with self.lock:
            return self.db.execute("SELECT shipment,slot FROM shipments WHERE command=? AND device=?",
                                   (command, self.device)).fetchone()

    def uncollected(self, now=None):
        """Parcels still inside whose pickup code has expired: (shipment, slot, expires)."""
        now = int(time.time()) if now is None else now
        with self.lock:
            return self.db.execute("SELECT shipment,slot,expires FROM shipments WHERE device=? AND state='ready' AND expires<=?",
                                   (self.device, now)).fetchall()

    def command_result(self, identifier):
        with self.lock:
            row = self.db.execute("SELECT payload FROM device_results WHERE command=?", (identifier,)).fetchone()
            return json.loads(row[0]) if row else None
