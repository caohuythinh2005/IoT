"""Show the board's 20x4 LCD in this terminal, over the USB serial cable (development aid).

The firmware must be built with CONFIG_LOCKER_LCD_MIRROR. Close this window before flashing or
opening a serial monitor: only one program can read the port.

    .tools/pio-venv/bin/python tools/lcd_console.py [--port /dev/ttyUSB0]
"""
import argparse
import re
import sys
import time

import serial

SCREEN = re.compile(r"@LCD\|(.{20})\|(.{20})\|(.{20})\|(.{20})\|")


def draw(rows, status):
    border = "+" + "-" * 22 + "+"
    body = "\n".join(f"| {row} |" for row in rows)
    # Home the cursor and clear, so the screen is redrawn in place.
    sys.stdout.write(f"\033[H\033[2J{border}\n{body}\n{border}\n{status}\n(Ctrl+C để thoát)\n")
    sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser(description="Màn LCD của tủ trên máy tính.")
    parser.add_argument("--port", default="/dev/ttyUSB0")
    args = parser.parse_args()

    blank = [" " * 20] * 4
    while True:
        try:
            # DTR and RTS are left as the driver sets them: toggling them resets the board.
            with serial.Serial(args.port, 115200, timeout=1) as port:
                rows, heard = None, time.monotonic()
                draw(blank, f"Đang chờ màn hình từ {args.port}...")
                while True:
                    match = SCREEN.search(port.readline().decode(errors="replace"))
                    if match:
                        heard = time.monotonic()
                        if list(match.groups()) != rows:
                            rows = list(match.groups())
                            draw(rows, f"Cập nhật lúc {time.strftime('%H:%M:%S')}")
                    elif rows and time.monotonic() - heard > 3:
                        rows = None
                        draw(blank, "Board không gửi màn hình nữa, đang chờ...")
        except serial.SerialException:
            draw(blank, f"Không mở được {args.port}, đang thử lại...")
            time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
