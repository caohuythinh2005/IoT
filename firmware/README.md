# Smart Locker firmware (ESP32)

Firmware for the real locker board: ESP32 DevKit V1, ESP-IDF 5.3 through PlatformIO, C11.
Pickup authorization is online: the device never stores, generates or compares pickup codes.

Simulation (PC simulator, Wokwi, Python bridge) lives in [`../simulation/`](../simulation/README.md)
and builds from the core in this directory.

## Layout

```text
include/               Public APIs: app, locker, panel, edge, protocol, ports, config
src/app/               Composition, online request lifecycle, durable command handling; app_main.c is the ESP32 entry
src/locker/            Compartment state machine (no credential validation)
src/panel/             LCD content and portable keypad debounce
src/edge/              Telemetry and durable outbox layout
src/protocol/          JSON schema v4 and message DTOs
src/config/            Defaults and validation
src/platform/esp32/    GPIO, keypad, LCD, Wi-Fi, MQTT, clock, NVS, provisioning
src/platform/host/     In-memory ports for the unit tests and the PC simulator
config/esp32/          Kconfig (pins, timings), sdkconfig defaults, partitions, PlatformIO project
config/                device.example.json: provisioning template
tests/                 C unit tests, repository checks and the on-board Wi-Fi/MQTT smoke test (smoke/)
tools/                 Build pipeline and serial provisioning
third_party/cjson/     cJSON (MIT) for the PC build
build/                 Generated files (ignored)
```

## Commands

From this directory (`build.bat` on Windows, same targets):

```sh
./build.sh test        # build the core for the PC and run the unit tests (default)
./build.sh firmware    # build the ESP32 image for the real board
./build.sh flash       # build and flash over USB; PORT=/dev/ttyUSB0 ./build.sh flash to choose the port
./build.sh monitor     # serial monitor at 115200 baud
./build.sh smoke       # flash the Wi-Fi/MQTT smoke test and run it on a bare board (tests/smoke/README.md)
./build.sh pipeline    # clean build, tests and firmware, with a report in build/validation
```

PlatformIO and the ESP-IDF toolchain are installed into `../.tools` by `./dev.sh setup` at the
repository root. The image is in `build/platformio/firmware/esp32dev/`.

With an ESP-IDF terminal instead of PlatformIO:

```sh
idf.py -B build/esp32 set-target esp32
idf.py -B build/esp32 menuconfig     # menu "Smart Locker": pins, timings, defaults
idf.py -B build/esp32 build flash monitor
```

## Bringing up a real board

1. Wire the board as in [hardware interface](../docs/interfaces/hardware-interface.md)
   (pins are set in `config/esp32/Kconfig.projbuild`).
2. `./build.sh flash`, then `./build.sh monitor` to watch the boot log.
3. The image has no Wi-Fi or broker compiled in. Copy `config/device.example.json` to
   `config/device.local.json` (ignored by Git), fill in Wi-Fi and MQTT, close the monitor and run:

   ```sh
   python tools/provision.py --port /dev/ttyUSB0 --config config/device.local.json
   ```

   The configuration is stored in NVS and survives reboots. The tool never prints credentials.
4. Use the PC's LAN address in `mqtt_uri` (for example `mqtt://192.168.1.10:1883`) and make sure the
   broker listens on that interface; the development broker listens on `127.0.0.1` only.
5. Keep `demo_mode` false on a real deployment.

## Keypad

| Key | Action |
|---|---|
| 0–9 | Code digits (masked on the LCD) |
| `#` | Submit the six-digit code |
| `*` | Clear input |
| `B` | Show the next compartment |
| `A` | Request a deposit (demo mode only, device and backend) |
| `C` / `D` | Service open / reset (demo mode only) |

## Rules

- Code in `src/` outside `src/platform/` and `src/app/app_main.c` must stay platform-independent;
  `tests/tools/test_repository.py` enforces the module boundaries.
- Build with `-Wall -Wextra -Wpedantic -Werror` on the PC; format with `.clang-format`.
- Never commit real credentials; `config/*.local.json` is ignored.

More: [firmware architecture](../docs/architecture/firmware.md),
[MQTT contract](../connectivity/contracts/mqtt-protocol.md),
[state machines](../docs/interfaces/state-machines.md).
