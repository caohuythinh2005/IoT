"""Exercise the actual C executable against the actual authorization server, without a broker."""
import json
from pathlib import Path
from queue import Queue, Empty
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bridge"))
from authorization import Authorization

server = Authorization(":memory:", b"integration-test-server-key-32bytes")
process = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True, bufsize=1)
queue = Queue()
messages, deliveries, responses = [], [], []
wall = 1900000000
elapsed = 0

def reader():
    for line in process.stdout:
        queue.put(json.loads(line))
threading.Thread(target=reader, daemon=True).start()

def inject(value):
    process.stdin.write(json.dumps(value)+"\n")
    process.stdin.flush()

def drain():
    deadline = time.monotonic()+3
    while time.monotonic() < deadline:
        try:
            value = queue.get(timeout=0.1)
        except Empty:
            if process.poll() is not None:
                raise AssertionError("C simulator exited unexpectedly")
            return
        if value["type"] == "panel":
            continue
        if value["type"] == "access_request":
            response = server.handle(value, wall+elapsed//1000)
            assert response is not None
            responses.append(response)
            inject({"action":"auth_response", "payload":response})
        else:
            messages.append(value)
            server.observe(value, wall+elapsed//1000)
            deliveries.extend(server.take_notifications())
            if value["type"] == "event":
                inject({"action":"ack", "payload":{"event_id":value["event_id"]}})
    raise AssertionError("Simulator/server exchange did not settle")

def send(value):
    inject(value)
    drain()

try:
    send({"action":"clock", "utc":wall})
    send({"action":"link", "connected":True})
    send({"action":"key", "value":"A"})
    assert responses[-1]["decision"] == "granted"
    send({"action":"sensor", "locker":1, "closed":False})
    send({"action":"sensor", "locker":1, "parcel":True})
    send({"action":"advance", "ms":1000})  # a parcel reading must hold before it counts
    send({"action":"sensor", "locker":1, "closed":True})
    send({"action":"advance", "ms":2000})
    assert len(deliveries) == 1
    code = deliveries[0]["code"]
    elapsed += 3000
    send({"action":"advance", "ms":3000})
    # The selected display compartment need not be the target compartment.
    send({"action":"key", "value":"B"})
    for key in code+"#":
        send({"action":"key", "value":key})
    grant = responses[-1]
    assert grant["decision"] == "granted" and grant["op"] == "pickup"
    send({"action":"auth_response", "payload":grant})
    assert any(v.get("replay") is True for v in messages)
    send({"action":"sensor", "locker":1, "closed":False})
    send({"action":"sensor", "locker":1, "parcel":False})
    send({"action":"sensor", "locker":1, "closed":True})
    send({"action":"advance", "ms":2000})
    elapsed += 3000
    send({"action":"advance", "ms":3000})
    answered = len(responses)
    for key in code+"#":
        send({"action":"key", "value":key})
    assert len(responses) == answered  # nothing left to collect: the keypad sends no request
    send({"action":"status"})
    states = [v for v in messages if v["type"] == "telemetry"]
    assert any(v["lockers"][0]["state"] == "OCCUPIED" for v in states)
    assert any(v["lockers"][0]["state"] == "PICKING_UP" for v in states)
    assert states[-1]["lockers"][0]["state"] == "EMPTY"
    assert server.db.execute("SELECT state FROM shipments").fetchone()[0] == "completed"
    assert all("code" not in v and "otp" not in v for v in messages)
    print("PASS: real C -> server deposit -> server code delivery -> verify -> bound grant -> duplicate -> pickup completion -> code ignored once empty")
finally:
    process.stdin.close()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill(); process.wait()
    server.db.close()
