"""
MOCK HARDWARE SIMULATOR (ESP32 Smart Locker)
Giả lập vi điều khiển ESP32, 4 ngăn tủ, cảm biến từ, cảm biến hồng ngoại, bàn phím OTP và còi báo động.
Được thiết kế chuẩn theo đúng cấu trúc dữ liệu mô tả trong tài liệu đề tài.
"""

import json
import time
import threading
import paho.mqtt.client as mqtt

from app.core.config import settings

DEVICE_ID = settings.DEFAULT_DEVICE_ID
MQTT_HOST = settings.MQTT_BROKER_HOST
MQTT_PORT = settings.MQTT_BROKER_PORT

# Trạng thái giả lập của 4 ngăn tủ
slots_state = {
    1: {"door": "CLOSED", "package": False},
    2: {"door": "CLOSED", "package": False},
    3: {"door": "CLOSED", "package": False},
    4: {"door": "CLOSED", "package": False},
}

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("\n✅ [SIMULATOR] Kết nối tới Mosquitto MQTT Broker thành công!")
        topic_cmd = f"smartlocker/{DEVICE_ID}/command"
        client.subscribe(topic_cmd)
        print(f"👂 [SIMULATOR] Đang lắng nghe lệnh tại topic: {topic_cmd}")
        send_metadata(client)
    else:
        print(f"❌ [SIMULATOR] Kết nối thất bại. Mã lỗi: {rc}")

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        print("\n" + "="*50)
        print("🔔 [PHẦN CỨNG NHẬN LỆNH TỪ CLOUD/BACKEND]")
        cmd = data.get("cmd")
        req_id = data.get("req_id")
        issued_by = data.get("issued_by")

        if cmd == "UNLOCK_SLOT":
            slot_id = data.get("slot_id")
            duration = data.get("duration_ms", 3000)
            print(f"🔓 [CHỐT ĐIỆN TỪ] Mở ngăn tủ #{slot_id} trong {duration/1000}s (Yêu cầu bởi: {issued_by})")
            print(f"    -> Solenoid Relay #{slot_id}: KÍCH HOẠT (MỞ)")
            # Tự động cập nhật cửa đang mở
            slots_state[slot_id]["door"] = "OPEN"
            send_telemetry(client, slot_id)
            
            def auto_lock():
                time.sleep(duration / 1000)
                print(f"🔒 [CHỐT ĐIỆN TỪ] Hết {duration/1000}s -> Thu chốt về vị trí an toàn cho ngăn #{slot_id}")
            threading.Thread(target=auto_lock, daemon=True).start()

        elif cmd == "TRIGGER_ALARM":
            duration = data.get("duration_ms", 5000)
            print(f"🚨 [CÒI BÁO ĐỘNG] BUZZER BẬT KÊU LIÊN TỤC TRONG {duration/1000}s! (Lý do: {issued_by})")
            print("    -> 📢 BEEP... BEEP... BEEP... 📢")

        print("="*50 + "\n")
    except Exception as e:
        print(f"Lỗi xử lý lệnh: {e}")

def send_metadata(client):
    payload = {
        "device_id": DEVICE_ID,
        "fw_ver": "1.0.4",
        "total_slots": 4,
        "ip": "192.168.1.50",
        "mac": "24:6F:28:1A:BC:01"
    }
    client.publish(f"smartlocker/{DEVICE_ID}/metadata", json.dumps(payload))
    print(f"📤 [SIMULATOR] Đã gửi Metadata (Device Registry): {payload}")

def send_telemetry(client, slot_id):
    st = slots_state[slot_id]
    payload = {
        "slot_id": slot_id,
        "door": st["door"],
        "package": st["package"],
        "vbat": 12.4,
        "rssi": -65,
        "timestamp": int(time.time())
    }
    client.publish(f"smartlocker/{DEVICE_ID}/telemetry", json.dumps(payload))
    print(f"📤 [SIMULATOR] Gửi Telemetry ngăn #{slot_id}: {payload}")

def send_keypad_otp(client, otp):
    payload = {
        "otp": str(otp).strip(),
        "timestamp": int(time.time())
    }
    client.publish(f"smartlocker/{DEVICE_ID}/keypad", json.dumps(payload))
    print(f"🔢 [SIMULATOR] Bàn phím ma trận nhập OTP: {otp} -> Gửi lên Cloud")

def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="esp32_hardware_mock")
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"Đang kết nối tới MQTT Broker {MQTT_HOST}:{MQTT_PORT}...")
    try:
        client.connect(MQTT_HOST, MQTT_PORT, 60)
        client.loop_start()
    except Exception as e:
        print(f"Không thể kết nối Mosquitto: {e}")
        print("Hãy đảm bảo dịch vụ Mosquitto Broker đang chạy trên máy tính.")
        return

    time.sleep(1)

    while True:
        print("\n--- MENU GIẢ LẬP PHẦN CỨNG ESP32 ---")
        print("1. Gửi Metadata / Heartbeat")
        print("2. Đóng/Mở cửa ngăn tủ (Magnetic Sensor)")
        print("3. Đặt/Lấy bưu kiện vào ngăn (IR Sensor)")
        print("4. Nhập mã OTP từ bàn phím ma trận (Keypad)")
        print("5. Xem trạng thái 4 ngăn hiện tại")
        print("0. Thoát")
        choice = input("Chọn chức năng: ").strip()

        if choice == "1":
            send_metadata(client)
        elif choice == "2":
            try:
                sid = int(input("Nhập số ngăn (1-4): "))
                if sid in slots_state:
                    cur = slots_state[sid]["door"]
                    new_door = "CLOSED" if cur == "OPEN" else "OPEN"
                    slots_state[sid]["door"] = new_door
                    print(f"-> Cửa ngăn #{sid} đổi thành: {new_door}")
                    send_telemetry(client, sid)
                else:
                    print("Ngăn không hợp lệ")
            except ValueError:
                print("Vui lòng nhập số nguyên")
        elif choice == "3":
            try:
                sid = int(input("Nhập số ngăn (1-4): "))
                if sid in slots_state:
                    cur = slots_state[sid]["package"]
                    new_pkg = not cur
                    slots_state[sid]["package"] = new_pkg
                    print(f"-> Cảm biến IR ngăn #{sid} phát hiện bưu kiện: {new_pkg}")
                    send_telemetry(client, sid)
                else:
                    print("Ngăn không hợp lệ")
            except ValueError:
                print("Vui lòng nhập số nguyên")
        elif choice == "4":
            otp = input("Nhập mã OTP 6 số: ").strip()
            send_keypad_otp(client, otp)
        elif choice == "5":
            print("\nTrạng thái 4 ngăn:")
            for k, v in slots_state.items():
                print(f"  Ngăn #{k}: Cửa = {v['door']}, Bưu kiện = {v['package']}")
        elif choice == "0":
            break

    client.loop_stop()
    client.disconnect()

if __name__ == "__main__":
    main()
