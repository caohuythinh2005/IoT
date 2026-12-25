# Báo cáo và slide – Hệ thống tủ đồ thông minh (Nhóm T3M)

| File | Nội dung |
|---|---|
| `report-final.tex` / `.pdf` | **Báo cáo cuối kỳ** |
| `slide-final.tex` / `.pdf` | **Slide cuối kỳ** (19 slide) |
| `main.tex` / `.pdf` | Slide giữa kỳ, giữ nguyên để đối chiếu |

Biên dịch bản cuối kỳ (chạy 3 lần để cập nhật mục lục):

```bash
pdflatex slide-final.tex
lualatex report-final.tex
```

- **Ảnh tủ thật:** đặt ảnh tại `assets/tu-that.jpg` rồi biên dịch lại, ảnh tự hiện ở phần phần cứng.
- **Học phần, mã lớp, giảng viên, hệ:** khai báo trong `report/course_info.tex` (báo cáo) và đầu file `slide-final.tex` (slide).
- Nội dung báo cáo nằm trong `report/chapters/`, mỗi chương một file; cần LuaLaTeX và font TeX Gyre.
- Hai bản dùng chung sơ đồ `figures/*-final.tex` và kiểu vẽ `config/diagram-styles.tex`.
- Số liệu thử nghiệm lấy từ bảng `shipment_history` và `system_logs` ngày 25/12/2026, riêng đợt thử 8 giờ, 28/30 lượt do nhóm đếm bằng tay.

# Slide giữa kỳ

Slide Beamer dựng từ template LaTeX ở thư mục cha, trả lời đủ 8 ý trong `checklist.docx` (16 slide).

| Slide | Nội dung | Ý checklist |
|---|---|---|
| 1–2 | Trang tiêu đề, mục lục | – |
| 3 | Tên đề tài, nhóm, thành viên | Ý 1 |
| 4 | Vấn đề thực tế, đối tượng người dùng | Ý 2 |
| 5–6 | 7 yêu cầu chức năng, 5 yêu cầu phi chức năng | Ý 3 |
| 7 | Sơ đồ kiến trúc 4 lớp + giao thức từng chặng | Ý 4 |
| 8–9 | Linh kiện 4 ngăn (2.257.900đ); demo 1 ngăn (1.140.100đ), lợi ích | Ý 5 |
| 10–11 | Wi-Fi vs BLE vs LoRaWAN; CSDL, Backend, Web | Ý 6 |
| 12–13 | Luồng dữ liệu đầu–cuối, khó khăn | Ý 7 |
| 14 | Phân công, repository, vấn đề lớn nhất | Ý 8 |
| 15 | Kế hoạch sắp tới & hướng phát triển (phần cứng, bảo mật, backend, Android) | – |
| 16 | Cảm ơn / Hỏi đáp | – |

## Biên dịch

```bash
pdflatex main.tex
pdflatex main.tex   # lần 2 để cập nhật mục lục
```

Dùng pdfLaTeX + gói `vntex` (T5) cho tiếng Việt. Trên Overleaf: upload cả thư mục, chọn compiler pdfLaTeX.

## Cấu trúc

- `main.tex` – file chính
- `config/` – preamble (đã chỉnh cho tiếng Việt), cài đặt khung slide của template
- `slides/` – mỗi file ứng với một ý trong checklist
- `assets/` – ảnh nền tiêu đề, sơ đồ kiến trúc 4 lớp (trích từ checklist.docx)
