"""Transactional schema-v4 authorization; independent of HTTP and MQTT clients."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
import uuid
import base64
from cryptography.fernet import Fernet
from app.core.config import settings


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
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS shipments(
            shipment TEXT PRIMARY KEY, device TEXT, slot INTEGER, state TEXT,
            digest TEXT, expires INTEGER, command TEXT);
          CREATE UNIQUE INDEX IF NOT EXISTS occupied_slot ON shipments(device,slot)
            WHERE state IN ('pending','ready','reserved','opening');
          CREATE TABLE IF NOT EXISTS access_cache(
            device TEXT, request TEXT, fingerprint TEXT, response TEXT,
            PRIMARY KEY(device,request));
          CREATE TABLE IF NOT EXISTS access_limits(
            device TEXT PRIMARY KEY, failures INTEGER, blocked_until INTEGER);
          CREATE TABLE IF NOT EXISTS auth_snapshots(device TEXT PRIMARY KEY, payload TEXT);
          CREATE TABLE IF NOT EXISTS recipients(shipment TEXT PRIMARY KEY, phone TEXT, email TEXT);
          CREATE TABLE IF NOT EXISTS deliveries(shipment TEXT PRIMARY KEY, payload BLOB, sent INTEGER DEFAULT 0);
          CREATE TABLE IF NOT EXISTS device_events(event_id TEXT PRIMARY KEY, payload TEXT);
          CREATE TABLE IF NOT EXISTS device_results(command TEXT PRIMARY KEY, payload TEXT);
          -- Append-only state history for statistics. Triggers keep it out of the authorization logic.
          CREATE TABLE IF NOT EXISTS shipment_history(shipment TEXT, device TEXT, slot INTEGER, state TEXT, at INTEGER);
          CREATE INDEX IF NOT EXISTS shipment_history_at ON shipment_history(at);
          CREATE TRIGGER IF NOT EXISTS shipment_history_insert AFTER INSERT ON shipments BEGIN
            INSERT INTO shipment_history VALUES(new.shipment, new.device, new.slot, new.state,
              CAST(strftime('%s','now') AS INTEGER));
          END;
          CREATE TRIGGER IF NOT EXISTS shipment_history_update AFTER UPDATE OF state ON shipments
            WHEN old.state IS NOT new.state BEGIN
            INSERT INTO shipment_history VALUES(new.shipment, new.device, new.slot, new.state,
              CAST(strftime('%s','now') AS INTEGER));
          END;
        """)
        # How far the state history has been copied to the admin log. A ledger that predates the
        # log starts from its latest row instead of replaying old shipments.
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS log_cursor(id INTEGER PRIMARY KEY, position INTEGER);
          INSERT OR IGNORE INTO log_cursor SELECT 1, COALESCE(MAX(rowid),0) FROM shipment_history;
        """)
        self.db.commit()

    @contextmanager
    def transaction(self):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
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
                    self.db.execute("INSERT OR REPLACE INTO access_limits VALUES(?,?,?)", (self.device, 0, 0))
                    response.update(decision="granted", id=uuid.uuid4().hex, op="pickup", locker=slot,
                                    shipment_id=shipment, expires_at=min(expires, dnow+self.config.grant_seconds))
                else:
                    failures += 1
                    blocked = now+self.config.block_seconds if failures >= self.config.max_attempts else 0
                    self.db.execute("INSERT OR REPLACE INTO access_limits VALUES(?,?,?)", (self.device, failures, blocked))
                    response.update(decision="locked" if blocked else "denied")
                    if blocked:
                        response["retry_after_ms"] = self.config.block_seconds*1000
            self.db.execute("INSERT INTO access_cache VALUES(?,?,?,?)",
                            (self.device, identifier, fingerprint, json.dumps(response)))
            return response

    def observe(self, message, now=None, retained=False):
        now = int(time.time()) if now is None else now
        if not isinstance(message, dict) or message.get("schema_version") != 4 or message.get("device_id") != self.device:
            return
        with self.transaction():
            if message.get("type") == "event":
                self.db.execute("INSERT OR REPLACE INTO device_events VALUES(?,?)", (message["event_id"], json.dumps(message)))
            if message.get("type") == "command_result":
                self.db.execute("INSERT OR REPLACE INTO device_results VALUES(?,?)", (message["id"], json.dumps(message)))
            if message.get("type") == "telemetry":
                if not retained:
                    self.live_at = now
                    stamp = message.get("timestamp")
                    # Only trust a plausible, live device timestamp (null/0 means "clock unset").
                    if type(stamp) is int and stamp >= 1700000000 and abs(stamp - now) <= 3600:
                        self.clock_offset = stamp - now
                self.db.execute("INSERT OR REPLACE INTO auth_snapshots VALUES(?,?)", (self.device, json.dumps(message)))
                observations = [(slot.get("shipment_id"), slot.get("state")) for slot in message.get("lockers", [])]
            elif message.get("type") == "event" and message.get("event") == "state_changed":
                observations = [(message.get("shipment_id"), message.get("to"))]
            elif message.get("type") == "command_result":
                if message.get("result") != "accepted":
                    self.db.execute("UPDATE shipments SET state='cancelled' WHERE command=? AND state='pending'", (message.get("id"),))
                return
            else:
                return
            for shipment, physical in observations:
                row = self.db.execute("SELECT state FROM shipments WHERE shipment=? AND device=?", (shipment, self.device)).fetchone()
                if not row:
                    continue
                state = row[0]
                if state == "pending" and physical == "OCCUPIED":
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
            return [dict(json.loads(self.cipher.decrypt(payload)), email=email) for payload,email in rows]

    def delivered(self, shipment):
        with self.transaction():
            self.db.execute("UPDATE deliveries SET sent=1,payload=NULL WHERE shipment=?", (shipment,))

    def packages(self):
        with self.lock:
            rows = self.db.execute("SELECT s.shipment,s.slot,s.state,s.expires,r.phone,r.email FROM shipments s LEFT JOIN recipients r ON s.shipment=r.shipment WHERE s.device=? ORDER BY s.rowid DESC", (self.device,)).fetchall()
            return [dict(zip(("shipment_id","slot_id","state","expires_at","receiver_phone","receiver_email"), row)) for row in rows]

    def history(self, since):
        """State changes since `since` (epoch seconds), oldest first: (shipment, slot, state, at)."""
        with self.lock:
            return self.db.execute("SELECT shipment,slot,state,at FROM shipment_history WHERE device=? AND at>=? ORDER BY at,rowid",
                                   (self.device, since)).fetchall()

    def unlogged_history(self):
        """State changes not yet in the admin log: (position, shipment, slot, state, at)."""
        with self.lock:
            return self.db.execute(
                "SELECT rowid,shipment,slot,state,at FROM shipment_history WHERE device=? AND rowid>"
                "COALESCE((SELECT position FROM log_cursor WHERE id=1),0) ORDER BY rowid", (self.device,)).fetchall()

    def mark_logged(self, position):
        with self.transaction():
            self.db.execute("INSERT OR REPLACE INTO log_cursor VALUES(1,?)", (position,))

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
