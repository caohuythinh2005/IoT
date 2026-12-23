"""MQTT integration receiver / interactive test client, not a production backend.

python simulation/bridge/receiver.py --self-test  (stdlib only)
pip install -r simulation/bridge/requirements.txt
python simulation/bridge/receiver.py --host 192.168.1.10
"""
import argparse
import json
import os
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from authorization import Authorization, LOCKER_COUNT


class Ledger:
    """Commit to SQLite before generating an application-level event ACK."""
    def __init__(self, path):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, device TEXT, payload TEXT, received_at INTEGER)")
        self.db.execute("CREATE TABLE IF NOT EXISTS snapshots(device TEXT PRIMARY KEY, payload TEXT, received_at INTEGER)")
        self.db.execute("CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY, payload TEXT, received_at INTEGER)")
        self.db.commit()

    def accept(self, topic, payload):
        try:
            data = json.loads(payload)
        except (ValueError, UnicodeDecodeError):
            return None
        if not isinstance(data, dict) or data.get("schema_version") != 4:
            return None
        path = topic.split("/")
        if len(path) != 3 or path[0] != "locker" or data.get("device_id") != path[1]:
            return None
        device, kind = path[1:]
        text = json.dumps(data, separators=(",", ":"))
        now = int(time.time())
        with self.lock, self.db:
            if kind == "events" and data.get("type") == "event":
                event_id = data.get("event_id")
                if not isinstance(event_id, str) or not event_id.startswith(device + ":"):
                    return None
                number = event_id[len(device)+1:]
                if not number.isascii() or not number.isdigit() or not 0 < int(number) < 2**64:
                    return None
                if number != str(int(number)):
                    return None
                self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?)", (event_id, device, text, now))
                ack = (f"locker/{device}/event_ack", json.dumps({"event_id": event_id}))
            elif kind == "state" and data.get("type") == "telemetry":
                self.db.execute("INSERT OR REPLACE INTO snapshots VALUES(?,?,?)", (device, text, now))
                ack = None
            elif kind == "ack" and data.get("type") == "command_result" and isinstance(data.get("id"), str):
                self.db.execute("INSERT OR REPLACE INTO results VALUES(?,?,?)", (data["id"], text, now))
                ack = None
            else:
                return None
        return ack  # Context manager committed BEFORE returning confirmation.


def self_test():
    ledger = Ledger(":memory:")
    value = {"schema_version": 4, "type": "event", "device_id": "smart-locker-01", "event_id": "smart-locker-01:1"}
    topic = "locker/smart-locker-01/events"
    first = ledger.accept(topic, json.dumps(value))
    assert first and first == ledger.accept(topic, json.dumps(value))
    assert ledger.db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1
    assert ledger.accept("locker/other/events", json.dumps(value)) is None
    assert ledger.accept(topic, "{broken") is None
    value["event_id"] = "smart-locker-01:01"
    assert ledger.accept(topic, json.dumps(value)) is None
    print("PASS: receiver commits, deduplicates replay, re-ACKs duplicates, validates topic/device/schema")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    parser.add_argument("--device", default="smart-locker-01")
    parser.add_argument("--db", default="build/server/demo.sqlite3")
    parser.add_argument("--key-file", default="build/server/otp.key")
    parser.add_argument("--tls", action="store_true")
    parser.add_argument("--ca")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.host:
        parser.error("Set --host to your broker; no public broker is selected automatically")
    import paho.mqtt.client as mqtt
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    key_path = Path(args.key_file)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with key_path.open("xb") as stream:
            stream.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    ledger = Ledger(args.db)
    authorization = Authorization(args.db, key_path.read_bytes(), args.device)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="locker-test-" + uuid.uuid4().hex[:12])
    if os.getenv("MQTT_USER"):
        client.username_pw_set(os.environ["MQTT_USER"], os.getenv("MQTT_PASSWORD", ""))
    if args.tls:
        client.tls_set(ca_certs=args.ca)  # Normal CA/hostname verification remains enabled.

    def connected(connection, _userdata, _flags, reason, _properties):
        if reason == 0:
            for suffix in ("state", "events", "ack", "online", "auth_request"):
                connection.subscribe(f"locker/{args.device}/{suffix}", qos=1)
            print(f"Connected. Commands: deposit [1..{LOCKER_COUNT} or 0=auto], "
                  f"open 1..{LOCKER_COUNT}, reset 1..{LOCKER_COUNT}, quit")
        else:
            print("MQTT rejected:", reason)

    def received(connection, _userdata, message):
        try:
            text = message.payload.decode("utf-8")
            value = json.loads(text)
            if message.topic == f"locker/{args.device}/auth_request":
                if message.retain:
                    return
                response = authorization.handle(value)
                if response:
                    connection.publish(f"locker/{args.device}/auth_response", json.dumps(response), qos=1, retain=False)
                return  # Never print or persist the request containing a code.
            print(message.topic, text)
            ack = ledger.accept(message.topic, text)
            authorization.observe(value)
            for notification in authorization.take_notifications():
                print("DEMO DELIVERY (recipient channel):", json.dumps(notification))
            if ack:
                connection.publish(*ack, qos=1, retain=False)
        except (ValueError, UnicodeDecodeError, sqlite3.Error) as error:
            print("Not acknowledged:", error)

    client.on_connect = connected
    client.on_message = received
    client.connect(args.host, args.port or (8883 if args.tls else 1883), 30)
    client.loop_start()
    try:
        while True:
            parts = input().split()
            if not parts:
                continue
            if parts[0] == "quit":
                break
            if parts[0] not in ("deposit", "open", "reset"):
                print(f"Use deposit [0..{LOCKER_COUNT}], open [1..{LOCKER_COUNT}], reset [1..{LOCKER_COUNT}], quit")
                continue
            try:
                locker = int(parts[1]) if len(parts) > 1 else 0
            except ValueError:
                print("Locker must be an integer")
                continue
            if not (0 <= locker <= LOCKER_COUNT) or (parts[0] != "deposit" and locker == 0):
                print("Invalid locker number")
                continue
            command = {"id": uuid.uuid4().hex, "op": {"open": "admin_open", "reset": "reset_empty"}.get(parts[0], "deposit"),
                       "locker": locker, "expires_at": int(time.time()) + 20}
            if parts[0] == "deposit":
                command = authorization.issue_deposit(locker)
                if not command:
                    print("No available compartment in the latest device snapshot")
                    continue
            client.publish(f"locker/{args.device}/command", json.dumps(command), qos=1, retain=False)
            print("Sent command id:", command["id"])
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
