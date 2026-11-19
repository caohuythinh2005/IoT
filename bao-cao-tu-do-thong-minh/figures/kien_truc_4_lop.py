"""Sơ đồ kiến trúc 4 lớp (slide 7). Chạy: python figures/kien_truc_4_lop.py"""
from pathlib import Path

from figstyle import (
    GRAY, GREEN_DARK, PALETTE, apply_publication_style, arrow, caption, create_canvas,
    finalize_figure, icon_bolt, icon_buzzer, icon_chip, icon_cloud, icon_database,
    icon_dip, icon_door_sensor, icon_envelope, icon_ir_sensor, icon_keypad, icon_lcd,
    icon_led, icon_monitor, icon_padlock, icon_phone, icon_router, icon_server,
    layer_box, line, text,
)

W, H = 140, 66
C1, C2, C3, C4 = PALETTE["blue_main"], PALETTE["teal"], GREEN_DARK, PALETTE["violet"]
MQTT = PALETTE["red_strong"]


def elabel(ax, x, y, s, color=GRAY["g2"], size=4.6, weight="bold", ha="center"):
    text(ax, x, y, s, size=size, color=color, weight=weight, ha=ha, bg="white", z=9)


def main():
    apply_publication_style()
    fig, ax = create_canvas(W, H)

    # ---------------- layer frames ----------------
    layer_box(ax, 1, 1, 54, 64, C1, "#F3F7FC", "1 · THIẾT BỊ (tủ 4 ngăn)")
    layer_box(ax, 57, 1, 22, 64, C2, "#F1F8F9", "2 · GATEWAY")
    layer_box(ax, 81, 30, 58, 35, C3, "#F3FAF3", "3 · SERVER (laptop / cloud)")
    layer_box(ax, 81, 1, 58, 26, C4, "#FAF4F9", "4 · ỨNG DỤNG")

    # ---------------- layer 1: device ----------------
    icon_door_sensor(ax, 8.5, 53.5, 8)
    caption(ax, 8.5, 48.6, "Cảm biến từ", "cửa ×4", size=5.3)
    icon_ir_sensor(ax, 21.5, 53.5, 9)
    caption(ax, 21.5, 48.6, "Hồng ngoại", "E18-D80NK ×4", size=5.3)
    icon_keypad(ax, 35, 53.8, 8)
    caption(ax, 35, 48.6, "Bàn phím", "ma trận 4×4", size=5.3)

    icon_dip(ax, 15, 37.5, 10, 4, "74HC165")
    arrow(ax, (8.5, 44.6), (13.0, 39.9), color=C1)
    arrow(ax, (21.5, 44.6), (17.0, 39.9), color=C1)

    icon_chip(ax, 30, 28.5, 14)
    arrow(ax, (20.4, 36.2), (23.4, 32.6), color=C1)
    elabel(ax, 18.2, 32.6, "GPIO\n(dịch bit)", color=C1, size=4.2)
    arrow(ax, (35, 44.6), (33.0, 36.3), color=C1)
    elabel(ax, 28.6, 40.8, "GPIO\nquét phím", color=C1, size=4.2)

    # output bus
    line(ax, [30, 30], [21.0, 19.2], color=C1)
    line(ax, [8, 46], [19.2, 19.2], color=C1)
    outs = [
        (8, icon_padlock, 7.5, "GPIO", "Khóa 12 V ×4", "MOSFET + LY-03"),
        (20.5, icon_lcd, 8.5, "I²C", "LCD 20×4", "PCF8574"),
        (33, icon_buzzer, 7, "GPIO", "Buzzer", "báo hiệu"),
        (46, icon_led, 8, "RMT", "LED WS2812", "trạng thái"),
    ]
    for x, fn, s, proto, t, sub in outs:
        arrow(ax, (x, 19.2), (x, 15.6), color=C1)
        elabel(ax, x + 0.2, 17.4, proto, color=C1, size=4.0)
        fn(ax, x, 11.8, s)
        caption(ax, x, 7.3, t, sub, size=5.2, sub_size=4.4)

    # ---------------- layer 2: gateway + power ----------------
    icon_router(ax, 68, 31, 12)
    caption(ax, 68, 27.2, "Router Wi-Fi / AP", "LAN ↔ Internet", size=5.2)
    arrow(ax, (37.6, 31), (61.6, 31), color=C2, lw=0.9, style="<|-|>")
    elabel(ax, 47.6, 33.2, "Wi-Fi 2,4 GHz", color=C2, size=4.8)
    elabel(ax, 47.6, 29.0, "IEEE 802.11 b/g/n", color=C2, size=4.2, weight="normal")

    icon_bolt(ax, 68, 15.5, 6.5)
    caption(ax, 68, 11.2, "Nguồn cấp", "Adapter 12 V\n→ UPS + ắc quy\n→ LM2596 → 5 V", size=5.0,
            sub_size=4.2)
    arrow(ax, (64.6, 15.5), (55.6, 15.5), color=C2, ls=(0, (2, 1.2)))

    # ---------------- layer 3: server ----------------
    icon_cloud(ax, 92, 46.5, 17)
    caption(ax, 92, 40.0, "Broker MQTT", "Mosquitto :1883", size=5.2)
    icon_server(ax, 112, 45.5, 8, 13)
    caption(ax, 112, 58.4, "Backend FastAPI", "Python · REST · JWT · OTP", size=5.2)
    icon_database(ax, 130.5, 52.5, 8)
    caption(ax, 130.5, 47.5, "SQLite ×2", "ứng dụng · thiết bị", size=5.0, sub_size=4.2)
    icon_envelope(ax, 130.5, 38.4, 7.5)
    caption(ax, 130.5, 35.2, "Gmail SMTP", "Mailpit (dev)", size=5.0, sub_size=4.2)

    arrow(ax, (74.4, 31.8), (83.6, 42.6), color=C2, lw=0.9, style="<|-|>")
    elabel(ax, 78.6, 37.6, "TCP/IP", color=C2, size=4.6)
    arrow(ax, (100.8, 46), (107.6, 46), color=C3, lw=0.9, style="<|-|>")
    elabel(ax, 104.2, 48.2, "paho-\nmqtt", color=C3, size=4.0)
    arrow(ax, (116.4, 49), (125.6, 52), color=C3, lw=0.9, style="<|-|>")
    elabel(ax, 120.4, 53.2, "SQLAlchemy", color=C3, size=4.0)
    arrow(ax, (116.4, 42), (126.2, 39.2), color=C3, lw=0.9)
    elabel(ax, 120.6, 39.4, "SMTP", color=C3, size=4.0)

    # MQTT end-to-end (application layer over TCP/IP)
    arrow(ax, (37.8, 34.6), (85.2, 52.4), color=MQTT, lw=1.1, style="<|-|>", ls=(0, (3.5, 1.8)),
          rad=-0.3, ms=6)
    text(ax, 60.5, 58.3, "MQTT pub/sub · JSON schema v4", size=5.0, color=MQTT, weight="bold",
         bg="white", z=10)
    text(ax, 60.5, 55.6, "đầu–cuối ESP32 ↔ broker, router chỉ chuyển tiếp", size=4.2, color=MQTT,
         bg="white", z=10)

    # ---------------- layer 4: applications ----------------
    bus = 21.4
    line(ax, [112, 112], [38.8, bus], color=C4, lw=0.9)
    arrow(ax, (112, 34), (112, 38.9), color=C4, lw=0.9)
    line(ax, [89, 117], [bus, bus], color=C4, lw=0.9)
    elabel(ax, 112, 28.5, "HTTPS REST + JWT", color=C4, size=4.8)
    apps = [
        (89, lambda: icon_monitor(ax, 89, 13.2, 10, "form"), "Web Shipper", "React + TS"),
        (103, lambda: icon_monitor(ax, 103, 13.2, 10, "chart"), "Admin Dashboard", "React + TS"),
        (117, lambda: icon_phone(ax, 117, 13.8, 9, ls=(0, (2, 1)), ec=GRAY["g1"]), "App Android",
         "(dự kiến)"),
    ]
    for x, draw, t, sub in apps:
        arrow(ax, (x, bus), (x, 18.8), color=C4, lw=0.9)
        draw()
        caption(ax, x, 7.0, t, sub, size=5.0, sub_size=4.4)
    icon_envelope(ax, 131, 13.8, 8.5, notify=True)
    caption(ax, 131, 7.0, "Email người nhận", "OTP · cảnh báo", size=5.0, sub_size=4.4)
    # SMTP server -> recipient inbox (elbow on the right edge)
    line(ax, [134.4, 137.4, 137.4], [38.4, 38.4, 13.8], color=C3, lw=0.9)
    arrow(ax, (137.4, 13.8), (135.4, 13.8), color=C3, lw=0.9)

    out = Path(__file__).resolve().parent / "kien-truc-4-lop"
    for p in finalize_figure(fig, out):
        print(p)


if __name__ == "__main__":
    main()
