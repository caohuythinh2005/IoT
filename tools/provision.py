"""Provision a real ESP32 over its local UART console; never prints credentials."""
import argparse
import json
import time

parser = argparse.ArgumentParser()
parser.add_argument("--port", required=True)
parser.add_argument("--config", required=True)
args = parser.parse_args()
import serial
with open(args.config, encoding="utf-8") as source:
    config = json.load(source)
payload = json.dumps({"type": "provision", "config": config}, separators=(",", ":"))
if len(payload.encode()) > 1024:
    parser.error("Configuration is too large")
with serial.Serial(args.port, 115200, timeout=1) as connection:
    time.sleep(2)
    connection.write((payload + "\n").encode())
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        line = connection.readline().decode(errors="replace").strip()
        if line.startswith("PROVISION "):
            print(line)
            raise SystemExit(0 if line.startswith("PROVISION OK") else 1)
raise SystemExit("No provisioning response; close serial monitor and retry")
