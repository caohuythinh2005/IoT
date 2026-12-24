"""Watch a compartment's door sensor through MQTT and report whether it sees both open and closed.

Needs the broker running (tools/stack.sh start) and the board connected. Read-only: sends nothing.

    backend/.venv/bin/python tools/check_door.py [--slot 1] [--seconds 60]

Exit code: 0 sensor works, 1 it did not change both ways, 2 no data from the board.
"""
import argparse
import json
import sys
import time

import paho.mqtt.client as mqtt

# Changes needed to pass: e.g. closed -> open -> closed.
NEEDED_CHANGES = 2
NO_DATA_SECONDS = 15  # the board reports every 5 s


def name(closed):
    return "ĐÓNG" if closed else "MỞ"


def main():
    parser = argparse.ArgumentParser(description="Kiểm tra cảm biến cửa của tủ.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--device", default="smart-locker-01")
    parser.add_argument("--slot", type=int, default=1)
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()

    topic = f"locker/{args.device}/state"
    seen = {"door": None, "changes": 0}

    def on_connect(client, userdata, flags, reason, properties=None):
        client.subscribe(topic)

    def on_message(client, userdata, message):
        if message.retain:  # old snapshot kept by the broker, not the board talking now
            return
        try:
            state = json.loads(message.payload)
            slot = next(s for s in state["lockers"] if s["id"] == args.slot)
            closed = slot["door_closed"]
        except (ValueError, KeyError, TypeError, StopIteration):
            return
        if not state.get("healthy"):
            print("Cảnh báo: board báo healthy=false, cảm biến có thể không được đọc.")
        if closed == seen["door"]:
            return
        if seen["door"] is None:
            print(f"Trạng thái hiện tại: cửa {name(closed)} (ngăn {slot['state']})")
            print(f"Hãy mở và đóng cửa vài lần, mỗi lần giữ khoảng 1 giây ({args.seconds} giây)...")
        else:
            seen["changes"] += 1
            print(f"{time.strftime('%H:%M:%S')}  cửa {name(closed)}", flush=True)
        seen["door"] = closed

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(args.host, args.port)
    except OSError as error:
        print(f"Không kết nối được broker {args.host}:{args.port}: {error}")
        return 2

    client.loop_start()
    start = time.monotonic()
    try:
        while time.monotonic() - start < args.seconds and seen["changes"] < NEEDED_CHANGES:
            if seen["door"] is None and time.monotonic() - start > NO_DATA_SECONDS:
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        print()
    client.loop_stop()
    client.disconnect()

    if seen["door"] is None:
        print(f"KHÔNG CÓ DỮ LIỆU: không nhận được trạng thái ngăn {args.slot} từ {args.device}.")
        return 2
    if seen["changes"] >= NEEDED_CHANGES:
        print("ĐẠT: cảm biến cửa nhận được cả đóng và mở.")
        return 0
    print(f"KHÔNG ĐẠT: chỉ đổi trạng thái {seen['changes']} lần, đang đọc cửa {name(seen['door'])}.")
    if args.slot == 1:
        print("Kiểm tra: chân D0 (chân 11) của 74HC165 nối GND = đóng, mức 3,3 V = mở;")
        print("công tắc từ và nam châm; dây PL=GPIO16, CP=GPIO17, Q7=GPIO34.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
