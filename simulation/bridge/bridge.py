"""Bridge the pure C PC simulator to a real MQTT broker for local integration tests."""
import argparse
import json
import subprocess
import threading
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sim", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--device", default="smart-locker-01")
    args = parser.parse_args()
    import paho.mqtt.client as mqtt
    process = subprocess.Popen([args.sim], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               text=True, bufsize=1)
    mutex = threading.Lock()
    last_panel = []
    prefix = f"locker/{args.device}"

    def inject(value):
        with mutex:
            process.stdin.write(json.dumps(value) + "\n")
            process.stdin.flush()

    def connected(connection, _userdata, _flags, reason, _properties):
        if reason == 0:
            connection.subscribe(prefix + "/command", 1)
            connection.subscribe(prefix + "/event_ack", 1)
            connection.subscribe(prefix + "/auth_response", 1)
            inject({"action":"link","connected":True})

    def received(_client, _userdata, message):
        try:
            if message.retain:
                return
            value = json.loads(message.payload)
            action = "auth_response" if message.topic.endswith("/auth_response") else "ack" if message.topic.endswith("/event_ack") else "command"
            inject({"action": action, "payload": value})
        except (ValueError, BrokenPipeError):
            pass

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    def disconnected(_client, _userdata, _flags, _reason, _properties):
        inject({"action":"link","connected":False})
    client.on_disconnect = disconnected
    client.on_connect, client.on_message = connected, received
    client.connect(args.host, args.port, 30)
    client.loop_start()
    inject({"action": "clock", "utc": int(time.time())})

    def forward():
        nonlocal last_panel
        for line in process.stdout:
            try:
                value = json.loads(line)
                if value["type"] == "panel":
                    if value["rows"] != last_panel:
                        last_panel = value["rows"]
                        print("\n+--------------------+\n" + "\n".join("|"+row+"|" for row in last_panel) + "\n+--------------------+", flush=True)
                    continue
                suffix = {"telemetry": "state", "event": "events", "command_result": "ack", "access_request": "auth_request"}[value["type"]]
                # Host simulator has its configured identity; refuse to impersonate another device.
                if value["device_id"] != args.device:
                    continue
                client.publish(prefix + "/" + suffix, line.strip(), qos=1, retain=suffix == "state")
            except (ValueError, KeyError):
                pass

    threading.Thread(target=forward, daemon=True).start()
    print('Enter simulator JSON, e.g. {"action":"sensor","locker":1,"closed":false}')
    def clock():
        while process.poll() is None:
            time.sleep(0.1)
            try:
                inject({"action": "advance", "ms": 100})
            except BrokenPipeError:
                break
    threading.Thread(target=clock, daemon=True).start()
    try:
        while process.poll() is None:
            try:
                inject(json.loads(input()))
            except ValueError:
                print('Invalid JSON. Example: {"action":"key","value":"1"}')
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        client.disconnect()
        client.loop_stop()
        process.terminate()
        process.wait(timeout=5)


if __name__ == "__main__":
    main()
