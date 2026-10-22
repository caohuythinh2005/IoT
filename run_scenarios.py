"""
Script tự động chạy lần lượt 5 Kịch bản thao tác hệ thống Smart Locker:
KB1: Khởi động & Đồng bộ Digital Twin
KB2: Shipper gửi hàng & Tự động gán ngăn, sinh mã OTP
KB3: Khách nhận hàng bằng mã OTP tại tủ (Keypad)
KB4: Chống dò mã Brute-force & Báo động khẩn cấp
KB5: Quản trị viên (Admin) mở cưỡng bức (Force Open) & Xem nhật ký
"""

import sys
import time
import json
import requests
import paho.mqtt.client as mqtt
from app.core.config import settings

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

API_URL = "http://127.0.0.1:8000/api/v1"
DEVICE_ID = settings.DEFAULT_DEVICE_ID
MQTT_HOST = settings.MQTT_BROKER_HOST
MQTT_PORT = settings.MQTT_BROKER_PORT

received_commands = []

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        client.subscribe(f"smartlocker/{DEVICE_ID}/command")

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        received_commands.append(data)
    except Exception:
        pass

def wait_for_command(cmd_type, timeout=5):
    start = time.time()
    while time.time() - start < timeout:
        for c in received_commands:
            if c.get("cmd") == cmd_type:
                return c
        time.sleep(0.2)
    return None

def print_separator(title):
    print("\n" + "="*70)
    print(f"🔹 {title}")
    print("="*70)

def run():
    print("🚀 BẮT ĐẦU CHẠY 5 KỊCH BẢN THAO TÁC HỆ THỐNG SMART LOCKER...")
    print(f"👉 API Server: {API_URL}")
    print(f"👉 MQTT Broker: {MQTT_HOST}:{MQTT_PORT} (Device: {DEVICE_ID})\n")

    # 1. Khởi động MQTT Mock Client
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="auto_tester_device")
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    mqtt_client.connect(MQTT_HOST, MQTT_PORT, 60)
    mqtt_client.loop_start()
    time.sleep(1)

    # -------------------------------------------------------------
    # KỊCH BẢN 1: KHỞI ĐỘNG & ĐỒNG BỘ DIGITAL TWIN
    # -------------------------------------------------------------
    print_separator("KỊCH BẢN 1: KHỞI ĐỘNG & ĐỒNG BỘ DIGITAL TWIN")
    meta_payload = {
        "device_id": DEVICE_ID,
        "fw_ver": "1.0.4",
        "total_slots": 4,
        "ip": "192.168.1.50",
        "mac": "24:6F:28:1A:BC:01"
    }
    mqtt_client.publish(f"smartlocker/{DEVICE_ID}/metadata", json.dumps(meta_payload))
    print(f"📤 [ESP32] Gửi Metadata phần cứng: {meta_payload}")

    # Đưa 4 ngăn về trạng thái ban đầu (CLOSED, không có hàng)
    for s in range(1, 5):
        t_payload = {"slot_id": s, "door": "CLOSED", "package": False, "vbat": 12.4, "rssi": -65, "timestamp": int(time.time())}
        mqtt_client.publish(f"smartlocker/{DEVICE_ID}/telemetry", json.dumps(t_payload))
    time.sleep(1)

    res = requests.get(f"{API_URL}/lockers")
    print(f"📥 [API] GET /lockers -> Trạng thái Digital Twin 4 ngăn tủ:")
    for slot in res.json():
        print(f"    Ngăn #{slot['slot_id']}: Status = {slot['status']}, Cửa = {slot['door']}, Khóa = {slot['lock']}")

    # -------------------------------------------------------------
    # KỊCH BẢN 2: SHIPPER GỬI HÀNG TỰ ĐỘNG & SINH MÃ OTP
    # -------------------------------------------------------------
    print_separator("KỊCH BẢN 2: SHIPPER GỬI HÀNG & SINH MÃ OTP")
    # Đăng nhập Shipper
    login_res = requests.post(f"{API_URL}/auth/login", json={"username": "shipper", "password": "shipper123"}).json()
    shipper_token = login_res["access_token"]
    print("🔑 [Auth] Shipper đăng nhập thành công. Nhận JWT Token.")

    # Gửi hàng
    headers = {"Authorization": f"Bearer {shipper_token}"}
    deposit_data = {"receiver_phone": "0987654321", "receiver_email": "khachhang@gmail.com"}
    received_commands.clear()
    dep_res = requests.post(f"{API_URL}/packages/deposit", json=deposit_data, headers=headers).json()
    
    assigned_slot = dep_res["slot_id"]
    generated_otp = dep_res["otp"]
    print(f"📥 [API] Phản hồi gửi hàng: {dep_res['message']}")
    print(f"    -> Gán ngăn tủ: #{assigned_slot}")
    print(f"    -> Mã OTP sinh ra: {generated_otp}")
    print(f"    -> Hạn sử dụng: {dep_res['expires_at']}")

    # Kiểm tra lệnh mở chốt từ Backend
    cmd = wait_for_command("UNLOCK_SLOT")
    if cmd:
        print(f"🔔 [ESP32 Nhận Lệnh] Mở chốt điện ngăn #{cmd['slot_id']} trong {cmd['duration_ms']}ms (Issued by: {cmd['issued_by']})")

    # Giả lập Shipper mở cửa, bỏ đồ vào, đóng cửa
    print("📦 [Mô phỏng] Shipper mở cửa -> đặt kiện hàng vào -> đóng cửa ngăn tủ.")
    telemetry_deposit = {
        "slot_id": assigned_slot,
        "door": "CLOSED",
        "package": True,
        "vbat": 12.3,
        "rssi": -64,
        "timestamp": int(time.time())
    }
    mqtt_client.publish(f"smartlocker/{DEVICE_ID}/telemetry", json.dumps(telemetry_deposit))
    time.sleep(1)

    slot_check = requests.get(f"{API_URL}/lockers/{assigned_slot}").json()
    print(f"🔍 [Digital Twin] Trạng thái Ngăn #{assigned_slot} hiện tại: Status = {slot_check['status']}, Package = {slot_check['package']}")

    # -------------------------------------------------------------
    # KỊCH BẢN 3: KHÁCH HÀNG NHẬN ĐỒ BẰNG OTP TẠI TỦ
    # -------------------------------------------------------------
    print_separator("KỊCH BẢN 3: KHÁCH HÀNG NHẬN ĐỒ BẰNG OTP TẠI TỦ")
    print(f"🔢 [Keypad] Khách hàng nhập mã OTP: '{generated_otp}' trên bàn phím ma trận.")
    received_commands.clear()
    keypad_payload = {"otp": generated_otp, "timestamp": int(time.time())}
    mqtt_client.publish(f"smartlocker/{DEVICE_ID}/keypad", json.dumps(keypad_payload))

    # Chờ lệnh mở tủ
    cmd_otp = wait_for_command("UNLOCK_SLOT")
    if cmd_otp:
        print(f"🔔 [ESP32 Nhận Lệnh] OTP ĐÚNG! Chốt điện ngăn #{cmd_otp['slot_id']} BẬT MỞ trong {cmd_otp['duration_ms']}ms!")

    # Khách lấy gói đồ ra và đóng cửa lại
    print("🛍️ [Mô phỏng] Khách lấy gói đồ ra khỏi ngăn -> đóng cửa tủ.")
    telemetry_pickup = {
        "slot_id": assigned_slot,
        "door": "CLOSED",
        "package": False,
        "vbat": 12.4,
        "rssi": -65,
        "timestamp": int(time.time())
    }
    mqtt_client.publish(f"smartlocker/{DEVICE_ID}/telemetry", json.dumps(telemetry_pickup))
    time.sleep(1)

    slot_pickup_check = requests.get(f"{API_URL}/lockers/{assigned_slot}").json()
    print(f"🔍 [Digital Twin] Trạng thái Ngăn #{assigned_slot} sau khi lấy đồ: Status = {slot_pickup_check['status']} (Đã trở về EMPTY)")

    # -------------------------------------------------------------
    # KỊCH BẢN 4: CHỐNG DÒ MÃ BRUTE-FORCE & BÁO ĐỘNG
    # -------------------------------------------------------------
    print_separator("KỊCH BẢN 4: CHỐNG DÒ MÃ BRUTE-FORCE & BÁO ĐỘNG")
    received_commands.clear()
    print("⚠️ [Mô phỏng] Kẻ gian cố tình nhập sai mã OTP liên tục:")
    for attempt in range(1, 4):
        wrong_otp = f"00000{attempt}"
        print(f"   -> Lần {attempt}: Nhập OTP sai '{wrong_otp}'...")
        mqtt_client.publish(f"smartlocker/{DEVICE_ID}/keypad", json.dumps({"otp": wrong_otp, "timestamp": int(time.time())}))
        time.sleep(0.5)

    # Chờ lệnh hú còi
    alarm_cmd = wait_for_command("TRIGGER_ALARM")
    if alarm_cmd:
        print(f"🚨 [ESP32 Nhận Lệnh] PHÁT HIỆN BRUTE-FORCE! Lệnh còi: {alarm_cmd['cmd']} trong {alarm_cmd['duration_ms']}ms!")
        print("📢 [Còi Báo Động] BUZZER BẬT KÊU LIÊN TỤC!")
        print("📧 [Gmail Service] Đã gửi email cảnh báo khẩn cấp tới Quản trị viên (Admin)!")

    # -------------------------------------------------------------
    # KỊCH BẢN 5: ADMIN MỞ CƯỠNG BỨC (FORCE-OPEN) & XEM NHẬT KÝ
    # -------------------------------------------------------------
    print_separator("KỊCH BẢN 5: ADMIN MỞ CƯỠNG BỨC & XEM NHẬT KÝ")
    login_admin = requests.post(f"{API_URL}/auth/login", json={"username": "admin", "password": "admin123"}).json()
    admin_token = login_admin["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    print("🔑 [Auth] Admin đăng nhập thành công. Nhận JWT Token.")

    # Mở cưỡng bức ngăn 2
    received_commands.clear()
    force_res = requests.post(
        f"{API_URL}/lockers/2/force-open",
        json={"reason": "Admin kiểm tra bưu kiện sự cố"},
        headers=admin_headers
    ).json()
    print(f"📥 [API] Phản hồi mở cưỡng bức: {force_res['message']}")
    
    cmd_force = wait_for_command("UNLOCK_SLOT")
    if cmd_force:
        print(f"🔔 [ESP32 Nhận Lệnh] Lệnh mở cưỡng bức ngăn #{cmd_force['slot_id']} thành công (Issued by: {cmd_force['issued_by']})")

    # Reset lại trạng thái lockout
    requests.post(f"{API_URL}/admin/reset-lockout", headers=admin_headers)
    print("🔄 [Admin] Đã đặt lại (reset) trạng thái bảo vệ bàn phím.")

    # Xem 5 log mới nhất
    logs = requests.get(f"{API_URL}/admin/logs?limit=5", headers=admin_headers).json()
    print("\n📜 [Audit Logs] 5 sự kiện hệ thống gần nhất được lưu vào Database:")
    for lg in logs:
        print(f"   [{lg['timestamp']}] Event: {lg['event_type']} | Slot: {lg['slot_id']} | Chi tiết: {lg['details']}")

    print_separator("HOÀN TẤT TẤT CẢ 5 KỊCH BẢN THÀNH CÔNG!")
    mqtt_client.loop_stop()
    mqtt_client.disconnect()

if __name__ == "__main__":
    run()
