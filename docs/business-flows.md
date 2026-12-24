# Quy trình nghiệp vụ tủ gửi đồ — bản để duyệt

Đối chiếu với code ngày 25/12/2026 (đọc code, phần lớn chưa chạy thử từng trường hợp).

Cột **TT**: ✅ đã xử lý đúng · ⚠️ thiếu hoặc sai, có đề xuất · ❓ cần bạn quyết định.
Cột **Đề xuất** để trống nghĩa là giữ nguyên.

## Trạng thái thực hiện (25/12/2026)

**Đã làm mọi mục ⚠️ trừ D7.** Các bảng bên dưới giữ nguyên hành vi **trước khi sửa** để đối chiếu.

| Mã | Đã làm thế nào |
|---|---|
| A1.3, A1.4 | Lỗi 409 nêu lý do từng ngăn, hoặc "tủ đang mất kết nối" |
| A2.3, A2.4 | Đơn `pending` bị huỷ sau 30 giây nếu tủ không nhận (khi tủ đang online) |
| A3.2, A3.3, B2.3 | Cửa đóng mà chưa xong thì nhả khoá lại mỗi 10 giây, tối đa 5 phút |
| A3.4, B2.5, C3.4 | Cửa mở quá 60 giây: còi nhắc mỗi 10 giây |
| A4.2 | Thử lại giãn dần tới 2 phút, ghi log, web báo sau 5 phút |
| B0 | Chỉ nhận mã khi có ngăn `OCCUPIED` |
| B1.4, D1 | Email cho admin; D1 còi kêu thêm |
| B2.2 | Tủ từ chối, hoặc 30 giây không mở: đơn về `ready`, mã dùng lại được |
| C1.3 | Tủ mất kết nối thì báo lỗi ngay, không gửi lệnh |
| C1.4 | Web hiện kết quả lệnh, log ghi nhận hoặc từ chối |
| C2.4, C3.3 | Chỉ huỷ đơn (kể cả đơn `fault`) khi cửa thực sự mở; không mở thì ngăn về trạng thái cũ |
| D3 | Cảm biến đồ được lọc liên tục: giá trị mới phải giữ 1 giây (cửa mở), 2 giây (cửa đóng), thêm 5 giây nếu đóng cửa làm kết quả đổi |
| D6 | `stack.sh`, `stack.ps1` mặc định giữ database |

**Chưa làm:** D7 (mật khẩu và ACL cho MQTT, cần nạp lại cấu hình board) và các mục ❓:
A1.2, A3.5, A3.7, A4.3, A4.4, B1.5, B3.1, B3.3, C1.2, C2.2, C2.5, C3.2, D2.

Hai trạng thái luôn đi song song:

- **Ngăn** (trên board): `EMPTY`, `DEPOSITING`, `OCCUPIED`, `PICKING_UP`, `ADMIN_OPEN`, `EXPIRED`, `FAULT`
- **Đơn** (trên backend): `pending`, `ready`, `reserved`, `opening`, `completed`, `cancelled`, `fault`

---

## A. Shipper gửi đồ

Luồng chuẩn: tạo đơn (`pending`) → tủ mở khoá (`DEPOSITING`) → mở cửa, đặt đồ, đóng cửa → `OCCUPIED` → sinh mã (`ready`) → gửi email.

### A1. Tạo đơn trên web

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| A1.1 | Thiếu SĐT, email sai định dạng | Từ chối (422) | | ✅ |
| A1.2 | Kiện hàng không vừa ngăn nào | Web không đề xuất ngăn; backend không kiểm tra kích thước | Web chặn nút gửi | ❓ |
| A1.3 | Không còn ngăn trống (có đơn, `FAULT`, cửa mở, có vật trong ngăn) | 409, ghi log `DEPOSIT_REFUSED` | Hiện rõ lý do cho shipper | ⚠️ |
| A1.4 | Board mất mạng, trạng thái cũ hơn 60 giây | 409 như "không còn ngăn" | Báo riêng "tủ đang mất kết nối" | ⚠️ |
| A1.5 | Broker mất kết nối | 503 | | ✅ |
| A1.6 | Hai shipper cùng gửi một ngăn | Mỗi ngăn chỉ một đơn mở, người sau bị 409 | | ✅ |

### A2. Gửi lệnh xuống tủ

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| A2.1 | Tủ nhận lệnh | `DEPOSITING`, mở khoá 3 giây | | ✅ |
| A2.2 | Tủ từ chối (khoá khác đang đóng điện, chưa đồng bộ giờ, lệnh hết hạn) | Đơn `cancelled`, web hiện kết quả | | ✅ |
| A2.3 | Lệnh bị mất, tủ tắt ngay sau khi tạo đơn | Đơn `pending` mãi, chiếm ngăn | Tự huỷ sau 30 giây nếu tủ không xác nhận | ⚠️ |
| A2.4 | Backend gửi lệnh lỗi (503 "không chắc đã gửi") | Đơn `pending` mãi | Như A2.3 | ⚠️ |

### A3. Mở cửa, đặt đồ, đóng cửa

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| A3.1 | Mở cửa, đặt đồ, đóng | `OCCUPIED` | | ✅ |
| A3.2 | Không kịp mở cửa trong 3 giây mở khoá | Khoá đóng lại, không mở lại; 5 phút sau `FAULT` | Nhả khoá lại mỗi 10 giây như khi lấy đồ, hoặc huỷ đơn sau 1 phút | ⚠️ |
| A3.3 | Đóng cửa mà chưa đặt đồ | LCD ghi "Open door again" nhưng khoá không nhả lại; 5 phút sau `FAULT` | Nhả khoá lại như A3.2 | ⚠️ |
| A3.4 | Mở cửa rồi bỏ đi, không đóng | 5 phút sau `FAULT` | Kêu còi nhắc sau 1 phút | ⚠️ |
| A3.5 | Shipper muốn huỷ giữa chừng | Không có chức năng | Nút "Huỷ" trên web khi đơn còn `pending` | ❓ |
| A3.6 | Cảm biến không thấy đồ dù đã đặt | Kẹt `DEPOSITING`, rồi `FAULT` | Admin xử lý (luồng C) | ✅ |
| A3.7 | Cảm biến báo có đồ dù ngăn trống | Thành `OCCUPIED`, gửi mã cho một ngăn rỗng | Đọc 2–3 lần liên tiếp mới tin | ❓ |
| A3.8 | Board mất điện khi đang gửi | Khởi động lại thành `FAULT`, đơn `fault` | | ✅ |
| A3.9 | Mất mạng khi đang gửi | Tủ vẫn hoàn tất, gửi sự kiện khi có mạng lại | | ✅ |

### A4. Sinh mã và gửi email

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| A4.1 | Gửi email thành công | Mã sống 24 giờ, log `CODE_SENT` | | ✅ |
| A4.2 | Máy chủ mail lỗi | Thử lại mỗi 2 giây, không ai được báo | Giãn nhịp thử lại, cảnh báo trên web sau 5 phút | ⚠️ |
| A4.3 | Shipper nhập sai email | Người khác nhận mã; không sửa được | Cho sửa email và gửi mã mới (mã cũ bị huỷ) | ❓ |
| A4.4 | Người nhận làm mất email | Không gửi lại được | Nút "Gửi mã mới" | ❓ |

---

## B. Người nhận lấy đồ

Luồng chuẩn: nhập 6 số + `#` → backend duyệt (`reserved`) → tủ mở (`PICKING_UP`, đơn `opening`) → mở cửa, lấy đồ, đóng → `EMPTY` (`completed`).

### B0. Khi nào bàn phím được nhận mã

**Đã duyệt và đã làm (25/12/2026):** bàn phím chỉ nhận mã khi có ít nhất một ngăn `OCCUPIED`.
Bảng dưới ghi lại hành vi **trước khi sửa**.

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| B0.1 | Tủ trống (`EMPTY`), có người bấm số | Vẫn nhận 6 số và gửi đi; luôn bị từ chối, tính vào số lần sai, 3 lần là khoá bàn phím 120 giây và còi kêu | Không nhận số; LCD báo "No parcel to collect" | ⚠️ |
| B0.2 | Đang gửi (`DEPOSITING`) hoặc admin đang mở | LCD chuyển sang màn nhập mã, che mất hướng dẫn thao tác | Bỏ qua phím số, giữ màn hướng dẫn | ⚠️ |
| B0.3 | `FAULT` hoặc `EXPIRED` | Vẫn nhận mã; mã đúng được backend duyệt nhưng tủ từ chối, đơn kẹt `reserved` | Không nhận số; LCD báo liên hệ quản trị | ⚠️ |
| B0.4 | Nhiều ngăn, có ngăn `OCCUPIED` | Nhận mã | Giữ nguyên, vì mã không gắn với ngăn đang hiển thị | ✅ |

### B1. Nhập mã

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| B1.1 | Chưa đủ 6 số | LCD "Enter all 6 digits" | | ✅ |
| B1.2 | Mã đúng | Cấp quyền một lần, mở khoá | | ✅ |
| B1.3 | Mã sai | "Code not accepted", đếm số lần | | ✅ |
| B1.4 | Sai 3 lần | Khoá bàn phím 120 giây, còi 5 giây | Gửi email cảnh báo admin (hàm có sẵn, chưa được gọi) | ⚠️ |
| B1.5 | Mã hết hạn (quá 24 giờ) | Báo như mã sai, tính vào số lần sai | Báo riêng "mã đã hết hạn" | ❓ |
| B1.6 | Mã đã dùng hoặc đơn đã huỷ | Từ chối | | ✅ |
| B1.7 | Mất mạng, backend tắt, hoặc quá 10 giây | "Server unavailable", mã chưa bị dùng | | ✅ |
| B1.8 | Tủ chưa đồng bộ giờ | "Clock syncing" | | ✅ |

### B2. Mở khoá và lấy đồ

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| B2.1 | Mở, lấy đồ, đóng | `EMPTY`, đơn `completed` | | ✅ |
| B2.2 | Backend đã cấp quyền nhưng tủ không nhận được, hoặc tủ từ chối (đang bận) | Đơn kẹt `reserved`, **mã không dùng lại được** | Trả đơn về `ready` nếu tủ không xác nhận mở sau 30 giây | ⚠️ |
| B2.3 | Không kịp mở cửa trong 3 giây | Không nhả khoá lại; 5 phút sau `FAULT`, mã đã mất | Nhả khoá lại mỗi 10 giây | ⚠️ |
| B2.4 | Đóng cửa mà còn đồ | Nhả khoá lại mỗi 10 giây để lấy tiếp | | ✅ |
| B2.5 | Mở cửa rồi không đóng | 5 phút sau `FAULT` | Còi nhắc sau 1 phút | ⚠️ |
| B2.6 | Cảm biến không thấy đồ còn lại | Coi là `completed`; lần đọc sau thấy đồ thì `FAULT` | | ✅ |
| B2.7 | Board mất điện khi đang lấy | `FAULT`, đơn `fault` | | ✅ |

### B3. Không đến lấy

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| B3.1 | Quá 24 giờ | Mã hết hiệu lực, ngăn vẫn `OCCUPIED`, có trong trang thống kê | Email nhắc trước khi hết hạn; báo admin khi quá hạn | ❓ |
| B3.2 | Xử lý hàng quá hạn | Admin mở cưỡng bức | | ✅ |
| B3.3 | Gia hạn cho người nhận | Không có | Nút "Gia hạn / gửi mã mới" cho admin | ❓ |

---

## C. Admin mở cưỡng bức

Luồng chuẩn: bấm "Mở cưỡng bức" + lý do → tủ mở (`ADMIN_OPEN`), đơn đang mở bị `cancelled` → mở cửa, xử lý, đóng → `EMPTY` (trống) hoặc `EXPIRED` (còn đồ).

### C1. Gửi lệnh

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| C1.1 | Không phải admin | 403 | | ✅ |
| C1.2 | Không nhập lý do | Dùng lý do mặc định | Bắt buộc nhập | ❓ |
| C1.3 | Tủ đang mất mạng | Web vẫn báo "đã gửi" | Báo ngay "tủ đang mất kết nối" | ⚠️ |
| C1.4 | Tủ từ chối (ngăn đang thao tác, khoá đang đóng điện) | Không hiện gì trên web hay log | Hiện kết quả và ghi log | ⚠️ |

### C2. Theo trạng thái ngăn lúc mở

| Mã | Ngăn đang | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| C2.1 | `EMPTY` | Mở, đóng lại thì về `EMPTY` | | ✅ |
| C2.2 | `OCCUPIED` | Mở, huỷ đơn ngay | Báo email cho người nhận và shipper | ❓ |
| C2.3 | `EXPIRED` | Mở để lấy hàng ra | | ✅ |
| C2.4 | `FAULT` | Mở được; đóng lại trống thì về `EMPTY` | Đóng luôn đơn `fault` cũ (hiện nằm mãi trong danh sách) | ⚠️ |
| C2.5 | `DEPOSITING`, `PICKING_UP`, `ADMIN_OPEN` | Từ chối, phải đợi tối đa 5 phút | Cho admin huỷ thao tác đang chạy | ❓ |

### C3. Sau khi mở

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| C3.1 | Lấy hết đồ, đóng | `EMPTY` | | ✅ |
| C3.2 | Đóng mà còn đồ | `EXPIRED`, đơn đã huỷ, khách không lấy được | Hỏi admin: giữ lại hay trả đơn về `ready` kèm mã mới | ❓ |
| C3.3 | Không mở cửa | 5 phút sau `FAULT`; đơn đã huỷ dù đồ còn trong tủ | Chỉ huỷ đơn khi cửa thực sự đã mở | ⚠️ |
| C3.4 | Mở cửa rồi không đóng | 5 phút sau `FAULT` | Còi nhắc | ⚠️ |
| C3.5 | Board mất điện khi đang mở | `FAULT` | | ✅ |

---

## D. Sự cố chung

| Mã | Tình huống | Hệ thống hiện tại | Đề xuất | TT |
|---|---|---|---|---|
| D1 | Cạy cửa khi ngăn có hàng | `FAULT`, đơn `fault`, không ai được báo | Còi và email cho admin | ⚠️ |
| D2 | Cửa mở khi ngăn trống | `FAULT` | Còi và log | ❓ |
| D3 | Cảm biến đọc nhầm một lần khi ngăn trống | `FAULT` | Cần 2–3 lần liên tiếp | ⚠️ |
| D4 | Board khởi động lại khi `OCCUPIED` | Giữ nguyên `OCCUPIED` | | ✅ |
| D5 | Backend khởi động lại | Đơn được giữ; chờ trạng thái mới rồi mới nhận đơn | | ✅ |
| D6 | `stack.sh start` không kèm `--keep-db` | **Xoá database**, hàng đang trong tủ mất đơn | Đổi mặc định thành giữ database | ⚠️ |
| D7 | MQTT không mật khẩu | Ai cùng mạng cũng gửi được lệnh mở tủ | Tài khoản và ACL cho MQTT trước khi dùng thật | ⚠️ |

---

## Thứ tự nên làm

1. **Khách hoặc shipper bị kẹt:** A2.3, A3.2, A3.3, B0.1–B0.3, B2.2, B2.3
2. **An toàn và mất dữ liệu:** D1, D6, D7, B1.4
3. **Admin vận hành:** C1.3, C1.4, C2.4, C3.3
4. **Tính năng thêm:** các mục ❓

Lưu ý: A3.2, A3.3 và B2.3 chỉ gây kẹt khi khoá điện đã lắp và chốt thật sự giữ cửa.
