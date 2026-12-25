"""Sơ đồ hoạt động gửi -- lấy hàng (Shipper, Server, Tủ, Người nhận).
Chạy: python figures/so_do_hoat_dong.py"""
from pathlib import Path

from figstyle import (
    GRAY, GREEN_DARK, PALETTE, apply_publication_style, arrow, badge, caption, create_canvas,
    finalize_figure, icon_cloud, icon_locker, icon_parcel, icon_person, icon_server, line, rbox,
    text,
)

W, H = 140, 66
X = {"ship": 17, "srv": 55, "tu": 93, "me": 126}
CH = {  # kênh truyền -> màu
    "https": PALETTE["violet"],
    "mqtt": PALETTE["blue_main"],
    "smtp": PALETTE["teal"],
    "phys": GRAY["g1"],
}


def msg(ax, n, y, a, b, label, ch, dashed=False):
    c = CH[ch]
    x0, x1 = X[a], X[b]
    d = 1 if x1 > x0 else -1
    arrow(ax, (x0 + d * 1.3, y), (x1 - d * 0.7, y), color=c, lw=0.9,
          ls=(0, (2.4, 1.4)) if dashed else "-", ms=5.5, z=4)
    badge(ax, x0 + d * 1.3, y, n, c, r=1.2, size=4.4)
    text(ax, (x0 + x1) / 2 + d * 0.8, y + 1.45, label, size=4.9, color=GRAY["g3"], bg="white", z=6)


def note(ax, x, y, w, h, lines, color, x_link=None, y_link=None):
    rbox(ax, x, y, w, h, r=0.8, fc="white", ec=color, lw=0.6, z=5)
    rbox(ax, x, y, 1.0, h, r=0.4, fc=color, ec="none", z=5.5)
    text(ax, x + 1.8, y + h / 2, lines, size=4.5, color=GRAY["g3"], ha="left", z=6)
    if x_link is not None:
        line(ax, [x + (w if x_link > x else 0), x_link], [y_link, y_link], color=color, lw=0.6,
             ls=(0, (1.5, 1)), z=4)


def phase(ax, y0, y1, color, tint, title):
    rbox(ax, 4.2, y0, W - 5.2, y1 - y0, r=1.2, fc=tint, ec="none", z=0)
    rbox(ax, 1, y0, 2.9, y1 - y0, r=1.0, fc=color, ec="none", z=1)
    text(ax, 2.45, (y0 + y1) / 2, title, size=5.2, color="white", weight="bold", rot=90, z=2)


def main():
    apply_publication_style()
    fig, ax = create_canvas(W, H)

    # ---------------- actors ----------------
    icon_person(ax, X["ship"] - 1.5, 60.6, 7.5, PALETTE["red_strong"], cap="#7E2C2B")
    icon_parcel(ax, X["ship"] + 3.2, 57.4, 3.6)
    icon_server(ax, X["srv"] - 4.5, 59.8, 5.2, 8.6)
    icon_cloud(ax, X["srv"] + 3.6, 59.6, 10, label="MQTT", sub="", label_size=4.6)
    icon_locker(ax, X["tu"], 59.8, 9)
    icon_person(ax, X["me"], 60.6, 7.5, GREEN_DARK)
    caption(ax, X["ship"], 54.6, "Shipper", "Web (React)", size=5.6)
    caption(ax, X["srv"], 54.6, "Server", "FastAPI + broker + SQLite", size=5.6)
    caption(ax, X["tu"], 54.6, "Tủ đồ", "ESP32 + cảm biến + khóa", size=5.6)
    caption(ax, X["me"], 54.6, "Mình (người nhận)", "email + bàn phím tại tủ", size=5.6)
    for k in X.values():
        line(ax, [k, k], [50.6, 6.2], color="#B9B9B9", lw=0.7, ls=(0, (2, 1.5)), z=1)

    # ---------------- phase A: gửi hàng ----------------
    phase(ax, 28.8, 50.2, PALETTE["red_strong"], "#FBF1F0", "GỬI HÀNG")
    ys = [47.4, 44.0, 40.6, 37.2, 33.8, 30.4]
    msg(ax, 1, ys[0], "ship", "srv", "Đăng nhập, nhập SĐT/email người nhận", "https")
    msg(ax, 2, ys[1], "srv", "tu", "Chọn ngăn trống → lệnh mở ngăn N", "mqtt")
    msg(ax, 3, ys[2], "tu", "ship", "Mở khóa ngăn N để đặt hàng", "phys", dashed=True)
    msg(ax, 4, ys[3], "ship", "tu", "Đặt hàng vào, đóng cửa", "phys")
    msg(ax, 5, ys[4], "tu", "srv", "Cảm biến từ + hồng ngoại → OCCUPIED", "mqtt")
    msg(ax, 6, ys[5], "srv", "me", "Sinh OTP 6 số (lưu HMAC, hạn 24 h), gửi email", "smtp")
    note(ax, 104.5, 41.2, 33.5, 6.2,
         "Mã OTP chỉ được sinh sau khi\ntủ xác nhận đã có hàng thật.", PALETTE["red_strong"])

    # ---------------- phase B: lấy hàng ----------------
    phase(ax, 6.6, 28.0, PALETTE["blue_main"], "#EEF3FA", "LẤY HÀNG")
    ys = [25.2, 21.8, 18.4, 15.0, 11.6, 8.2]
    msg(ax, 7, ys[0], "me", "tu", "Nhập OTP + # trên bàn phím", "phys")
    msg(ax, 8, ys[1], "tu", "srv", "auth_request (mã vừa nhập)", "mqtt")
    msg(ax, 9, ys[2], "srv", "tu", "Kiểm tra mã → auth_response: granted", "mqtt")
    msg(ax, 10, ys[3], "tu", "me", "Mở khóa ngăn N", "phys", dashed=True)
    msg(ax, 11, ys[4], "me", "tu", "Lấy hàng, đóng cửa", "phys")
    msg(ax, 12, ys[5], "tu", "srv", "Ngăn trống (EMPTY) → đơn hoàn tất", "mqtt")
    note(ax, 5.6, 16.0, 34.0, 6.2,
         "Sai mã: tủ báo lỗi, không mở.\nSai 3 lần → khóa bàn phím 120 s.", PALETTE["red_strong"],
         x_link=X["srv"], y_link=19.1)

    # ---------------- legend ----------------
    items = [("HTTPS + JWT", "https", False), ("MQTT (qua Wi-Fi)", "mqtt", False),
             ("SMTP (email)", "smtp", False), ("Tương tác tại tủ", "phys", False)]
    x = 30
    text(ax, x - 1.5, 2.6, "Kênh:", size=4.9, color=GRAY["g2"], weight="bold", ha="right")
    for label, ch, dashed in items:
        arrow(ax, (x, 2.6), (x + 7, 2.6), color=CH[ch], lw=0.9, ms=5)
        text(ax, x + 8.2, 2.6, label, size=4.9, color=GRAY["g2"], ha="left")
        x += 26

    out = Path(__file__).resolve().parent / "so-do-hoat-dong"
    for p in finalize_figure(fig, out):
        print(p)


if __name__ == "__main__":
    main()
