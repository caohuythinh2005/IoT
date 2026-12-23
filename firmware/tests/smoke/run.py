"""Wi-Fi/MQTT smoke test of a real ESP32 board running the image in this directory.

Starts a temporary password-protected broker on the PC's LAN address, sends the Wi-Fi settings to the
board over USB and checks the link end to end. Credentials are never printed or stored on the board.
"""
import argparse
import asyncio
import json
import logging
import queue
import secrets
import socket
import statistics
import sys
import tempfile
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import serial
from amqtt.broker import Broker
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

FIRMWARE = Path(__file__).resolve().parents[2]
WIFI_REASONS = {2: "authentication expired", 15: "4-way handshake timeout: wrong password?",
                201: "SSID not found: wrong name, out of range, or a 5 GHz network?",
                202: "authentication failed: wrong password?",
                210: "network security does not match: password missing?",
                204: "handshake timeout: wrong password?", 205: "connection failed"}


class CheckFailed(Exception):
    """A check did not pass; the message says why."""


class Board:
    """Serial side of the test: control lines, requests and the latest link status."""

    def __init__(self, port: str) -> None:
        self.link = serial.Serial(port, 115200, timeout=0.2)
        self.lines: queue.Queue[str] = queue.Queue()
        self.state: dict = {}
        self.partial = b""
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        while True:
            try:
                self.partial += self.link.readline()  # the timeout can cut a line in two
            except (serial.SerialException, TypeError, OSError):
                return
            if not self.partial.endswith(b"\n"):
                continue
            line = self.partial.decode(errors="replace").strip()
            self.partial = b""
            if line.startswith('{"smoke"'):
                try:
                    self.state = json.loads(line)
                except ValueError:
                    pass
            elif line.startswith("SMOKE "):
                self.lines.put(line[6:])

    def hold_reset(self) -> None:
        """Keep the chip in reset (EN low) through the USB bridge's RTS line."""
        self.link.dtr = False
        self.link.rts = True

    def reset(self) -> str:
        """Restart the board, wait until it answers and return its MAC address."""
        self.hold_reset()
        time.sleep(0.2)
        self.link.rts = False
        return self.sync()

    def sync(self) -> str:
        """Wait for the answer to a random challenge and discard everything before it.

        Some CP2102 bridges replay old output, thousands of times, after the port has been closed for a
        while, so no fixed message proves that the board is ready now.
        """
        nonce = secrets.token_hex(4)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            self.request({"type": "hello", "nonce": nonce})
            attempt = time.monotonic() + 1
            while (left := attempt - time.monotonic()) > 0:
                try:
                    line = self.lines.get(timeout=left)
                except queue.Empty:
                    break
                if line.startswith(f"HELLO {nonce} "):
                    self.state = {}
                    return line.split()[2]
        raise CheckFailed("no answer from the board within 15 s; is the smoke image flashed?")

    def wait_line(self, prefix: str, timeout: float) -> str:
        deadline = time.monotonic() + timeout
        while (left := deadline - time.monotonic()) > 0:
            try:
                line = self.lines.get(timeout=left)
            except queue.Empty:
                break
            if line.startswith("ERROR"):
                raise CheckFailed(f"board reported: {line}")
            if line.startswith(prefix):
                return line[len(prefix):].strip()
        raise CheckFailed(f"no '{prefix}' answer from the board in time")

    def request(self, message: dict) -> None:
        self.link.write((json.dumps(message, separators=(",", ":")) + "\n").encode())

    def wait_state(self, field: str, timeout: float) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.state.get(field):
                return self.state
            time.sleep(0.05)
        reason = self.state.get("reason", 0)
        detail = f"; last Wi-Fi error {reason}: {WIFI_REASONS.get(reason, 'see esp_wifi_types.h')}" if reason else ""
        raise CheckFailed(f"'{field}' not up within {timeout:.0f} s{detail}")


class LocalBroker:
    """amqtt broker in its own thread, limited to one random account for this run."""

    def __init__(self, host: str, port: int, password_file: Path) -> None:
        self.config = {
            "listeners": {"default": {"type": "tcp", "bind": f"{host}:{port}"}},
            "plugins": {"amqtt.plugins.authentication.FileAuthPlugin": {
                "password_file": str(password_file)}},
        }
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        self.broker: Broker | None = None

    def _call(self, coroutine) -> None:
        asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(20)

    def start(self) -> None:
        async def create() -> None:
            self.broker = Broker(self.config)
            await self.broker.start()
        self._call(create())

    def stop(self) -> None:
        if self.broker:
            self._call(self.broker.shutdown())
            self.broker = None


class Peer:
    """MQTT client on the PC, playing the backend."""

    def __init__(self, host: str, port: int, user: str, password: str, prefix: str) -> None:
        self.prefix = prefix
        self.messages: dict[str, queue.Queue[bytes]] = {
            name: queue.Queue() for name in ("state", "ack", "online")}
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smoke-peer")
        self.client.username_pw_set(user, password)
        self.client.reconnect_delay_set(1, 2)
        self.subscribed = threading.Event()
        self.client.on_connect = lambda c, *_: c.subscribe(f"{prefix}/#", 1)
        self.client.on_disconnect = lambda *_: self.subscribed.clear()
        self.client.on_subscribe = lambda *_: self.subscribed.set()
        self.client.on_message = self._message
        self.client.connect(host, port)
        self.client.loop_start()
        self.wait_ready()

    def wait_ready(self) -> None:
        if not self.subscribed.wait(15):
            raise CheckFailed("the PC could not connect to its own broker")

    def _message(self, _client, _data, message: mqtt.MQTTMessage) -> None:
        name = message.topic.rsplit("/", 1)[-1]
        if name in self.messages:
            self.messages[name].put(message.payload)

    def drain(self) -> None:
        for box in self.messages.values():
            while not box.empty():
                box.get_nowait()

    def wait(self, name: str, timeout: float, expected: bytes | None = None) -> bytes:
        deadline = time.monotonic() + timeout
        while (left := deadline - time.monotonic()) > 0:
            try:
                payload = self.messages[name].get(timeout=left)
            except queue.Empty:
                break
            if expected is None or payload == expected:
                return payload
        raise CheckFailed(f"nothing expected on /{name} within {timeout:.0f} s")

    def echo(self, payload: bytes, timeout: float = 5) -> float:
        """Send a command, wait for the identical echo and return the round trip in ms."""
        started = time.monotonic()
        self.client.publish(f"{self.prefix}/command", payload, qos=1)
        self.wait("ack", timeout, payload)
        return (time.monotonic() - started) * 1000


def lan_address() -> str:
    """Address of the interface with the default route; connecting a UDP socket sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("192.0.2.1", 9))
        return probe.getsockname()[0]


def ping_payload(number: int, size: int = 0) -> bytes:
    body = f'{{"id":"smoke-{number}","pad":"'
    return (body + "x" * max(0, size - len(body) - 2) + '"}').encode()


def scan(board: Board) -> list[dict]:
    """List the 2.4 GHz networks the board sees; the board restarts afterwards."""
    board.request({"type": "scan"})
    found = []
    deadline = time.monotonic() + 20
    while True:
        line = board.wait_line("", max(0.0, deadline - time.monotonic()))
        if line.startswith("AP "):
            found.append(json.loads(line[3:]))
        elif line == "SCAN DONE":
            break
    board.sync()
    return found


class Report:
    """Runs the checks in order and prints one line for each."""

    def __init__(self) -> None:
        self.failed = 0

    def check(self, name: str, action) -> bool:
        try:
            detail = action()
        except (CheckFailed, OSError) as error:
            self.failed += 1
            print(f"[FAIL] {name}: {error}", flush=True)
            return False
        print(f"[PASS] {name}: {detail}", flush=True)
        return True


def link_checks(report: Report, board: Board, broker: LocalBroker, peer: Peer, count: int) -> None:
    """Checks that need the board online; each one is independent of the others."""

    def clock() -> str:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            utc = board.state.get("utc", 0)
            if utc > 1700000000:
                return f"UTC set, {abs(utc - time.time()):.0f} s from the PC"
            time.sleep(0.2)
        raise CheckFailed("no NTP time within 30 s; does this network reach the internet?")

    def telemetry() -> str:
        peer.drain()
        for _ in range(5):
            json.loads(peer.wait("state", 5))
        return "5 messages in a row"

    def round_trips() -> str:
        times, lost = [], 0
        for number in range(count):
            try:
                times.append(peer.echo(ping_payload(number)))
            except CheckFailed:
                lost += 1
        if lost:
            raise CheckFailed(f"{lost} of {count} lost")
        return (f"{count}/{count} echoed, median {statistics.median(times):.0f} ms, "
                f"max {max(times):.0f} ms")

    def largest() -> str:
        peer.echo(ping_payload(count, 512))
        return "512 bytes echoed intact"

    def broker_restart() -> str:
        peer.drain()
        broker.stop()
        time.sleep(3)
        broker.start()
        started = time.monotonic()
        peer.wait_ready()
        peer.wait("state", 40)
        elapsed = time.monotonic() - started
        peer.echo(ping_payload(count + 1))
        return f"back {elapsed:.1f} s after the broker returned"

    def wifi_drop() -> str:
        before = board.state["reconnects"]
        peer.echo(b'{"op":"wifi_drop"}')
        started = time.monotonic()
        while board.state["reconnects"] == before:
            if time.monotonic() - started > 10:
                raise CheckFailed("the board did not drop Wi-Fi")
            time.sleep(0.05)
        time.sleep(1)
        peer.drain()
        try:
            peer.wait("state", 60)
        except CheckFailed:
            raise CheckFailed(f"no telemetry 60 s after a Wi-Fi drop; board says "
                              f"wifi={board.state['wifi']} mqtt={board.state['mqtt']}") from None
        elapsed = time.monotonic() - started
        peer.echo(ping_payload(count + 2))
        return f"online again after {elapsed:.1f} s"

    def last_will() -> str:
        peer.drain()
        board.hold_reset()
        started = time.monotonic()
        peer.wait("online", 60, b"false")
        return f"broker announced offline after {time.monotonic() - started:.0f} s"

    report.check("NTP time", clock)
    report.check("Telemetry", telemetry)
    report.check("Command round trip", round_trips)
    report.check("Largest message", largest)
    report.check("Broker restart", broker_restart)
    report.check("Wi-Fi drop", wifi_drop)
    report.check("Last will on power loss", last_will)


def run(args: argparse.Namespace, config: dict) -> int:
    report = Report()
    board = Board(args.port)
    mac = ""

    def boot() -> str:
        nonlocal mac
        mac = board.reset()
        return f"MAC {mac}"

    def radio() -> str:
        found = scan(board)
        if not found:
            raise CheckFailed("no network found; check the antenna area and power supply")
        if args.scan:
            for ap in found:
                print(f"         {ap['rssi']:>4} dBm  channel {ap['channel']:>2}  {ap['ssid'] or '(hidden)'}")
        ours = [ap["rssi"] for ap in found if ap["ssid"] == config.get("ssid")]
        if config.get("ssid") and not args.scan and not ours:
            raise CheckFailed(f"{len(found)} networks, but not the configured one (2.4 GHz only)")
        return f"{len(found)} networks" + (f", ours at {max(ours)} dBm" if ours else "")

    if not report.check("Board boots", boot) or not report.check("Wi-Fi scan", radio) or args.scan:
        return report.failed

    host = args.host or lan_address()
    user, password = "smoke", secrets.token_urlsafe(18)
    with tempfile.TemporaryDirectory() as folder:
        password_file = Path(folder) / "users"
        password_file.write_text(f"{user}:{PasswordHash((Argon2Hasher(),)).hash(password)}\n")
        broker = LocalBroker(host, args.broker_port, password_file)
        broker.start()
        device = f"smoke-{mac}"
        peer = Peer(host, args.broker_port, user, password, f"locker/{device}")

        def wifi() -> str:
            board.request({"type": "run", "device_id": device, "ssid": config["ssid"],
                           "password": config.get("password", ""),
                           "mqtt_uri": f"mqtt://{host}:{args.broker_port}",
                           "mqtt_user": user, "mqtt_password": password})
            board.wait_line("RUN", 5)
            state = board.wait_state("wifi", 30)
            return f"IP {state['ip']}, {state['rssi']} dBm"

        def session() -> str:
            board.wait_state("mqtt", 20)
            peer.wait("online", 5, b"true")
            return f"logged in to {host}:{args.broker_port}, /online = true"

        try:
            if report.check("Wi-Fi connection", wifi) and report.check("MQTT session", session):
                link_checks(report, board, broker, peer, args.count)
        finally:
            peer.client.disconnect()
            peer.client.loop_stop()
            broker.stop()
            board.link.rts = False  # the last check leaves the board in reset
    return report.failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="/dev/ttyUSB0")
    parser.add_argument("--config", type=Path, default=FIRMWARE / "config/device.local.json",
                        help="JSON with ssid and password (default: config/device.local.json)")
    parser.add_argument("--scan", action="store_true", help="only list networks; needs no password")
    parser.add_argument("--count", type=int, default=50, help="round trips to measure")
    parser.add_argument("--host", help="LAN address of this PC (default: detected)")
    parser.add_argument("--broker-port", type=int, default=1884)
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    config = {}
    if args.config.exists():
        config = json.loads(args.config.read_text(encoding="utf-8"))
    if not args.scan and config.get("ssid", "your-wifi") == "your-wifi":
        parser.error(f"set ssid and password in {args.config} (copy config/device.example.json)")
    failed = run(args, config)
    print("Smoke test " + (f"FAILED: {failed} check(s)" if failed else "passed"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
