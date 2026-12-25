# Smart Locker simulation

Everything needed to run the locker without the physical board. It uses the C core and ESP32 sources
from [`../firmware/`](../firmware/README.md) unchanged, so simulations and tests exercise the code
that runs on the board.

## Layout

```text
host/          PC simulator executable (main.c) on the firmware core with in-memory ports
wokwi/         Wokwi project: diagram.json, wokwi.toml, sdkconfig.wokwi profile, PlatformIO env,
               device.example.json for serial provisioning
bridge/        Python tools: bridge.py (simulator ↔ MQTT), demo.py (scripted demo without a broker),
               receiver.py and authorization.py (standalone test server), mosquitto.conf, compose.yaml
tests/         Simulator integration, standalone server and Wokwi staging tests
tools/         build.sh / build.ps1, stage_wokwi.py
build/         Generated files (ignored)
```

## Commands

From this directory (`build.bat` on Windows), or through `tools/dev.sh` at the repository root:

| Command | Root equivalent | Does |
|---|---|---|
| `./build.sh host` | `tools/dev.sh host` | Build the PC simulator (`build/host/host/locker_sim`) |
| `./build.sh test` | part of `tools/dev.sh test` | Build and run the simulation tests |
| `./build.sh demo` | `tools/dev.sh demo` | Scripted demo: simulator plus an in-process server, no broker |
| `./build.sh wokwi` | `tools/dev.sh wokwi` | Build the ESP32 image with the Wokwi profile and stage it into `build/wokwi/` |
| — | `tools/dev.sh sim` | Run the PC simulator connected to an MQTT broker through `bridge/bridge.py` |

## Wokwi profile

The Wokwi image is the real firmware plus `wokwi/sdkconfig.wokwi`, which sets:

- Wi-Fi `Wokwi-GUEST` and broker `mqtt://host.wokwi.internal:1883` (Wokwi's private gateway to the PC);
- demo mode on (keypad `A` requests a deposit; the backend also needs `DEVICE_DEMO_DEPOSIT=true`).

The real-board image (`../firmware`) has none of these: Wi-Fi and broker are provisioned over serial.

## Running Wokwi against the local stack

1. At the repository root: `tools/stack.sh` (builds the Wokwi image, starts Mailpit, backend, web). Also run an MQTT
   broker on the PC, port 1883 (for example `bridge/compose.yaml`).
2. Open `simulation/wokwi/` in VS Code and start the Wokwi simulator.
3. Request a deposit in the web app, then use the DOOR and PARCEL switches in the diagram
   (left: closed / absent, right: open / present).
4. Type the emailed code (Mailpit inbox `http://127.0.0.1:8025`) and `#` on the keypad.

Only one device may use the identity `smart-locker-01` at a time: do not run `tools/dev.sh sim` while
Wokwi is running. Wokwi rebuilds flash on every start, so serial provisioning lasts only for that run.

## Scripted demo (no broker)

`./build.sh demo`, then type one command per line:

```text
send
open 1
put 1
close 1
```

The server prints the recipient code once the parcel is confirmed. Wait for *Ready for pickup*, then:

```text
key <six-digit-code>#
open 1
take 1
close 1
```

`next` changes the displayed compartment, `offline` / `online` simulate the link, `quit` exits.

## Notes

- `bridge/receiver.py` is a standalone test server. Never run it alongside the backend for the same
  device.
- `bridge/compose.yaml` and `mosquitto.conf` start a Mosquitto broker.
- Simulations do not prove live Wi-Fi behaviour, TLS interoperability or physical lock timing; see
  [acceptance tests](../docs/testing/acceptance-tests.md).
