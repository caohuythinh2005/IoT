"""Interactive PC demonstration: actual C device + actual Python authorization server."""
import argparse
import json
from pathlib import Path
from queue import Queue, Empty
import secrets
import subprocess
import threading
import time
from authorization import Authorization


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sim", required=True)
    args = parser.parse_args()
    server = Authorization(":memory:", secrets.token_bytes(32))
    process = subprocess.Popen([str(Path(args.sim).resolve())], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True, bufsize=1)
    messages = Queue()
    connected = True
    previous = None

    def read():
        for line in process.stdout:
            messages.put(json.loads(line))
    threading.Thread(target=read, daemon=True).start()

    def inject(value):
        process.stdin.write(json.dumps(value)+"\n")
        process.stdin.flush()

    def pump():
        nonlocal previous
        while True:
            try:
                value = messages.get(timeout=0.05)
            except Empty:
                return
            if value["type"] == "panel":
                if value["rows"] != previous:
                    previous = value["rows"]
                    print("+--------------------+")
                    for row in previous:
                        print("|"+row.ljust(20)+"|")
                    print("+--------------------+")
            elif not connected:
                continue
            elif value["type"] == "access_request":
                if connected:
                    response = server.handle(value)
                    if response:
                        inject({"action":"auth_response", "payload":response})
            else:
                server.observe(value)
                for delivery in server.take_notifications():
                    print("RECIPIENT DEMO CODE:", delivery["code"])
                if value["type"] == "event" and connected:
                    inject({"action":"ack", "payload":{"event_id":value["event_id"]}})

    commands = Queue()
    def input_loop():
        while True:
            try:
                commands.put(input())
            except EOFError:
                commands.put("quit")
                return
    print("Online pickup demo. No MQTT broker or ESP32 is needed.")
    print("Commands: send | key 123456# | next | open 1 | put 1 | take 1 | close 1 | offline | online | quit")
    print("Flow: send -> open 1 -> put 1 -> close 1 -> key <recipient-code># -> open 1 -> take 1 -> close 1")
    inject({"action":"clock", "utc":int(time.time())})
    inject({"action":"link", "connected":True})
    pump()
    threading.Thread(target=input_loop, daemon=True).start()
    last = time.monotonic()
    try:
        while process.poll() is None:
            current = time.monotonic()
            elapsed = int((current-last)*1000)
            if elapsed >= 100:
                inject({"action":"advance", "ms":elapsed})
                last += elapsed/1000
            pump()
            try:
                parts = commands.get(timeout=0.05).split()
            except Empty:
                continue
            if not parts:
                continue
            op = parts[0]
            if op == "quit":
                break
            if op in ("send", "next"):
                inject({"action":"key", "value":"A" if op == "send" else "B"})
            elif op == "key" and len(parts) == 2 and all(c in "0123456789*#ABCD" for c in parts[1]):
                for key in parts[1]:
                    inject({"action":"key", "value":key})
            elif op in ("open", "close", "put", "take") and len(parts) == 2 and parts[1] in ("1", "2", "3", "4"):
                field = "closed" if op in ("open", "close") else "parcel"
                inject({"action":"sensor", "locker":int(parts[1]), field:op in ("close", "put")})
            elif op in ("online", "offline"):
                connected = op == "online"
                inject({"action":"link", "connected":connected})
            else:
                print("Unknown command. Use send, key CODE#, next, open/put/take/close SLOT, online/offline, quit.")
    except KeyboardInterrupt:
        pass
    finally:
        process.stdin.close()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
        server.db.close()


if __name__ == "__main__":
    main()
