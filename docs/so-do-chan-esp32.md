# Sơ đồ chân ESP32: tủ đồ thông minh 1 ngăn

Tài liệu bàn giao về phần cứng và đấu dây, cập nhật ngày 24/12/2026.

Nguồn sự thật cho số chân là `firmware/config/esp32/Kconfig.projbuild` trên nhánh `origin/chore/restructure`, commit `87620bf`. Nhánh này **chưa merge vào `main`**; `main` vẫn dùng sơ đồ chân cũ (xem mục 9).

---

## 1. Bối cảnh

- **Board:** ESP32 DevKit V1, 30 chân, module ESP32-WROOM-32. GPIO16 và GPIO17 chỉ dùng được với WROOM; module WROVER dùng hai chân này cho PSRAM.
- **Firmware:** ESP-IDF 5.3.1, C11, nằm trong `firmware/`. Số chân cấu hình qua Kconfig, menu *Smart Locker*.
- **Số ngăn:** tủ thật có **1 ngăn**, nhưng firmware khai báo `#define LOCKER_COUNT 4` trong `firmware/include/locker/types.h`. Phần cứng xử lý chênh lệch này bằng cách nối cứng ngõ vào của ngăn 2–4 (mục 6).
- **Linh kiện thực tế:**
  - LCD 2004 I2C, mạch PCF8574, địa chỉ 0x27.
  - Bàn phím màng 4×4.
  - IC 74HC165, loại cắm DIP-16.
  - Công tắc từ MC-38: thông mạch khi hai nửa áp sát (cửa đóng).
  - Cảm biến hồng ngoại FC-51: chân OUT xuống mức **thấp** khi thấy vật. Cấp nguồn 3,3 V.
  - Khóa chốt 12 V, 0,6 A, đóng ngắt qua module MOSFET cách ly quang, có diode 1N4007 bắt song song cuộn khóa.
  - LED WS2812, 1 bóng.
  - Còi thụ động (passive).
  - Mạch chuyển mức BSS138, 4 kênh.
  - Mạch hạ áp LM2596, 12 V xuống 5 V.
  - Adapter 12 V, từ 2 A trở lên.
  - **Không dùng UPS hay ắc quy.**
- **Khác với `docs/interfaces/hardware-interface.md`:** tài liệu đó ghi cảm biến E18-D80NK và có UPS cùng ắc quy 12 V. Thực tế nhóm dùng FC-51 chạy 3,3 V, nối thẳng vào 74HC165 không qua mạch chuyển mức, và không có UPS.

## 2. Trạng thái lắp ráp

| Phần | Trạng thái |
|---|---|
| LCD (D21, D22) | Đã cắm. Chưa xác nhận có đi qua mạch chuyển mức hay không. |
| Bàn phím (8 chân) | Đã cắm theo chân mới. |
| Cảm biến: 74HC165, MC-38, FC-51 | Đang làm, theo cách nối ở mục 6. |
| Khóa, LED, còi, nguồn 12 V | Chưa cắm. |

## 3. Bảng chân ESP32

| GPIO | Nhãn trên board | Kconfig | Chức năng | Nối tới | Trạng thái |
|---|---|---|---|---|---|
| 21 | D21 | `LOCKER_LCD_SDA` | I2C SDA | Chuyển mức LV1 → HV1 → LCD SDA | Đã cắm |
| 22 | D22 | `LOCKER_LCD_SCL` | I2C SCL | Chuyển mức LV2 → HV2 → LCD SCL | Đã cắm |
| 13 | D13 | `LOCKER_ROW_1` | Bàn phím hàng 1 | Bàn phím chân 1 | Đã cắm |
| 14 | D14 | `LOCKER_ROW_2` | Bàn phím hàng 2 | Bàn phím chân 2 | Đã cắm |
| 27 | D27 | `LOCKER_ROW_3` | Bàn phím hàng 3 | Bàn phím chân 3 | Đã cắm |
| 26 | D26 | `LOCKER_ROW_4` | Bàn phím hàng 4 | Bàn phím chân 4 | Đã cắm |
| 25 | D25 | `LOCKER_COL_1` | Bàn phím cột 1 | Bàn phím chân 5 | Đã cắm |
| 33 | D33 | `LOCKER_COL_2` | Bàn phím cột 2 | Bàn phím chân 6 | Đã cắm |
| 32 | D32 | `LOCKER_COL_3` | Bàn phím cột 3 | Bàn phím chân 7 | Đã cắm |
| 23 | D23 | `LOCKER_COL_4` | Bàn phím cột 4 | Bàn phím chân 8 | Đã cắm |
| 16 | RX2 | `LOCKER_SENSOR_LOAD` | 74HC165 SH/LD | IC chân 1 | Đang làm |
| 17 | TX2 | `LOCKER_SENSOR_CLOCK` | 74HC165 CLK | IC chân 2 | Đang làm |
| 34 | D34 | `LOCKER_SENSOR_DATA` | 74HC165 dữ liệu (chân chỉ nhập) | IC **chân 7 (QH̅)**, không phải chân 9 | Đang làm |
| 4 | D4 | `LOCKER_LOCK_1` | Khóa ngăn 1, mức cao là mở | Chân PWM/TRIG của module MOSFET | Chưa |
| 2 | D2 | `LOCKER_STATUS_LED` | WS2812 (RMT) | Điện trở 330 Ω → DIN của LED | Chưa |
| 15 | D15 | `LOCKER_BUZZER` | Còi (LEDC PWM) | Chân I/O của còi thụ động | Chưa |
| — | VIN | — | Nguồn vào 5 V | LM2596 OUT+ | Chưa |
| — | 3V3 | — | Nguồn ra 3,3 V | Ray 3,3 V trên breadboard | Đang làm |
| — | GND | — | Mát chung | Ray GND trên breadboard | Đang làm |
| 5, 18, 19 | D5, D18, D19 | `LOCKER_LOCK_2..4` | Khóa ngăn 2–4 | **Để trống** (ngăn không có thật) | — |

`LOCKER_LCD_ADDRESS` mặc định là 39 (0x27). Nếu LCD ở địa chỉ 0x3F, đặt `CONFIG_LOCKER_LCD_ADDRESS=63`.

## 4. Thứ tự chân trên board

Nhìn từ trên xuống, ăng-ten ở trên, cổng USB ở dưới, đánh số từ trên xuống:

| # | Cột trái | Cột phải |
|---|---|---|
| 1 | EN | D23 (bàn phím C4) |
| 2 | VP (GPIO36) | D22 (LCD SCL) |
| 3 | VN (GPIO39) | TX0 |
| 4 | D34 (74HC165 dữ liệu) | RX0 |
| 5 | D35 | D21 (LCD SDA) |
| 6 | D32 (bàn phím C3) | D19 (khóa 4, để trống) |
| 7 | D33 (bàn phím C2) | D18 (khóa 3, để trống) |
| 8 | D25 (bàn phím C1) | D5 (khóa 2, để trống) |
| 9 | D26 (bàn phím R4) | TX2 = GPIO17 (74HC165 CLK) |
| 10 | D27 (bàn phím R3) | RX2 = GPIO16 (74HC165 SH/LD) |
| 11 | D14 (bàn phím R2) | D4 (khóa 1) |
| 12 | D12 | D2 (LED) |
| 13 | D13 (bàn phím R1) | D15 (còi) |
| 14 | GND | GND |
| 15 | VIN | 3V3 |

## 5. Nguồn

```
Adapter 12 V ≥ 2 A → jack DC cái (loại cọc vít)
   ├── LM2596 IN → OUT 5,0–5,1 V → ESP32 VIN, LCD VCC, WS2812 5V, chuyển mức HV
   └── Module MOSFET VIN+/VIN− → OUT+/OUT− → khóa 12 V (có 1N4007 song song, vạch về +)
ESP32 3V3 → ray 3,3 V: 74HC165 VCC, FC-51 VCC, MC-38, còi, chuyển mức LV
Mọi GND nối chung.
```

- Chỉnh LM2596 về 5,0 V bằng đồng hồ **trước khi** nối vào ESP32.
- 12 V không bao giờ đưa lên breadboard.
- Chân GPIO của ESP32 không chịu được 5 V. Vì vậy 74HC165 và FC-51 phải chạy 3,3 V, và LCD nên đi qua mạch chuyển mức.

## 6. Cảm biến qua 74HC165 (cách nối không cần transistor)

### Cách firmware đọc

Hàm `raw_sensors()` và `read_sensor()` trong `firmware/src/platform/esp32/board.c`:

- Kéo SH/LD (GPIO16) xuống thấp khoảng 2 µs rồi đưa lên lại, để IC chốt 8 ngõ vào.
- Đọc 8 bit từ DATA (GPIO34). Bit đọc **đầu tiên** gán vào **bit 7**. Mỗi bit kèm một xung CLK (GPIO17).
- Kết quả: bit 7 là ngõ H, …, bit 0 là ngõ A.
- Với ngăn `i`: `door_closed = !bit[2i]` và `parcel_present = bit[2i+1]`. Chống dội 40 ms (`CONFIG_LOCKER_DEBOUNCE_MS`).

### Đảo tín hiệu bằng chân 7

DATA nối vào **chân 7 (QH̅, ngõ ra đảo)** thay vì chân 9 (QH). Khi đó firmware nhận `bit = NOT(ngõ vào)`, nên:

- `door_closed = A`: chân A ở mức cao nghĩa là cửa đóng.
- `parcel_present = NOT B`: chân B ở mức thấp nghĩa là có hàng, khớp với FC-51.

Nhờ vậy không cần transistor đảo, cũng không phải sửa code.

### Ngõ vào

| Ngõ | Chân IC | Bit | Ý nghĩa với firmware | Nối | Kết quả |
|---|---|---|---|---|---|
| A | 11 | 0 | Cửa ngăn 1 | MC-38 nối giữa A và 3,3 V; điện trở 10 kΩ từ A xuống GND | Cửa đóng: cao. Cửa mở hoặc đứt dây: thấp, tức báo mở (an toàn khi hỏng). |
| B | 12 | 1 | Hàng ngăn 1 | FC-51 OUT, cắm thẳng (FC-51 có sẵn điện trở kéo lên) | Có hàng: thấp. |
| C | 13 | 2 | Cửa ngăn 2 | GND | Luôn báo cửa mở: ngăn chuyển FAULT, không bao giờ được giao hàng. |
| D | 14 | 3 | Hàng ngăn 2 | 3,3 V | Không có hàng. |
| E | 3 | 4 | Cửa ngăn 3 | GND | Như C. |
| F | 4 | 5 | Hàng ngăn 3 | 3,3 V | Như D. |
| G | 5 | 6 | Cửa ngăn 4 | GND | Như C. |
| H | 6 | 7 | Hàng ngăn 4 | 3,3 V | Như D. |

Các chân điều khiển: 16 (VCC) lên 3,3 V; 8 (GND), 15 (CLK INH) và 10 (SER) xuống GND; 1 (SH/LD) lên GPIO16; 2 (CLK) lên GPIO17; 7 (QH̅) lên GPIO34; 9 (QH) để trống.

### Bố trí trên breadboard đang dùng

IC cắm vắt ngang rãnh giữa, vết khuyết chữ U quay sang trái, chiếm cột 10–17. Hàng chân trên ở hàng e, hàng chân dưới ở hàng f.

| Cột | Nửa trên (a–e): chân IC → nối | Nửa dưới (f–j): chân IC → nối |
|---|---|---|
| 10 | 16 VCC → 3,3 V | 1 SH/LD → GPIO16 (RX2) |
| 11 | 15 CLK INH → GND | 2 CLK → GPIO17 (TX2) |
| 12 | 14 D → 3,3 V | 3 E → GND |
| 13 | 13 C → GND | 4 F → 3,3 V |
| 14 | 12 B → FC-51 OUT | 5 G → GND |
| 15 | 11 A → MC-38 dây 1 và 10 kΩ xuống GND | 6 H → 3,3 V |
| 16 | 10 SER → GND | 7 QH̅ → GPIO34 (D34) |
| 17 | 9 QH → để trống | 8 GND → GND |

Dây 2 của MC-38 nối vào 3,3 V. Nếu quấn dây 1 của MC-38 vào chân điện trở thì phải quấn vào chân cắm ở cột 15, không phải chân cắm ở GND, nếu không sẽ chập nguồn mỗi khi đóng cửa.

### Đo thử bằng đồng hồ (que đen chạm GND)

| Đo ở | Điều kiện | Giá trị đúng |
|---|---|---|
| Cột 10, nửa trên | Có điện | ≈ 3,3 V |
| Cột 15 | Nam châm áp sát | ≈ 3,3 V |
| Cột 15 | Nam châm ra xa | ≈ 0 V |
| Cột 14 | Có vật trước FC-51 | ≈ 0 V |
| Cột 14 | Không có vật | ≈ 3,3 V |

## 7. Ngoại vi khác

- **LCD:** driver PCF8574 chế độ 4 bit, I2C 100 kHz, firmware bật điện trở kéo lên nội của ESP32. Điện trở kéo lên trên mạch LCD nối lên 5 V, nên nối thẳng không qua chuyển mức sẽ đưa 5 V vào GPIO21 và GPIO22.
- **Bàn phím:**
  - Firmware kéo từng hàng xuống thấp, mỗi lần một hàng; các cột là ngõ vào có điện trở kéo lên nội.
  - Bảng phím: `"123A456B789C*0#D"`.
  - Chân 1–8 của bàn phím đếm từ trái sang khi nhìn mặt phím, cáp quay xuống: R1, R2, R3, R4, C1, C2, C3, C4.
  - Phím: `*` xóa, `#` xác nhận. Ở chế độ demo (`CONFIG_LOCKER_DEMO_MODE`): A là gửi hàng, B là ngăn kế tiếp, C và D là mở và đặt lại dịch vụ.
- **Khóa:**
  - GPIO4 mức cao là mở, kéo dài `CONFIG_LOCKER_LOCK_MS` = 3000 ms, có timer cắt độc lập.
  - Mỗi lúc chỉ một khóa có điện.
  - Module MOSFET: chân tín hiệu PWM/TRIG nối GPIO4, GND tín hiệu nối GND chung.
- **LED WS2812:**
  - Điều khiển qua RMT với `clk_div` 2. Firmware gửi `LOCKER_COUNT` = 4 điểm ảnh; chỉ điểm ảnh đầu tiên (ngăn 1) có LED thật.
  - Màu: xanh lá là trống, xanh dương là có hàng, đỏ là lỗi.
  - Nếu LED nhận tín hiệu 3,3 V không ổn định, đưa DIN qua kênh 3 của mạch chuyển mức.
- **Còi:** LEDC 2 kHz, độ phân giải 8 bit, duty tối đa 50 %. Phải là còi **thụ động**. Firmware có chỉnh âm lượng. Còi hú khi nhập sai quá `CONFIG_LOCKER_MAX_ATTEMPTS` lần.

## 8. Chân không nên dùng và chân còn trống

- **Không dùng:**
  - EN: nút reset.
  - TX0, RX0: UART0, dùng để nạp code và nhập cấu hình qua `tools/provision.py`.
  - GPIO12: chân strapping, kéo lên lúc khởi động thì ESP32 không chạy được.
- **Chú ý:** GPIO2 và GPIO15 cũng là chân strapping. Kiểm tra ESP32 khởi động bình thường khi đã cắm LED và còi.
- **Còn trống:**
  - D35, VP (GPIO36), VN (GPIO39): chỉ nhập, không có điện trở kéo lên nội.
  - D5, D18, D19: đang dành cho khóa 2–4; tủ 1 ngăn thì dùng được nếu đổi Kconfig.

## 9. Lưu ý khi sửa code hoặc đấu dây

- **`main` còn chân cũ:** khóa 4, 5, 23, 27; hàng 13, 14, 18, 19; cột 16, 17, 25, 26; cảm biến 32, 33, 34. Phải build từ `chore/restructure`, hoặc đợi merge. Nạp nhầm bản cũ thì bàn phím và cảm biến không chạy.
- **Đổi một chân phải sửa đồng bộ ba chỗ:** `firmware/config/esp32/Kconfig.projbuild`, `docs/interfaces/hardware-interface.md` và `simulation/wokwi/diagram.json`. Commit `87620bf` đã sửa cả ba.
- **Firmware chuyển ngăn sang FAULT khi:**
  - ngăn đang EMPTY mà cửa mở, hoặc mà có hàng;
  - ngăn đang OCCUPIED hoặc EXPIRED mà cửa mở, hoặc mà mất hàng;
  - thao tác quá `CONFIG_LOCKER_ACTION_MS`.

  Vì vậy khi chạy thử, phải đi đúng quy trình gửi và lấy hàng. Đặt lại ngăn bằng trang quản trị, hoặc phím D ở chế độ demo, khi cửa đóng và ngăn trống. Logic nằm trong `firmware/src/locker/controller.c`.
- Đảo sang dùng chân 9 thay vì chân 7 sẽ làm ngược toàn bộ tín hiệu cảm biến.

## 10. Việc có thể làm tiếp (đề xuất, chưa thực hiện)

1. **Đổi `LOCKER_COUNT` từ 4 xuống 1**, để bỏ ba ngăn giả đang báo FAULT. Trước khi đổi, kiểm tra backend: `total_slots` mặc định là 4 và cách server dựng bố cục tủ.
2. **Đọc thẳng hai cảm biến bằng hai GPIO**, bỏ IC 74HC165. Tủ 1 ngăn chỉ cần 2 chân thay vì 3.
3. **Thêm tùy chọn Kconfig cho chiều tín hiệu cảm biến** (mức cao hay mức thấp là có hàng), để không phụ thuộc mẹo dùng chân QH̅ và giữ bản mô phỏng Wokwi chạy đúng.

Nếu làm việc 2 hoặc 3 thì phải đổi lại cách nối ở mục 6.
