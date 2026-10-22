# 📦 Smart Locker IoT Backend & MQTT Server

Hệ thống Backend, RESTful API và MQTT Server cho Đề tài **"Hệ thống tủ đồ thông minh (Smart Locker)"** - HUST 2026.1.  
Phụ trách: **Tuấn (Backend + IoT Server)**

---

## 🛠️ Công nghệ sử dụng
* **Ngôn ngữ:** Python 3.13+ (sử dụng môi trường ảo `.venv`)
* **Framework:** FastAPI (bất đồng bộ asyncio, Swagger UI tại `/docs`)
* **Database:** SQLite + SQLAlchemy ORM (zero-config, tự động sinh file `smart_locker.db`)
* **Giao thức IoT:** MQTT (Local Mosquitto Broker, thư viện `paho-mqtt`)
* **Xác thực:** JWT Bearer Token (phân quyền `admin` và `shipper`)
* **Gửi thông báo:** Gmail SMTP (Gửi OTP và cảnh báo Brute-force khẩn cấp)

---

## 🚀 Hướng dẫn cài đặt & Khởi chạy

### 1. Kích hoạt môi trường ảo & Cài đặt thư viện
```powershell
# Kích hoạt môi trường ảo đã tạo
.venv\Scripts\activate

# Cài đặt các thư viện (đã cài sẵn)
pip install -r requirements.txt
```

### 2. Cấu hình biến môi trường (`.env`)
Chỉnh sửa file `.env` nếu cần thiết (đặc biệt là mật khẩu ứng dụng Gmail):
```ini
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_google_app_password
ADMIN_EMAIL=admin_locker@gmail.com
```
*(Lưu ý: Nếu chưa cấu hình Gmail, hệ thống sẽ tự động in nội dung email ra terminal màn hình dưới dạng MOCK để kiểm thử không bị lỗi).*

### 3. Khởi chạy Backend Server
```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
* **API Documentation (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs)
* **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🎮 Hướng dẫn Kiểm thử với ESP32 Mock Simulator
Để tự kiểm thử toàn bộ luồng phần cứng mà không cần chờ mạch ESP32 thật:
1. Mở một cửa sổ Terminal mới.
2. Chạy lệnh:
```powershell
.venv\Scripts\python -m simulator.esp32_mock
```
3. Menu tương tác cho phép bạn:
   * **1:** Gửi Heartbeat / Metadata thiết bị
   * **2:** Giả lập Đóng / Mở cửa (Magnetic Sensor)
   * **3:** Giả lập Đặt / Lấy bưu kiện (IR Sensor)
   * **4:** Nhập mã OTP từ bàn phím ma trận
   * **5:** Xem trạng thái 4 ngăn tủ tại chỗ

---

## 📡 Bảng chuẩn Giao thức MQTT (Gửi cho bạn Thịnh - Embedded)

Hệ thống tuân thủ 100% chuẩn cấu trúc 4 phần đã thống nhất:

| Phân loại | Topic MQTT | Chiều | Ví dụ Payload (JSON) |
| :--- | :--- | :--- | :--- |
| **Metadata** | `smartlocker/{device_id}/metadata` | ESP32 $\rightarrow$ Cloud | `{"device_id": "LOCKER_HN_01", "fw_ver": "1.0.4", "total_slots": 4, "ip": "192.168.1.50", "mac": "24:6F:28:1A:BC:01"}` |
| **Telemetry** | `smartlocker/{device_id}/telemetry` | ESP32 $\rightarrow$ Cloud | `{"slot_id": 2, "door": "CLOSED", "package": true, "vbat": 12.4, "rssi": -65, "timestamp": 1728285120}` |
| **State** | `smartlocker/{device_id}/state` | Hai chiều | `{"slot_id": 2, "status": "OCCUPIED", "lock": "LOCKED", "otp_used": false, "last_update": 1728285120}` |
| **Keypad OTP** | `smartlocker/{device_id}/keypad` | ESP32 $\rightarrow$ Cloud | `{"otp": "583921", "timestamp": 1728285120}` |
| **Commands** | `smartlocker/{device_id}/command` | Cloud $\rightarrow$ ESP32 | `{"cmd": "UNLOCK_SLOT", "slot_id": 2, "duration_ms": 3000, "req_id": "CMD_8832", "issued_by": "USER_OTP"}` |
| **Alarm Cmd** | `smartlocker/{device_id}/command` | Cloud $\rightarrow$ ESP32 | `{"cmd": "TRIGGER_ALARM", "duration_ms": 5000, "req_id": "CMD_8833", "issued_by": "BRUTE_FORCE_ALERT"}` |

---

## 📬 Bàn giao cho Frontend (Gửi cho bạn Tâm - Web/Android)

1. **Tài liệu API chi tiết (Markdown):** [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
2. **Tài liệu API tương tác trực tiếp (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs)
3. **Bộ Postman Collection:** 
   * Định dạng YAML v3 (Khuyên dùng cho Postman Local Mode mới): [postman/smart_locker_postman_collection.yaml](postman/smart_locker_postman_collection.yaml)
   * Hoặc import file đặc tả chuẩn OpenAPI: [postman/openapi.yaml](postman/openapi.yaml)
   * Định dạng JSON truyền thống: [postman/smart_locker_postman_collection.json](postman/smart_locker_postman_collection.json)
4. **Tài khoản & Dữ liệu kiểm thử (Test Accounts):**
   * **Admin (Quản trị viên):** `admin` / `admin123` (JWT Bearer Token role `admin`)
   * **Shipper (Người giao hàng):** `shipper` / `shipper123` (JWT Bearer Token role `shipper`)
   * **Client (Khách hàng nhận đồ):** *Không cần tài khoản mật khẩu*, xác thực bằng **mã OTP 6 số** qua email/SMS hoặc bàn phím tại tủ. SĐT mẫu: `0987654321`, Email mẫu: `khachhang@gmail.com`.
5. **Các tính năng cốt lõi đã sẵn sàng:**
   * Tự động gán ngăn trống (`auto-assign`) và mở tủ cho Shipper gửi hàng.
   * Sinh mã OTP 6 số ngẫu nhiên, hạn 24 giờ.
   * Gửi OTP qua Gmail tới khách hàng.
   * Khóa bàn phím 120s, bật còi 5s và gửi email khẩn cấp cho Admin khi nhập sai OTP quá 3 lần liên tiếp (Brute-force).
   * Lệnh mở cưỡng bức (`force-open`) cho Admin xử lý hàng quá hạn (`EXPIRED`).
