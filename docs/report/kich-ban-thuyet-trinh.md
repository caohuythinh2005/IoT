# Kịch bản thuyết trình – Hệ thống tủ đồ thông minh (Nhóm T3M)

Tài liệu đi kèm `main.pdf` (18 slide). Mỗi slide gồm: **mục tiêu**, **lời nói gợi ý** (nói tự nhiên, không đọc nguyên văn slide), **điểm cần nhấn** và **giải thích thuật ngữ** nếu bị hỏi. Cuối tài liệu có phần **câu hỏi dễ gặp và cách trả lời**.

**Tổng thời gian gợi ý:** 12–15 phút (trung bình 45–60 giây/slide).

**Gợi ý chia người nói** (theo mảng mỗi người phụ trách, nhóm tự điều chỉnh):

| Slide | Nội dung | Người nói gợi ý |
|---|---|---|
| 1–4 | Mở đầu, giới thiệu, vấn đề | Nguyễn Đình Tuấn Minh |
| 5–6 | Yêu cầu chức năng, phi chức năng | Cao Huy Thịnh |
| 7 | Kiến trúc 4 lớp | Nguyễn Hà Anh Tuấn |
| 8–9 | Linh kiện, chi phí, lợi ích | Nguyễn Đình Tuấn Minh |
| 10–11 | Lựa chọn công nghệ | Nguyễn Hà Anh Tuấn, Vũ Đức Tâm (phần Web) |
| 12–13 | Tiến độ, khó khăn | Cao Huy Thịnh |
| 14–16 | Phân công, kế hoạch, kết thúc | Vũ Đức Tâm |

---

## Slide 1 – Trang tiêu đề (≈ 20 giây)

**Lời nói:**
> Kính chào thầy/cô và các bạn. Chúng em là nhóm T3M. Hôm nay nhóm xin trình bày báo cáo tiến độ bài tập lớn môn IoT với đề tài **Hệ thống tủ đồ thông minh – Smart Locker**.

---

## Slide 2 – Nội dung (≈ 20 giây)

**Lời nói:**
> Bài trình bày đi theo đúng 8 yêu cầu của đề bài: giới thiệu dự án, vấn đề và người dùng, yêu cầu hệ thống, kiến trúc 4 lớp, thiết bị và chi phí, lựa chọn công nghệ, tiến độ hiện tại và phân công công việc. Cuối cùng nhóm trình bày kế hoạch sắp tới.

---

## Slide 3 – Ý 1: Giới thiệu dự án (≈ 40 giây)

**Mục tiêu:** cho người nghe biết đề tài là gì trong một câu.

**Lời nói:**
> Đề tài của nhóm là hệ thống tủ đồ thông minh. Nhóm gồm 4 thành viên như bảng bên phải.
>
> Về ý tưởng: đây là tủ gửi – nhận bưu kiện dùng vi điều khiển ESP32. Shipper gửi hàng qua trang Web, người nhận lấy hàng bất cứ lúc nào bằng một **mã OTP 6 số chỉ dùng một lần**, còn quản trị viên theo dõi được từng ngăn tủ theo thời gian thực.
>
> Bốn nhãn bên dưới là bốn công nghệ chính: ESP32 ở phía thiết bị, Wi-Fi và MQTT để truyền thông, FastAPI với SQLite ở phía máy chủ, và React cho giao diện Web.

---

## Slide 4 – Ý 2: Vấn đề thực tế và người dùng (≈ 60 giây)

**Mục tiêu:** trả lời "ai dùng" và "giải quyết nhu cầu gì".

**Lời nói:**
> Vấn đề rất quen thuộc: khi người nhận không có nhà, shipper phải đứng chờ, giao lại lần sau hoặc gửi nhờ bảo vệ. Việc này tốn thời gian của cả hai bên và dễ thất lạc hàng.
>
> Hệ thống có ba nhóm người dùng:
> - **Shipper**: gửi hàng vào tủ thông qua Web.
> - **Người nhận**, có thể là cư dân chung cư, sinh viên hay nhân viên văn phòng: đến tủ, nhập mã OTP trên bàn phím để lấy hàng.
> - **Quản trị viên**: giám sát tủ, mở khẩn cấp khi cần và xử lý hàng quá hạn.
>
> Hệ thống đáp ứng bốn nhu cầu: nhận hàng 24/7 mà không cần người trông, mỗi kiện có mã dùng một lần nên an toàn, admin biết trạng thái từng ngăn ngay lập tức, và hàng bị bỏ quên sẽ được cảnh báo.
>
> Bên phải là mô hình tủ nhóm thiết kế: 4 ngăn, kích thước rộng 600, sâu 400, cao 800 mm. Cột bên phải tủ là bảng điều khiển gồm màn hình LCD, bàn phím 4×4 và đèn LED trạng thái. Phía dưới là khoang chứa mạch điện, có khóa riêng.

**Điểm nhấn:** bối cảnh triển khai là sảnh chung cư, trường học, tòa nhà có sẵn Wi-Fi và điện lưới. Câu này giải thích vì sao sau này nhóm chọn Wi-Fi.

---

## Slide 5 – Ý 3: Yêu cầu chức năng (≈ 60 giây)

**Mục tiêu:** cho thấy nhóm có 7 yêu cầu chức năng, nhiều hơn mức tối thiểu 5 của đề bài.

**Lời nói:**
> Nhóm đặt ra 7 yêu cầu chức năng, đi theo đúng một vòng gửi – nhận hàng:
> - **FR1** – hệ thống luôn biết mỗi ngăn đang ở trạng thái nào: trống, có hàng, quá hạn hay lỗi.
> - **FR2** – shipper nhập thông tin người nhận, hệ thống tự tìm ngăn trống và tự mở cửa ngăn đó.
> - **FR3** – phát hiện bưu kiện bằng **cảm biến kép**.
> - **FR4** – khi hàng đã vào ngăn, hệ thống sinh mã OTP 6 số và gửi cho người nhận.
> - **FR5** – người nhận nhập mã trên bàn phím, đúng mã thì mở đúng ngăn của mình.
> - **FR6** – sau khi lấy hàng và đóng cửa, mã bị hủy, ngăn quay về trạng thái trống.
> - **FR7** – admin có thể mở cưỡng bức bất kỳ ngăn nào để xử lý hàng bỏ quên.

**Giải thích nếu bị hỏi về "cảm biến kép" (FR3):**
- Công tắc từ chỉ cho biết **cửa đóng hay mở**, không biết bên trong có hàng hay không.
- Cảm biến hồng ngoại chỉ cho biết **có vật trong ngăn**, không biết cửa đã đóng chưa.
- Kết hợp cả hai thì hệ thống mới chắc chắn "hàng đã vào **và** cửa đã đóng" rồi mới gửi OTP. Tương tự, khi lấy hàng phải thấy "hết hàng **và** cửa đã đóng" mới hủy mã.

---

## Slide 6 – Ý 3: Yêu cầu phi chức năng (≈ 75 giây)

**Mục tiêu:** cho thấy mỗi yêu cầu đều có **con số đo được** và **cách kiểm chứng**.

**Lời nói:**
> Nhóm có 5 yêu cầu phi chức năng. Điểm nhóm chú ý là mỗi yêu cầu đều có số đo cụ thể và cách để kiểm chứng.
> - **NFR1 – Tốc độ:** khóa phải mở trong dưới 1,5 giây sau khi nhập đúng mã, giữ mở 3 giây rồi tự khóa lại. Nhóm kiểm chứng bằng cách ghi thời gian trên ESP32 từ phím cuối cùng tới lúc bật chân khóa, đo 20 lần, lấy giá trị lớn nhất.
> - **NFR2 – Chống dò mã:** nhập sai 3 lần liên tiếp thì bàn phím bị khóa 120 giây, còi kêu 5 giây và admin nhận cảnh báo qua Telegram hoặc email trong vòng 5 giây.
> - **NFR3 – Nguồn dự phòng:** khi mất điện lưới, ắc quy tự cấp nguồn, ESP32 không bị khởi động lại và tủ chạy được ít nhất 3 giờ. Cách thử: rút adapter khi đang chạy rồi đọc nguyên nhân reset và bộ đếm thời gian chạy của ESP32.
> - **NFR4 – Bảo mật mã:** đúng 6 chữ số ngẫu nhiên, không trùng với đơn đang chờ trên cùng tủ, dùng một lần, hết hạn sau 24 giờ.
> - **NFR5 – Độ tin cậy:** chạy liên tục 7 ngày, tỉ lệ mở thành công từ 90% trở lên trên ít nhất 50 lần thử, không bị treo.

**Số liệu nên nói nếu bị hỏi "6 số có đủ an toàn không":**
- Có 1.000.000 mã khả dĩ. Mỗi 120 giây chỉ thử được 3 mã.
- Thử hết mất khoảng 1.000.000 ÷ 3 × 120 giây ≈ **463 ngày (≈ 1,27 năm)**, trong khi mã chỉ sống 24 giờ. Vì vậy dò mã bằng tay là không khả thi.

**Lưu ý NFR3:** con số "chạy ≥ 3 giờ" là mục tiêu. Ước tính mức tiêu thụ của ESP32, LCD và cảm biến khoảng 1,2–1,5 W, nên ắc quy 12 V 2,6 Ah đủ dư. Nhóm cần đo thật để có số liệu chính xác.

---

## Slide 7 – Ý 4: Kiến trúc 4 lớp (≈ 75 giây)

**Mục tiêu:** đi qua sơ đồ từ trái sang phải (thiết bị → gateway → server → ứng dụng) và nói rõ giao thức ở từng chặng. Nhãn giao thức đã ghi ngay trên từng mũi tên.

**Lời nói (chỉ vào sơ đồ):**
> - **Lớp 1 – Thiết bị (khung xanh dương):** phía trên là đầu vào: 4 cảm biến từ cửa và 4 cảm biến hồng ngoại phát hiện hàng, đọc qua IC dịch bit 74HC165 nên chỉ tốn vài chân GPIO; bàn phím 4×4 được quét trực tiếp bằng GPIO. Ở giữa là ESP32 chạy firmware máy trạng thái. Phía dưới là đầu ra: MOSFET đóng ngắt 4 khóa 12 V, màn hình LCD qua I²C, còi và LED WS2812.
> - **Lớp 2 – Gateway (khung xanh ngọc):** ESP32 kết nối Wi-Fi 2,4 GHz tới router, router chuyển gói TCP/IP tới máy chủ. Bên dưới là đường cấp nguồn: adapter 12 V qua UPS có ắc quy, hạ áp LM2596 xuống 5 V cho ESP32 và LCD, khóa dùng trực tiếp 12 V.
> - **Lớp 3 – Server (khung xanh lá):** broker MQTT Mosquitto, backend FastAPI nói chuyện với broker bằng paho-mqtt, 2 file SQLite qua SQLAlchemy, và gửi email qua SMTP.
> - **Lớp 4 – Ứng dụng (khung tím):** Web Shipper, trang Admin và app Android (dự kiến) gọi backend bằng HTTPS REST kèm JWT; người nhận nhận OTP qua email.

**Điểm nhấn (mũi tên đứt nét màu đỏ):**
> Nhóm muốn làm rõ một điểm: **MQTT không phải giao thức của riêng chặng thiết bị – router**. Wi-Fi là kết nối vật lý tới router, router chỉ chuyển tiếp gói IP. MQTT chạy **đầu – cuối giữa ESP32 và broker** trên nền TCP/IP, vì vậy mũi tên đỏ đi thẳng từ ESP32 tới broker.

**Thuật ngữ:**
- *GPIO*: chân vào/ra số. *I²C*: bus 2 dây, ở đây dùng cho LCD qua module PCF8574. *RMT*: bộ phát xung của ESP32, dùng để gửi dữ liệu cho LED WS2812.
- *74HC165*: IC dịch bit vào song song – ra nối tiếp, gom 8 tín hiệu cảm biến về 3 chân của ESP32.
- *Broker*: "bưu điện" trung gian của MQTT, nhận tin từ bên gửi rồi chuyển cho các bên đã đăng ký nhận.
- *JWT*: chuỗi token ký số, cấp sau khi đăng nhập, gửi kèm mỗi yêu cầu API để server biết ai đang gọi và có quyền gì.

---

## Slide 8 – Ý 4: Quy trình gửi hàng và lấy hàng (≈ 75 giây)

**Mục tiêu:** kể lại một vòng đời đơn hàng theo 12 bước đánh số; màu mũi tên cho biết kênh truyền (chú thích ở cuối slide).

**Lời nói (đi theo số thứ tự):**
> - **Gửi hàng (bước 1–6):** shipper đăng nhập Web, nhập SĐT/email người nhận (HTTPS). Server tự chọn ngăn trống và gửi lệnh mở qua MQTT. Tủ mở khóa ngăn đó, shipper đặt hàng và đóng cửa. Khi **cảm biến từ báo cửa đóng và cảm biến hồng ngoại báo có hàng**, tủ báo OCCUPIED lên server. Lúc này server mới sinh OTP 6 số, chỉ lưu dạng băm HMAC, rồi gửi email cho người nhận.
> - **Lấy hàng (bước 7–12):** người nhận nhập OTP và phím # tại tủ. Tủ **không tự so mã** mà gửi auth_request lên server. Server kiểm tra mã và trả về auth_response cho phép mở. Tủ mở khóa, người nhận lấy hàng, đóng cửa. Tủ báo ngăn trống (EMPTY), server đánh dấu đơn hoàn tất.

**Điểm nhấn (2 ô ghi chú đỏ):**
> - Mã OTP chỉ được tạo **sau khi tủ xác nhận có hàng thật**, nên không có mã nào trỏ tới một ngăn rỗng.
> - Nhập sai: tủ báo lỗi và không mở; sai 3 lần thì bàn phím bị khóa 120 giây để chống dò mã.

---

## Slide 9 – Ý 5: Danh sách linh kiện (≈ 60 giây)

**Mục tiêu:** cho thấy nhóm biết mỗi linh kiện dùng để làm gì và tổng chi phí.

**Lời nói:**
> Đây là danh sách linh kiện cho phương án tủ 4 ngăn, tổng cộng khoảng **2,26 triệu đồng**. Nhóm chia theo vai trò:
> - **Điều khiển:** ESP32, có sẵn Wi-Fi.
> - **Nhập liệu và hiển thị:** bàn phím 4×4, LCD 20×4, LED WS2812, còi.
> - **Cảm biến kép:** 4 cảm biến từ cửa và 4 cảm biến hồng ngoại.
> - **Chấp hành:** 4 module MOSFET và 4 khóa chốt điện 12 V.
> - **Nguồn:** adapter 12 V 5 A và mạch hạ áp LM2596 xuống 5 V.
> - **Cơ khí:** khung tủ bằng formex.
>
> Hai khoản lớn nhất là khung tủ (1 triệu, khoảng 44%) và 4 khóa chốt (khoảng 23%). Hai khoản này chiếm khoảng 2/3 chi phí.

**Giải thích nếu bị hỏi linh kiện để làm gì:**
- **IC 74HC165**: thanh ghi dịch vào song song – ra nối tiếp. Tủ có 8 tín hiệu (4 cửa + 4 cảm biến hàng); dùng IC này ESP32 chỉ cần khoảng 3 chân để đọc hết, đỡ tốn chân.
- **Module MOSFET**: chân ESP32 chỉ ra 3,3 V và dòng rất nhỏ, không kéo trực tiếp được khóa 12 V khoảng 0,6 A. MOSFET đóng vai trò công tắc điện tử.
- **Module chuyển mức logic**: chuyển tín hiệu giữa linh kiện chạy 5 V và ESP32 chạy 3,3 V để không hỏng chân ESP32.
- **LM2596**: mạch hạ áp xung từ 12 V xuống 5 V, hiệu suất cao hơn ổn áp tuyến tính, ít nóng.

---

## Slide 10 – Ý 5: Lợi ích dự kiến (≈ 45 giây)

**Lời nói:**
> Về lợi ích, có bốn con số chính: nhận hàng 24/7; mã dùng một lần, hết hạn sau 24 giờ; không cần người trực; chi phí linh kiện khoảng 2,26 triệu cho tủ 4 ngăn.
>
> Với từng nhóm người dùng:
> - **Shipper:** giao một lần là xong, không chờ, không phải quay lại.
> - **Người nhận:** chủ động thời gian, chỉ cần nhập 6 số, hàng an toàn hơn.
> - **Quản trị viên:** thấy được từng ngăn theo thời gian thực, nhận cảnh báo và mở khẩn cấp từ xa.
>
> Ngoài ra hệ thống tận dụng Wi-Fi có sẵn của tòa nhà nên không phải mua thêm module truyền thông, và mở rộng dễ: thêm ngăn hoặc thêm tủ.

---

## Slide 11 – Ý 6: Vì sao chọn Wi-Fi + MQTT (≈ 75 giây)

**Mục tiêu:** trả lời hai câu riêng: vì sao **Wi-Fi** (kết nối mạng) và vì sao **MQTT** (giao thức truyền tin).

**Lời nói – bảng trái (Wi-Fi):**
> Nhóm so sánh ba lựa chọn kết nối mạng là Wi-Fi, BLE và LoRaWAN. BLE tiết kiệm điện nhưng tầm ngắn và cần điện thoại hoặc gateway làm cầu nối lên Internet. LoRaWAN đi rất xa nhưng tốc độ thấp, nhận lệnh bị trễ vì phải chờ cửa sổ nhận, và phải mua thêm module lẫn gateway. Tủ của nhóm đặt cố định, có điện lưới, gần điểm Wi-Fi, nên điểm yếu "tốn điện" của Wi-Fi không còn là vấn đề. Hơn nữa ESP32 có sẵn Wi-Fi nên không tốn thêm chi phí.

**Lời nói – bảng phải (MQTT):**
> Ở tầng ứng dụng, nhóm so sánh MQTT với HTTP và CoAP. Điểm quyết định là **tủ phải nhận lệnh ngay lập tức**, ví dụ lệnh mở ngăn cho shipper hay lệnh mở khẩn cấp của admin.
> - Với HTTP, tủ phải liên tục hỏi server "có lệnh mới không", vừa trễ vừa tốn tài nguyên.
> - Với MQTT, tủ giữ một kết nối TCP luôn mở tới broker và **đăng ký** vào topic lệnh. Backend chỉ cần **publish** lệnh là tủ nhận được ngay.
>
> MQTT còn có header rất nhỏ, có các mức đảm bảo gửi tin QoS và cơ chế Last Will để báo thiết bị mất kết nối. Nhóm dùng các topic riêng cho trạng thái, sự kiện, xác nhận, trực tuyến, yêu cầu và phản hồi xác thực, và lệnh. Dữ liệu là JSON theo một định dạng thống nhất gọi là schema v4.

**Thuật ngữ:**
- *Publish/subscribe*: bên gửi đăng tin lên một "kênh" (topic), ai đăng ký kênh đó sẽ nhận được. Hai bên không cần biết địa chỉ của nhau.
- *QoS 0/1/2*: gửi tối đa một lần / ít nhất một lần / đúng một lần.
- *Last Will*: thiết bị đăng ký trước một tin "di chúc"; nếu nó mất kết nối đột ngột, broker tự gửi tin đó cho mọi người.

---

## Slide 12 – Ý 6: CSDL, Backend, Web (≈ 60 giây)

**Lời nói:**
> - **Cơ sở dữ liệu:** nhóm dùng SQLite vì gọn nhẹ, không cần cài máy chủ CSDL riêng, đủ cho quy mô bài tập lớn. Dữ liệu tách làm hai file SQLite: CSDL ứng dụng lưu tài khoản, bản sao trạng thái 4 ngăn và nhật ký; CSDL thiết bị lưu đơn hàng, mã đã băm, bộ đếm nhập sai và sự kiện. Cả hai đều là SQLite, chỉ khác cách truy cập: CSDL ứng dụng đi qua SQLAlchemy – một thư viện ORM của Python, cho phép thao tác bảng như đối tượng Python; CSDL thiết bị dùng câu lệnh SQL qua module `sqlite3`.
> - **Backend:** viết bằng Python FastAPI. Đăng nhập cấp token JWT hạn 1 ngày, phân quyền admin và shipper. API chia 4 nhóm: đăng nhập, ngăn tủ, gửi hàng, thiết bị và nhật ký. Backend nói chuyện với tủ qua MQTT bằng thư viện paho-mqtt.
> - **Web:** React 18 với TypeScript. Thư viện React Query tự làm mới dữ liệu định kỳ. Giao diện tiếng Việt, hiển thị theo vai trò. Ứng dụng di động chưa có, đang trong kế hoạch.
>
> Về **bảo mật dữ liệu**: mật khẩu được băm bằng PBKDF2 với 100.000 vòng; mã lấy hàng chỉ lưu dạng HMAC, tức là kể cả khi lộ CSDL cũng không đọc được mã gốc. Mã OTP được gửi qua email: hiện dùng Mailpit để thử nghiệm, khi chạy thật sẽ chuyển sang Gmail SMTP.

**Thuật ngữ:**
- *PBKDF2 100.000 vòng*: băm mật khẩu lặp lại nhiều lần để kẻ tấn công dò mật khẩu chậm đi rất nhiều.
- *HMAC-SHA256*: hàm băm có khóa bí mật. Khi người nhận nhập mã, server băm mã đó và so với bản đã lưu.
- *Mailpit*: máy chủ email giả lập chạy trên máy, "bắt" mọi email gửi đi để xem trên giao diện web mà không gửi ra Internet. Dùng để thử nghiệm.

---

## Slide 13 – Ý 6: Chi tiết các bảng trong CSDL (≈ 60 giây)

**Mục tiêu:** cho thấy dữ liệu được chia vào 2 file SQLite thế nào, mỗi bảng lưu gì; không đi vào từng cột.

**Lời nói:**
> - **CSDL ứng dụng (`smart_locker.db`, dùng SQLAlchemy):** phục vụ giao diện Web. Bảng `users` lưu tài khoản và vai trò admin/shipper, mật khẩu chỉ lưu dạng băm. `locker_slots` là bản sao trạng thái 4 ngăn để Web hiển thị. `device_registry` lưu thông tin tủ, `system_logs` là nhật ký thao tác.
> - **CSDL thiết bị (`device.sqlite3`, dùng SQL):** phục vụ phần nghiệp vụ gửi – lấy hàng. Bảng chính là `shipments`, mỗi dòng là một đơn hàng gắn với một ngăn, lưu mã OTP **dạng băm HMAC** chứ không lưu mã gốc. `recipients` lưu SĐT/email người nhận, `deliveries` là hàng đợi email OTP, `access_limits` đếm số lần nhập sai để khóa tạm, `device_events` ghi sự kiện tủ gửi lên để không xử lý trùng.
> - **Vòng đời đơn hàng:** pending (chờ shipper bỏ hàng) → ready (đã có hàng, đã gửi OTP) → reserved (người nhận nhập đúng OTP) → opening (đang lấy hàng) → completed (ngăn trống, xong).

**Nếu bị hỏi "sao tách 2 file?":**
> Phần ứng dụng cần ORM cho tiện truy vấn từ API; phần cấp mã và mở khóa cần giao dịch nguyên tử (`BEGIN IMMEDIATE`) và kiểm soát chặt từng câu SQL, nên tách riêng để dễ kiểm soát và sao lưu cùng file khóa bí mật.

---

## Slide 14 – Ý 7: Luồng dữ liệu đầu – cuối (≈ 75 giây)

**Mục tiêu:** chứng minh hệ thống đã chạy thông từ cảm biến tới giao diện, dù đang trên mô phỏng.

**Lời nói:**
> Hiện hệ thống đã chạy được từ đầu đến cuối trên mô phỏng Wokwi cho ESP32. Luồng dữ liệu gồm 5 bước:
> 1. **Cảm biến:** ESP32 đọc công tắc cửa và công tắc phát hiện hàng của 4 ngăn, bàn phím và LCD. Firmware chạy máy trạng thái cho từng ngăn, khóa được mở bằng xung 3 giây.
> 2. **MQTT:** khoảng 5 giây một lần, tủ gửi bản tin JSON trạng thái. Sự kiện và yêu cầu xác thực được gửi riêng ngay khi xảy ra.
> 3. **Backend:** nhận bản tin, cập nhật bản sao số của tủ, đối chiếu mã để cho phép hoặc từ chối mở khóa, sinh OTP và gửi email.
> 4. **CSDL:** hai SQLite lưu lại toàn bộ.
> 5. **Giao diện:** Web tự làm mới khoảng 3 giây một lần để hiển thị trạng thái.
>
> Ô màu xanh bên dưới là một vòng gửi – lấy hàng hoàn chỉnh. Vòng này đã chạy thành công ít nhất 2 lần, CSDL ghi nhận 2 đơn hoàn tất. Nhóm cũng nói rõ là **chưa chạy trên phần cứng thật**.

**Mẹo:** nếu có video quay màn hình Wokwi chạy một vòng gửi – lấy hàng, chiếu ở slide này sẽ thuyết phục hơn nhiều so với chỉ nói.

**Thuật ngữ:**
- *Máy trạng thái (state machine)*: mỗi ngăn luôn ở đúng một trạng thái (trống, đang gửi, có hàng, đang lấy, hết hạn, mở bởi quản trị, lỗi) và chỉ chuyển trạng thái khi có sự kiện hợp lệ. Cách này giúp firmware không bị rối khi nhiều việc xảy ra cùng lúc.

---

## Slide 15 – Ý 7: Khó khăn và việc dang dở (≈ 60 giây)

**Mục tiêu:** nói thẳng khó khăn. Thầy cô đánh giá cao việc nhóm hiểu rõ lỗi của mình.

**Lời nói:**
> Nhóm đang gặp 4 lỗi chính:
> 1. **Lệch đồng hồ mô phỏng:** Wokwi chạy chậm hơn thời gian thực, khoảng 0,66 lần, và dừng khi ẩn cửa sổ. Đồng hồ thiết bị lệch tới khoảng 6 phút. Khi backend không nhận được trạng thái trong 60 giây, nó từ chối gửi hàng với lỗi 409. Hiện nhóm đang bù độ lệch ở backend, nhưng chưa sửa được gốc rễ.
> 2. **Ngăn "mở bởi quản trị" bị kẹt:** nếu không mở rồi đóng cửa, sau 5 phút ngăn chuyển sang lỗi và không tự phục hồi.
> 3. **Bàn phím mô phỏng:** hai cột trái từng không bấm được do nối nhầm chân; lỗi này đã sửa.
> 4. **Broker cục bộ** thỉnh thoảng báo lỗi chờ xác nhận gói tin, chưa rõ nguyên nhân.
>
> Những phần chưa hoàn thiện gồm: chưa thử phần cứng thật, chưa có app di động, email mới chạy qua công cụ thử Mailpit, một API chưa yêu cầu đăng nhập, và cấu hình bảo mật hiện mới phù hợp cho môi trường phát triển.
>
> Bù lại, nhóm đã hoàn thành firmware máy trạng thái 7 trạng thái, MQTT hai chiều, backend với 2 CSDL và JWT, và giao diện Web cho shipper và admin.

---

## Slide 16 – Ý 8: Phân công công việc (≈ 45 giây)

**Lời nói:**
> Nhóm chia việc theo 4 lớp của hệ thống:
> - **Tuấn Minh:** phần cứng – khung, mạch và tủ vật lý.
> - **Thịnh:** firmware ESP32.
> - **Tuấn:** backend, cơ sở dữ liệu và gửi email.
> - **Tâm:** giao diện Web và Android, kiểm thử và demo.
>
> Đó là mảng phụ trách chính. Trên thực tế, cả nhóm cùng tham gia rà soát mã nguồn chéo, cùng sửa lỗi, kiểm thử tích hợp từ đầu đến cuối, và cùng thống nhất định dạng bản tin MQTT và API để các phần ghép được với nhau.
>
> Toàn bộ mã nguồn nằm trên GitHub tại địa chỉ trên slide.
>
> Ba vấn đề lớn nhất hiện tại là: chưa có phần cứng thật vì chi phí cao; đồng bộ thời gian giữa thiết bị và server; và độ ổn định, bảo mật của kênh MQTT.

---

## Slide 17 – Kế hoạch sắp tới (≈ 60 giây)

**Mục tiêu:** cho thấy nhóm biết hệ thống còn thiếu gì so với tủ thực tế và có lộ trình rõ ràng.

**Lời nói:**
> Kế hoạch sắp tới chia theo 4 mảng:
> - **Phần cứng:** lắp tủ thật và chạy thử 7 ngày, chuyển từ breadboard sang mạch hàn, đo dòng để kiểm chứng ắc quy, thêm chìa khóa cơ để bảo trì khi mất điện.
> - **Firmware và bảo mật:** bật xác thực, phân quyền topic và TLS cho MQTT; dùng Last Will để biết thiết bị online/offline; thêm watchdog và cập nhật firmware từ xa; chế độ offline để tủ vẫn mở được khi mất mạng; cảnh báo khi cửa bị mở mà không có lệnh.
> - **Backend:** gửi OTP thật qua Gmail API hoặc Telegram bot; phân ngăn theo cỡ S/M/L; quy trình xử lý hàng quá hạn; đẩy dữ liệu tức thời thay cho hỏi vòng; chuyển sang PostgreSQL và đóng gói Docker.
> - **Android:** viết bằng Kotlin và Jetpack Compose, dùng chung API với Web, nhận thông báo đẩy qua Firebase, shipper quét QR mã đơn.
>
> Lộ trình chia 3 giai đoạn: trước buổi demo làm phần cứng và sửa lỗi; sau đó hoàn thiện app Android và các tính năng nghiệp vụ; cuối cùng là các hướng phát triển xa hơn như chế độ offline và triển khai lên cloud.

---

## Slide 18 – Cảm ơn (≈ 10 giây)

> Phần trình bày của nhóm T3M đến đây là hết. Cảm ơn thầy và các bạn đã lắng nghe. Nhóm rất mong nhận được câu hỏi và góp ý.

---

## Câu hỏi dễ gặp và gợi ý trả lời

**1. Mất mạng hoặc server tắt thì người nhận có lấy được hàng không?**
Hiện tại là **không**, vì tủ hỏi server mỗi lần mở để đảm bảo mã được kiểm tra tập trung. Đây là hạn chế đã biết; trong kế hoạch có chế độ offline: tủ lưu sẵn bản băm mã của các đơn đang chờ để tự kiểm tra, rồi đồng bộ nhật ký khi có mạng lại.

**2. Người khác cùng mạng có gửi lệnh mở tủ qua MQTT được không?**
Với cấu hình phát triển hiện tại thì có thể, vì broker chưa bật xác thực. Nhóm đã đưa vào kế hoạch: mỗi thiết bị có tài khoản riêng, giới hạn quyền theo topic, mã hóa TLS, và lệnh mở kèm mã dùng một lần có thời hạn để không phát lại được.

**3. Vì sao không dùng HTTP cho đơn giản?**
Vì tủ cần nhận lệnh ngay. Với HTTP, tủ phải hỏi server liên tục; với MQTT, server đẩy lệnh xuống qua kết nối luôn mở (xem slide 11).

**4. Mã 6 số có bị dò ra không?**
Mỗi 120 giây chỉ thử được 3 mã; thử hết 1 triệu mã mất khoảng 1,27 năm, trong khi mã chỉ có hiệu lực 24 giờ.

**5. Hai đơn trùng mã thì sao?**
Khi sinh mã, hệ thống kiểm tra mã không trùng với đơn đang chờ khác trên cùng tủ (NFR4), vì người nhận chỉ nhập mã mà không chọn ngăn.

**6. Người nhận không lấy hàng sau 24 giờ thì sao?**
Mã hết hạn, người nhận liên hệ admin để mở khẩn cấp. Kế hoạch sắp tới: nhắc trước khi hết hạn, cho gia hạn, và quy trình trả hàng về shipper.

**7. Cảm biến hồng ngoại có nhận ra phong bì mỏng không?**
Có thể bỏ sót phong bì mỏng hoặc hàng màu tối. Nhóm sẽ đặt lại vị trí cảm biến để quét đáy ngăn, hoặc thêm cảm biến khối lượng (loadcell).

**8. Mất điện thì sao?**
Module UPS và ắc quy tự cấp nguồn, ESP32 không bị khởi động lại. Tuy vậy router và server cũng phải có điện thì tủ mới mở được ngăn, nên chúng cũng cần nguồn dự phòng.

**9. Vì sao chưa làm phần cứng thật?**
Chi phí tủ 4 ngăn khoảng 2,26 triệu, trong đó khung tủ và khóa chiếm phần lớn. Nhóm ưu tiên hoàn thiện phần mềm trên mô phỏng trước; hệ thống đã chạy thông từ đầu đến cuối trên Wokwi.

**10. Vì sao dùng SQLite mà không dùng MySQL/PostgreSQL?**
Quy mô bài tập lớn chỉ có một tủ và một server, SQLite gọn và không cần cài đặt. Khi mở rộng nhiều tủ, nhóm sẽ chuyển sang PostgreSQL.

**11. Vì sao có 2 cơ sở dữ liệu?**
Tách dữ liệu nghiệp vụ của ứng dụng với dữ liệu phát sinh từ thiết bị. Nhóm nhận thấy cách này có rủi ro dữ liệu không khớp, nên dự định gộp lại.

**12. Lệch đồng hồ ảnh hưởng thế nào?**
Backend dựa vào dấu thời gian để biết thiết bị còn hoạt động; đồng hồ lệch khiến backend tưởng thiết bị đã offline và từ chối gửi hàng (lỗi 409). Hiện đang bù độ lệch ở backend; hướng sửa triệt để là dùng Last Will của MQTT để biết trạng thái online/offline thay cho so dấu thời gian.

---

## Mẹo khi thuyết trình

- **Không đọc nguyên văn slide.** Slide là gợi ý, người nói diễn giải bằng lời của mình.
- **Nói số cụ thể:** 7 FR / 5 NFR, 1,5 giây, 3 lần sai – 120 giây, 2,26 triệu, 2 đơn hoàn tất.
- **Chuyển người nói gọn gàng:** người trước giới thiệu người sau ("Tiếp theo, bạn Thịnh sẽ trình bày phần yêu cầu hệ thống").
- **Chủ động nói hạn chế** ở slide 15 và 17 trước khi bị hỏi.
- **Tập trước có bấm giờ** để cả bài nằm trong 12–15 phút.
