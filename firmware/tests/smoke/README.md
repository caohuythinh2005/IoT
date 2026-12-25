# Wi-Fi/MQTT smoke test

Checks a bare ESP32 board (USB cable only, nothing wired) against the real network: radio, Wi-Fi, NTP
and MQTT. The image runs the production `src/platform/esp32/network.c` without the locker application,
drives no GPIO and keeps the received settings in RAM.

```sh
# once: tools/dev.sh setup, then copy config/device.example.json to config/device.local.json
# and set ssid and password (2.4 GHz network, the same LAN as this PC)
PORT=/dev/ttyUSB0 ./build.sh smoke        # from firmware/: build, flash and run every check
```

A new board may ship with vendor firmware whose data overlaps our NVS partition. Before the first flash
only, erase that area (on a board already in use this deletes its provisioning and shipments):
`esptool.py --port /dev/ttyUSB0 erase_region 0x9000 0x10000`.

With the image already flashed, from `firmware/`:

```sh
../backend/.venv/bin/python tests/smoke/run.py --scan        # list networks, no password needed
../backend/.venv/bin/python tests/smoke/run.py --count 200   # more round trips
```

`run.py` starts its own broker on the PC's LAN address, port 1884, with a random password for each run;
the development broker is not used. The PC's firewall must allow that port.

| Check | Pass |
|---|---|
| Board boots | The image answers over USB |
| Wi-Fi scan | The configured network is visible |
| Wi-Fi connection | IP address from DHCP |
| MQTT session | Login accepted, retained `/online` = `true` |
| NTP time | UTC set (commands are refused without it) |
| Telemetry | Consecutive `/state` messages |
| Command round trip | Every `/command` comes back on `/ack`; prints latency |
| Largest message | A 512-byte command arrives intact |
| Broker restart | Telemetry and commands resume |
| Wi-Fi drop | Telemetry and commands resume |
| Last will on power loss | Board held in reset; broker publishes `/online` = `false` |

The smoke image replaces the firmware on the board. Flash the real one afterwards with
`./build.sh flash`; NVS (provisioning, shipments) is kept.
