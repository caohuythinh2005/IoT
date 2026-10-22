# 📖 TÀI LIỆU ĐẶC TẢ CHI TIẾT REST API - SMART LOCKER

Hệ thống cung cấp chuẩn giao tiếp RESTful API qua giao thức HTTP/JSON, phục vụ cho Web Shipper, Web Admin Dashboard và Android App (bàn giao cho bạn **Tâm**).

* **Base URL:** `http://localhost:8000/api/v1`
* **Swagger UI tương tác trực tiếp:** `http://localhost:8000/docs`
* **ReDoc:** `http://localhost:8000/redoc`
* **Chuẩn xác thực:** JWT Bearer Token qua header: `Authorization: Bearer <access_token>`

---

## 📑 MỤC LỤC ENDPOINTS

| Nhóm chức năng | Phương thức | Endpoint | Phân quyền | Mô tả ngắn |
| :--- | :---: | :--- | :---: | :--- |
| **1. Auth** | `POST` | `/auth/login` | Public | Đăng nhập hệ thống, lấy JWT Token |
| | `GET` | `/auth/me` | User | Xem thông tin tài khoản hiện tại |
| **2. Lockers** | `GET` | `/lockers` | Public | Lấy trạng thái thời gian thực của cả 4 ngăn tủ |
| | `GET` | `/lockers/{slot_id}` | Public | Lấy chi tiết trạng thái 1 ngăn tủ |
| | `POST` | `/lockers/{slot_id}/force-open` | Admin | Mở cưỡng bức ngăn tủ để xử lý sự cố / hàng quá hạn |
| **3. Packages** | `POST` | `/packages/deposit` | Shipper/Admin | Shipper gửi hàng: tự gán ngăn, sinh OTP, mở tủ |
| | `POST` | `/packages/verify-otp` | Public | Khách nhập mã OTP nhận hàng (giao diện Web) |
| | `GET` | `/packages/active` | Shipper/Admin | Xem danh sách bưu kiện đang chờ nhận |
| **4. Admin** | `GET` | `/admin/device` | Admin | Lấy thông tin phần cứng ESP32 (IP, MAC, FW, Pin) |
| | `GET` | `/admin/logs` | Admin | Xem lịch sử sự kiện hệ thống (audit logs) |
| | `POST` | `/admin/alarm` | Admin | Kích hoạt còi báo động khẩn cấp |
| | `POST` | `/admin/reset-lockout` | Admin | Mở khóa cưỡng bức bàn phím khi bị khóa 120s |

---

## 👥 THÔNG TIN TÀI KHOẢN & VAI TRÒ KIỂM THỬ (TEST ACCOUNTS)

Hệ thống phân chia 3 nhóm đối tượng thao tác với các cơ chế định danh và phân quyền cụ thể:

| Đối tượng | Tên đăng nhập (`username`) | Mật khẩu (`password`) | Cơ chế xác thực | Quyền hạn & Chức năng kiểm thử |
| :--- | :---: | :---: | :--- | :--- |
| 🛡️ **Quản trị viên (Admin)** | `admin` | `admin123` | **JWT Token** (`role: admin`) | **Toàn quyền:** Xem Digital Twin 4 ngăn, mở cưỡng bức ngăn tủ (`force-open`), xem nhật ký sự kiện (`logs`), kiểm tra trạng thái phần cứng (`device`), kích hoạt còi báo động, mở khóa bàn phím khi bị lockout. |
| 🚚 **Người giao hàng (Shipper)** | `shipper` | `shipper123` | **JWT Token** (`role: shipper`) | **Gửi hàng:** Đăng nhập tạo đơn gửi hàng (`/packages/deposit`), nhận ngăn trống được tự động gán, lệnh mở chốt điện để bỏ đồ, xem danh sách bưu kiện đang chờ nhận (`/packages/active`). |
| 👤 **Khách nhận hàng (Client)** | *Không cần tài khoản* | *Không cần mật khẩu* | **Mã OTP 6 chữ số** (Single-use, 24h) | **Nhận hàng:** Không cần đăng ký/đăng nhập. Khách nhận mã OTP 6 số qua Gmail/SMS, nhập mã trực tiếp trên bàn phím ma trận tại tủ hoặc qua API Public `POST /packages/verify-otp`. |

### 📋 Dữ liệu mẫu dùng cho Client / Khách hàng:
* **Số điện thoại nhận hàng mẫu:** `0987654321` hoặc `0912345678`
* **Email nhận mã OTP mẫu:** `khachhang@gmail.com` (hoặc email thật của bạn để nhận mail từ Gmail SMTP)
* **Mã OTP test:** Sinh ngẫu nhiên 6 số (ví dụ: `409656`). Có thể lấy mã trực tiếp từ:
  1. Phản hồi JSON của API `POST /packages/deposit` (trường `"otp"`).
  2. Nội dung email gửi tới hòm thư người nhận.
  3. Màn hình console log của Backend Server.

---

## 1. XÁC THỰC & TÀI KHOẢN (AUTHENTICATION)

### 1.1. Đăng nhập hệ thống (`POST /auth/login`)
* **Mục đích:** Xác thực người dùng và trả về JWT Bearer token tương ứng với vai trò (`admin` hoặc `shipper`).
* **Quyền hạn:** Public
* **Tài khoản sử dụng:**
  * **Admin:** `admin` / `admin123`
  * **Shipper:** `shipper` / `shipper123`

#### Request:
* **Headers:** `Content-Type: application/json`
* **Body:**
```json
{
  "username": "shipper",
  "password": "shipper123"
}
```

#### Response:
* **Status:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "role": "shipper",
  "username": "shipper"
}
```
* **Lỗi thường gặp:**
  * `401 Unauthorized`: Tên đăng nhập hoặc mật khẩu không chính xác.

---

### 1.2. Tra cứu thông tin tài khoản (`GET /auth/me`)
* **Mục đích:** Kiểm tra thông tin người dùng từ token.
* **Quyền hạn:** Yêu cầu đăng nhập (`Authorization: Bearer <token>`).

#### Response:
* **Status:** `200 OK`
```json
{
  "id": 2,
  "username": "shipper",
  "role": "shipper"
}
```

---

## 2. QUẢN LÝ NGĂN TỦ (LOCKERS - DIGITAL TWIN)

### 2.1. Lấy trạng thái thời gian thực của cả 4 ngăn (`GET /lockers`)
* **Mục đích:** Cung cấp dữ liệu Digital Twin cho Web Dashboard / Mobile App hiển thị trạng thái của 4 ngăn tủ.
* **Quyền hạn:** Public

#### Response:
* **Status:** `200 OK`
```json
[
  {
    "slot_id": 1,
    "status": "OCCUPIED",
    "door": "CLOSED",
    "lock": "LOCKED",
    "package": true,
    "vbat": 12.4,
    "rssi": -65,
    "last_update": 1728285120
  },
  {
    "slot_id": 2,
    "status": "EMPTY",
    "door": "CLOSED",
    "lock": "LOCKED",
    "package": false,
    "vbat": 12.4,
    "rssi": -65,
    "last_update": 1728285120
  },
  {
    "slot_id": 3,
    "status": "EMPTY",
    "door": "CLOSED",
    "lock": "LOCKED",
    "package": false,
    "vbat": 12.4,
    "rssi": -65,
    "last_update": 1728285120
  },
  {
    "slot_id": 4,
    "status": "EXPIRED",
    "door": "CLOSED",
    "lock": "LOCKED",
    "package": true,
    "vbat": 12.4,
    "rssi": -65,
    "last_update": 1728285120
  }
]
```

#### Giải thích các trường trạng thái:
* `status`: 
  * `EMPTY`: Ngăn trống, sẵn sàng nhận hàng.
  * `OCCUPIED`: Đang chứa bưu kiện hợp lệ.
  * `EXPIRED`: Bưu kiện đã quá hạn 24 giờ chưa lấy.
  * `FAULT`: Báo lỗi (cảm biến bất thường hoặc cửa mở quá lâu).
  * `OPEN`: Cửa ngăn tủ đang mở.
* `door`: `OPEN` (mở) hoặc `CLOSED` (đóng).
* `lock`: `LOCKED` (đã khóa chốt) hoặc `UNLOCKED` (chốt đang rút mở).
* `package`: `true` (có đồ trong ngăn) hoặc `false` (ngăn rỗng).

---

### 2.2. Lấy thông tin 1 ngăn tủ (`GET /lockers/{slot_id}`)
* **Path Parameter:** `slot_id` (1 đến 4).
* **Response:** Chi tiết thông tin ngăn tủ đó tương tự cấu trúc trên.

---

### 2.3. Admin mở cưỡng bức ngăn tủ (`POST /lockers/{slot_id}/force-open`)
* **Mục đích:** Cho phép Quản trị viên can thiệp mở tủ trong các trường hợp bưu kiện quá hạn (`EXPIRED`) hoặc sự cố.
* **Quyền hạn:** Chỉ dành cho `Admin` (`Authorization: Bearer <admin_token>`).

#### Request:
* **Body:**
```json
{
  "reason": "Thu hồi hàng quá hạn 24 giờ của khách bỏ quên"
}
```

#### Response:
* **Status:** `200 OK`
```json
{
  "message": "Đã gửi lệnh mở cưỡng bức ngăn #2 thành công",
  "slot_id": 2,
  "req_id": "CMD_FORCE_1728285120"
}
```

---

## 3. GỬI HÀNG & QUẢN LÝ BƯU KIỆN (PACKAGES & OTP)

### 3.1. Shipper gửi hàng vào tủ (`POST /packages/deposit`)
* **Mục đích:** 
  1. Tự động tìm ngăn tủ còn trống (`EMPTY`).
  2. Bắn lệnh MQTT mở chốt ngăn tủ đó trong 3.000ms.
  3. Tự động sinh mã OTP 6 chữ số ngẫu nhiên (hạn 24 giờ).
  4. Gửi email thông báo OTP cho người nhận.
* **Quyền hạn:** `Shipper` hoặc `Admin`.

#### Request:
* **Headers:** `Authorization: Bearer <shipper_token>`
* **Body:**
```json
{
  "receiver_phone": "0987654321",
  "receiver_email": "khachhang@gmail.com"
}
```

#### Response:
* **Status:** `200 OK`
```json
{
  "message": "Đã gán và mở ngăn #1 cho Shipper gửi hàng thành công!",
  "slot_id": 1,
  "receiver_phone": "0987654321",
  "receiver_email": "khachhang@gmail.com",
  "otp": "409656",
  "created_at": "2026-10-22T20:00:00Z",
  "expires_at": "2026-10-23T20:00:00Z"
}
```

* **Lỗi thường gặp:**
  * `400 Bad Request`: "Tất cả các ngăn tủ hiện đã đầy, không còn ngăn trống!"

---

### 3.2. Xác thực OTP nhận hàng (`POST /packages/verify-otp`)
* **Mục đích:** Khách hàng nhập mã OTP để nhận đồ (giao diện Web/App thay thế cho bàn phím tại tủ).
* **Quyền hạn:** Public

#### Request:
* **Body:**
```json
{
  "otp": "409656"
}
```

#### Response khi OTP ĐÚNG:
* **Status:** `200 OK`
```json
{
  "success": true,
  "message": "Mã OTP chính xác! Đã mở ngăn #1.",
  "slot_id": 1
}
```

#### Response khi OTP SAI:
* **Status:** `400 Bad Request`
```json
{
  "detail": "Mã OTP không hợp lệ hoặc đã hết hạn! (Lần sai 1/3)"
}
```

#### Response khi NHẬP SAI QUÁ 3 LẦN (BRUTE-FORCE):
* **Status:** `403 Forbidden`
```json
{
  "detail": "Nhập sai quá 3 lần! Bàn phím bị khóa trong 120 giây và đã báo động Admin."
}
```

#### Response khi đang trong thời gian khóa bàn phím:
* **Status:** `429 Too Many Requests`
```json
{
  "detail": "Bàn phím đang bị tạm khóa do nhập sai nhiều lần. Vui lòng chờ 115 giây."
}
```

---

### 3.3. Xem danh sách bưu kiện đang chờ nhận (`GET /packages/active`)
* **Quyền hạn:** `Shipper` hoặc `Admin`.

#### Response:
* **Status:** `200 OK`
```json
[
  {
    "id": 1,
    "slot_id": 1,
    "receiver_phone": "0987654321",
    "receiver_email": "khachhang@gmail.com",
    "otp": "409656",
    "created_at": "2026-10-22T20:00:00Z",
    "expires_at": "2026-10-23T20:00:00Z",
    "otp_used": false,
    "failed_attempts": 0
  }
]
```

---

## 4. QUẢN TRỊ & GIÁM SÁT HỆ THỐNG (ADMIN OPERATIONS)

### 4.1. Lấy thông tin phần cứng ESP32 (`GET /admin/device`)
* **Mục đích:** Giám sát Device Registry, phiên bản Firmware, IP, MAC của tủ.
* **Quyền hạn:** Chỉ `Admin`.

#### Response:
* **Status:** `200 OK`
```json
{
  "device_id": "LOCKER_HUST_TUAN_01",
  "fw_ver": "1.0.4",
  "total_slots": 4,
  "ip": "192.168.1.50",
  "mac": "24:6F:28:1A:BC:01",
  "last_heartbeat": "2026-10-22T20:01:00Z"
}
```

---

### 4.2. Xem nhật ký kiểm toán hệ thống (`GET /admin/logs?limit=50`)
* **Mục đích:** Truy vết toàn bộ lịch sử các lần mở tủ, gửi đồ, nhập sai OTP, báo động.
* **Quyền hạn:** Chỉ `Admin`.
* **Query Parameter:** `limit` (mặc định: 50).

#### Response:
* **Status:** `200 OK`
```json
[
  {
    "id": 12,
    "timestamp": "2026-10-22T20:02:55Z",
    "event_type": "RESET_LOCKOUT",
    "slot_id": null,
    "details": "Admin 'admin' manually reset lockout state."
  },
  {
    "id": 11,
    "timestamp": "2026-10-22T20:02:54Z",
    "event_type": "FORCE_OPEN",
    "slot_id": 2,
    "details": "Admin 'admin' force opened slot #2. Reason: Thu hồi bưu kiện quá hạn"
  },
  {
    "id": 10,
    "timestamp": "2026-10-22T20:02:53Z",
    "event_type": "BRUTE_FORCE_LOCKOUT",
    "slot_id": null,
    "details": "Brute-force detected (>=3 attempts). Locked for 120s."
  },
  {
    "id": 9,
    "timestamp": "2026-10-22T20:02:51Z",
    "event_type": "CORRECT_OTP",
    "slot_id": 1,
    "details": "Valid OTP entered. Unlocking slot #1."
  },
  {
    "id": 8,
    "timestamp": "2026-10-22T20:02:44Z",
    "event_type": "DEPOSIT_INITIATED",
    "slot_id": 1,
    "details": "Shipper 'shipper' deposited package for phone 0987654321. OTP generated."
  }
]
```

---

### 4.3. Kích hoạt còi báo động bằng tay (`POST /admin/alarm`)
* **Mục đích:** Admin chủ động bật còi cảnh báo khẩn cấp tại tủ.
* **Quyền hạn:** Chỉ `Admin`.
* **Query Parameter:** `duration_ms` (mặc định: 5000ms).

#### Response:
* **Status:** `200 OK`
```json
{
  "message": "Đã gửi lệnh kích hoạt còi báo động",
  "duration_ms": 5000
}
```

---

### 4.4. Mở khóa cưỡng bức bàn phím (`POST /admin/reset-lockout`)
* **Mục đích:** Xóa trạng thái khóa 120s do Brute-force để bàn phím hoạt động lại ngay lập tức mà không cần chờ hết giờ.
* **Quyền hạn:** Chỉ `Admin`.

#### Response:
* **Status:** `200 OK`
```json
{
  "message": "Đã đặt lại trạng thái bảo mật bàn phím thành công."
}
```

---

## 📦 TÀI NGUYÊN KIỂM THỬ BÀN GIAO (COLLECTION & SPECS)

1. **Postman Collection định dạng YAML v3 (Dành cho Postman Local Mode mới):**
   👉 [`postman/smart_locker_postman_collection.yaml`](postman/smart_locker_postman_collection.yaml)
2. **Đặc tả chuẩn OpenAPI Specification (YAML 3.1):**
   👉 [`postman/openapi.yaml`](postman/openapi.yaml)
3. **Postman Collection định dạng JSON truyền thống:**
   👉 [`postman/smart_locker_postman_collection.json`](postman/smart_locker_postman_collection.json)
