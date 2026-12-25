"""Real loopback broker, FastAPI endpoints and compiled C simulator; no external services."""
import asyncio
import json
import logging
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
logging.basicConfig(level=logging.ERROR)
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
os.environ["MQTT_BROKER_PORT"] = str(port)
from amqtt.broker import Broker
from fastapi.testclient import TestClient
import paho.mqtt.client as mqtt
from app.main import app
from app.services.mqtt_service import mqtt_manager
from app.db.session import engine

ready, stop = threading.Event(), threading.Event()
errors, observed, notices = [], [], []


async def broker_main():
    broker = Broker({"listeners":{"default":{"type":"tcp","bind":f"127.0.0.1:{port}"}},
                     "plugins":{"amqtt.plugins.authentication.AnonymousAuthPlugin":{"allow_anonymous":True}}})
    await broker.start()
    ready.set()
    try:
        while not stop.is_set():
            await asyncio.sleep(.05)
    finally:
        await broker.shutdown()


def broker_thread():
    try:
        asyncio.run(broker_main())
    except Exception as error:
        errors.append(repr(error))
        ready.set()


thread = threading.Thread(target=broker_thread, daemon=True)
thread.start()
assert ready.wait(10) and not errors, errors
root = Path(__file__).resolve().parents[2]
binary = root/"simulation/build/host/host"/("locker_sim.exe" if os.name == "nt" else "locker_sim")
process = subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, bufsize=1)
mutex = threading.Lock()
elapsed_ms = 0
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="integration-device")
prefix = "locker/smart-locker-01"


def inject(value):
    global elapsed_ms
    with mutex:
        process.stdin.write(json.dumps(value)+"\n")
        if value.get("action") in ("advance", "status"):
            elapsed_ms += value.get("ms", 5000)
            # Host status deliberately advances virtual time; align its UTC base with the real server.
            process.stdin.write(json.dumps({"action":"clock","utc":int(time.time())-elapsed_ms//1000})+"\n")
        process.stdin.flush()


def connected(connection, userdata, flags, reason, properties):
    for suffix in ("command", "auth_response", "event_ack"):
        connection.subscribe(prefix+"/"+suffix, qos=1)
    inject({"action":"link", "connected":True})


def received(connection, userdata, message):
    try:
        value = json.loads(message.payload)
        if not message.retain:
            action = {"command":"command", "auth_response":"auth_response", "event_ack":"ack"}[message.topic.split("/")[-1]]
            observed.append(value)
            inject({"action":action, "payload":value})
    except Exception as error:
        errors.append(repr(error))


def forward():
    try:
        for line in process.stdout:
            value = json.loads(line)
            suffix = {"telemetry":"state","event":"events","command_result":"ack","access_request":"auth_request"}.get(value["type"])
            if suffix:
                observed.append(value)
                client.publish(prefix+"/"+suffix, json.dumps(value), qos=1, retain=suffix=="state")
    except Exception as error:
        errors.append(repr(error))


def wait(predicate, label, timeout=8):
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        assert not errors, errors
        if predicate():
            return
        time.sleep(.04)
    results = [v for v in observed if v.get("type") == "command_result"]
    panels = [v for v in observed if v.get("type") == "panel"]
    raise AssertionError("Timed out: "+label+" results="+repr(results)+" panels="+repr(panels[-1:]))


async def recipient(email, code, slot, expires):
    notices.append({"email":email,"code":code,"slot":slot})


client.on_connect, client.on_message = connected, received
try:
    with patch("app.device.mqtt.send_otp_email", recipient), TestClient(app) as api:
        wait(lambda: mqtt_manager.client.is_connected(), "backend connection")
        client.connect("127.0.0.1", port)
        client.loop_start()
        wait(client.is_connected, "device connection")
        threading.Thread(target=forward, daemon=True).start()
        inject({"action":"clock", "utc":int(time.time())})
        inject({"action":"status"})
        wait(lambda: mqtt_manager.gateway.auth.live_at > 0, "live telemetry")
        login = api.post("/api/v1/auth/login", json={"username":"shipper", "password":"shipper123"})
        assert login.status_code == 200, login.text
        headers = {"Authorization":"Bearer "+login.json()["access_token"]}
        assert api.post("/api/v1/packages/deposit", json={"receiver_phone":"123"}).status_code in (401,403)
        response = api.post("/api/v1/packages/deposit", headers=headers,
                            json={"receiver_phone":"123", "receiver_email":"recipient@example.com"})
        assert response.status_code == 202, response.text
        command = response.json()
        assert "otp" not in command and not notices
        wait(lambda: any(v.get("type")=="command_result" and v.get("id")==command["command_id"] and v.get("result")=="accepted" for v in observed), "deposit accepted")
        inject({"action":"sensor","locker":1,"closed":False})
        inject({"action":"sensor","locker":1,"parcel":True})
        inject({"action":"advance","ms":1000})  # a parcel reading must hold before it counts
        inject({"action":"sensor","locker":1,"closed":True})
        inject({"action":"advance","ms":2000})
        wait(lambda: len(notices)==1,"recipient code after physical deposit")
        inject({"action":"advance","ms":3000})
        inject({"action":"status"})
        assert api.get("/api/v1/lockers").status_code in (401, 403)
        assert api.get("/api/v1/lockers/1").status_code in (401, 403)
        wait(lambda: api.get("/api/v1/lockers/1",headers=headers).json()["status"]=="OCCUPIED", "API twin occupied")
        assert api.post("/api/v1/packages/verify-otp", json={"otp":notices[0]["code"]}).status_code==409
        for key in notices[0]["code"]+"#":
            inject({"action":"key","value":key})
        wait(lambda: any(v.get("decision")=="granted" and v.get("op")=="pickup" for v in observed), "pickup grant")
        grant = next(v for v in observed if v.get("decision")=="granted" and v.get("op")=="pickup")
        wait(lambda: any(v.get("type")=="command_result" and v.get("id")==grant["id"] and v.get("result")=="accepted" for v in observed), "pickup accepted")
        mqtt_manager.publish(prefix+"/auth_response", grant)
        wait(lambda: any(v.get("id")==grant["id"] and v.get("replay") is True for v in observed), "duplicate grant re-ACK")
        inject({"action":"sensor","locker":1,"closed":False})
        inject({"action":"sensor","locker":1,"parcel":False})
        inject({"action":"sensor","locker":1,"closed":True})
        inject({"action":"advance","ms":2000})
        wait(lambda: mqtt_manager.gateway.auth.packages()[0]["state"]=="completed", "physical completion")
        inject({"action":"advance","ms":3000})
        inject({"action":"status"})
        wait(lambda: api.get("/api/v1/lockers/1",headers=headers).json()["status"]=="EMPTY", "API twin empty")
        for key in notices[0]["code"]+"#":
            inject({"action":"key","value":key})
        time.sleep(1)  # long enough for a request to reach the backend, had one been sent
        # Nothing left to collect: the backend has only ever seen the one pickup request.
        assert mqtt_manager.gateway.auth.db.execute("SELECT COUNT(*) FROM access_cache").fetchone()[0] == 1
        assert api.get("/api/v1/packages/active",headers=headers).json()==[]
        assert api.get("/api/v1/packages/"+command["shipment_id"],headers=headers).json()["state"]=="completed"
        assert api.get("/api/v1/packages/unknown",headers=headers).status_code==404
        admin = api.post("/api/v1/auth/login", json={"username":"admin","password":"admin123"})
        logs = api.get("/api/v1/admin/logs?limit=200",
                       headers={"Authorization":"Bearer "+admin.json()["access_token"]}).json()
        kinds = [entry["event_type"] for entry in reversed(logs)]
        for kind in ("DEPOSIT_REQUESTED","SHIPMENT_PENDING","DEPOSIT_ACCEPTED","SHIPMENT_READY","CODE_SENT",
                     "SHIPMENT_RESERVED","SHIPMENT_OPENING","SHIPMENT_COMPLETED"):
            assert kinds.count(kind)==1, (kind, kinds)
        states = [entry["details"].split(" · ")[0] for entry in reversed(logs) if entry["event_type"]=="SLOT_STATE"]
        assert states==["EMPTY → DEPOSITING","DEPOSITING → OCCUPIED","OCCUPIED → PICKING_UP","PICKING_UP → EMPTY"], states
        assert all(notices[0]["code"] not in (entry["details"] or "") for entry in logs)
        assert api.get("/api/v1/packages/commands/"+command["command_id"],headers=headers).json()["result"]=="accepted"
        print("PASS: HTTP login/deposit -> MQTT -> C firmware -> recipient delivery -> keypad -> grant -> duplicate -> physical completion -> code ignored once empty")
finally:
    client.disconnect()
    client.loop_stop()
    process.stdin.close()
    process.wait(timeout=5)
    process.stdout.close()
    process.stderr.close()
    if mqtt_manager.gateway:
        mqtt_manager.gateway.auth.db.close()
    engine.dispose()
    stop.set()
    thread.join(10)
