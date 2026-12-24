"""Watch a compartment's parcel sensor through MQTT for 30 seconds.

Needs the broker running (tools/stack.sh start) and the board connected. Read-only: sends nothing.

    backend/.venv/bin/python tools/check_parcel.py [--slot 1]

The test starts on the first report from the board. How fast a change shows up is set by the firmware:
it samples the parcel sensor every 3 s while it reads the door as open, but only every 20 s while shut.

Exit code: 0 sensor saw both item and no item, 1 it did not, 2 no data.
"""
import argparse
import json
import sys
import time

import paho.mqtt.client as mqtt

TEST_SECONDS = 30
NO_DATA_SECONDS = 15  # the board reports every 5 s


def name(present):
    return "CÓ ĐỒ" if present else "KHÔNG CÓ ĐỒ"


def say(text):
    print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Kiểm tra cảm biến để đồ của tủ.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--device", default="smart-locker-01")
    parser.add_argument("--slot", type=int, default=1)
    args = parser.parse_args()

    topic = f"locker/{args.device}/state"
    seen = {"started": None, "parcel": None, "values": set(), "changes": 0}

    def on_connect(client, userdata, flags, reason, properties=None):
        client.subscribe(topic)

    def on_message(client, userdata, message):
        if message.retain:  # old snapshot kept by the broker, not the board talking now
            return
        try:
            state = json.loads(message.payload)
            slot = next(s for s in state["lockers"] if s["id"] == args.slot)
            present, closed = slot["parcel_present"], slot["door_closed"]
        except (ValueError, KeyError, TypeError, StopIteration):
            return
        if seen["started"] is None:
            seen["started"] = time.monotonic()
            say(f"Bắt đầu {TEST_SECONDS} giây (ngăn {slot['state']}). Board đọc cảm biến mỗi "
                f"{'20' if closed else '3'} giây.")
        if present == seen["parcel"]:
            return
        if seen["parcel"] is not None:
            seen["changes"] += 1
        seen["parcel"] = present
        seen["values"].add(present)
        say(f"cảm biến: {name(present)}")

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
        while True:
            now = time.monotonic()
            if seen["started"] is not None:
                if now - seen["started"] >= TEST_SECONDS:
                    break
            elif now - start >= NO_DATA_SECONDS:
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        print()
    client.loop_stop()
    client.disconnect()

    if seen["started"] is None:
        say("KHÔNG CÓ DỮ LIỆU từ board.")
        return 2
    if len(seen["values"]) == 2:
        say(f"ĐẠT: cảm biến nhận được cả có đồ và không có đồ ({seen['changes']} lần đổi).")
        return 0
    say(f"KHÔNG ĐẠT: cảm biến luôn báo {name(seen['parcel'])}.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
