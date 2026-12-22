# Smart Locker - C11 firmware and edge device

ESP32 / ESP-IDF 5.3.1 + CMake. Device logic is portable C11; the mock server and
build tools use Python. Pickup authorization is online: the device never stores,
generates or compares pickup codes.

## Layout

```text
include/                  Public APIs: app, locker, panel, edge, protocol, ports, config
src/app/                  Composition, online request lifecycle, durable command handling
src/locker/               Physical compartment state machine, no credential validation
src/panel/                English LCD content and portable keypad debounce
src/edge/                 Telemetry and private durable outbox layout
src/protocol/             JSON schema v4 and message DTOs
src/platform/esp32/       GPIO/keypad/LCD, Wi-Fi/MQTT, clock, NVS, provisioning
src/config/               Defaults and validation
config/esp32/             Kconfig, SDK defaults, partitions, PlatformIO launcher
simulation/host/          Actual C device executable and mock hardware ports
simulation/hardware/      Single Wokwi diagram and launcher
simulation/server/        SQLite authorization, MQTT receiver, PC demo and bridge
tests/                    C unit tests, server tests, actual executable integration
tools/                    Build, firmware staging and provisioning
../docs/                  Architecture, protocol, testing and editable flow diagram
third_party/cjson/        cJSON source and MIT license for native builds
build/                    All generated files (ignored)
```

The root build entries are CMakeLists.txt, CMakePresets.json and build.bat.
Private headers stay beside sources; public headers are grouped by responsibility.

## Windows quick start

Open PowerShell in this directory:

```powershell
.\build.bat            # Configure/build the PC simulator
.\build.bat test       # Build and run all eight CTest groups
.\build.bat demo       # Build PC, run device + online server with an English LCD
.\build.bat firmware   # ESP32 firmware and Wokwi artifacts
.\build.bat pipeline   # Fresh host + tests + firmware + staging + hash verification
```

On this machine tools are discovered in ../.tools/pio-venv/Scripts. Else install a
C11 compiler, CMake >=3.21, Ninja and Python >=3.11. For Linux use
`sh tools/build.sh host|test|demo|firmware|pipeline`.

Direct native CMake commands:

```sh
cmake --preset host
cmake --build --preset host
ctest --preset host
```

## Try the online flow without a broker

Run `.\build.bat demo`, then enter each command separately:

```text
send
open 1
put 1
close 1
```

After the device confirms the parcel is stored, the SERVER prints
`RECIPIENT DEMO CODE: ...`. This is a simulated recipient delivery channel,
not device telemetry. Wait until the LCD says Ready for pickup. Then enter:

```text
key <six-digit-code>#
open 1
take 1
close 1
```

Use `next` to change the displayed compartment; a valid grant selects its actual
compartment. `offline` / `online` simulate the connection. `quit` exits.
The demo starts fresh each run; use the MQTT server for persistent SQLite state.
The lower-level executable is build/host/simulation/host/locker_sim.exe on Windows;
it accepts JSON actions and emits machine-readable transport and panel packets.

## Wokwi with the integrated backend

1. From the workspace root, run `dev.bat setup` and start `dev.bat broker` and
   `dev.bat backend` in separate terminals. Stop `dev.bat sim` if it is running:
   the host simulator and Wokwi must not share the same device identity.
2. Run `.\build.bat firmware` from this directory.
3. Open `simulation/hardware` as the VS Code folder and start Wokwi.
4. The image already defaults to `Wokwi-GUEST` and
   `mqtt://host.wokwi.internal:1883` (the Wokwi private gateway), so it connects
   to the local broker on every start. Wokwi rebuilds flash from the staged
   images each time the simulation starts, so anything provisioned through the
   serial console ([JSON](../docs/integration.md#wokwi)) lasts only until the
   simulation is stopped; provision again only to override the defaults.
5. Create a deposit through the authenticated backend API. After the physical
   deposit is observed, the backend prints the demo recipient code; enter its
   six digits and `#` on the device keypad. The LCD never displays the code.

`simulation/server/receiver.py` is a standalone firmware test fixture. Do not run
it alongside the integrated backend for the same device. The Docker Compose
broker is an alternative local broker; do not run it on the same port as
`dev.bat broker`.

Wokwi VS Code includes the private gateway; host.wokwi.internal addresses the host:
[project configuration](https://docs.wokwi.com/vscode/project-config),
[networking](https://docs.wokwi.com/guides/esp32-wifi#connecting-to-your-local-machine).
This broker setup is local simulation. Deploy with verified TLS, device credentials
and broker ACLs: only that device may publish its requests/events and only the
server may publish its command/auth_response topics. No public broker is selected.

A: request deposit only when demo mode is enabled on both device and backend;
B: next compartment; *: clear input; #: submit;
C/D: service open/reset (demo only). Door switches: left closed, right open.
Parcel switches: left absent, right present. No server means no normal pickup.

## ESP32 build details

With an activated ESP-IDF terminal:

```sh
idf.py -B build/esp32 set-target esp32
idf.py -B build/esp32 menuconfig
idf.py -B build/esp32 build
python -B tools/stage_wokwi.py --native
```

The Windows launcher uses the pinned local PlatformIO ESP-IDF toolchain when
idf.py is absent. SDK options are under config/esp32. Runtime identity, credentials
and demo_mode can be provisioned with tools/provision.py. Do not commit real
credentials; config/*.local.json is ignored. build/esp32 contains the ELF, images,
flasher_args.json and SHA256 manifest consumed by Wokwi.

The local cached ESP-IDF SDK has a Git-version guard for this repository's initial
uncommitted state; it lives only in .tools. A normal SDK installed outside the
repository does not need that guard. No Git history is created by build tools.

## Flow and validation

![Online pickup](../docs/diagrams/online-pickup.png)

Editable sources: [Mermaid](../docs/diagrams/online-pickup.mmd), [SVG](../docs/diagrams/online-pickup.svg).
See [architecture](../docs/architecture.md), [schema v4](../connectivity/contracts/mqtt-protocol.md),
[testing](../docs/testing.md) and [migration](../docs/online-pickup.md).

Eight CTest groups include authorization races across separate DB connections,
retries/reboot, single-use codes, stale/unmatched grants, offline timeout,
commit-before-actuation, full C/server workflow and keypad timing. Pipeline reports
and logs are in build/validation. Native tests and cross-compilation do not prove
live Wokwi networking, TLS interoperability or physical lock behavior.
