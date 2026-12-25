# Firmware

Firmware for the real ESP32 board in `firmware/`, written in C11. Paths below are relative to
`firmware/`. Simulations live in `simulation/` and reuse this code; see
[decision 0006](decisions/0006-separate-firmware-and-simulation.md).

## Design principles

- **One portable core, two platforms.** The modules under `src/` and `include/` do not include ESP-IDF
  or FreeRTOS headers. ESP-IDF code lives in `src/platform/esp32/` and the entry point
  `src/app/app_main.c`. The PC build compiles the same core with the in-memory ports in
  `src/platform/host/`, so the unit tests, the PC simulator and Wokwi run exactly the logic that runs
  on the board.
- **No simulation code in `firmware/`.** The real-board image has no Wi-Fi or broker compiled in and
  demo mode off. Wokwi settings are an sdkconfig overlay in `simulation/wokwi/`.
- **Ports.** Hardware is reached only through function tables with a context pointer
  (`include/ports/`). Replacing a driver or the pin mapping does not touch the workflow.
- **The device never handles pickup codes.** It forwards the typed digits to the backend once and acts
  only on a correlated grant.

## Modules

| Module | Path | Responsibility |
|---|---|---|
| App | `src/app/` | Composition point; the only task that changes domain state; online requests, retries, event queue, recovery |
| Locker | `src/locker/` | Compartment state machine, sensor invariants, bounded lock pulses ([state machine](../interfaces/state-machines.md)) |
| Panel | `src/panel/` | 20×4 LCD content, masked six-digit input, portable keypad filter |
| Edge | `src/edge/` | Telemetry building |
| Protocol | `src/protocol/` | Explicit DTOs and JSON encoding/decoding for schema v4; no access to app state or ports |
| Config | `src/config/` | Defaults and validation of the device configuration |
| Platform (ESP32) | `src/platform/esp32/` | Wi-Fi, MQTT, NVS, monotonic and UTC clocks, GPIO, LCD and keypad drivers, provisioning |
| Platform (host) | `src/platform/host/` | In-memory ports for unit tests and the PC simulator |

Public headers live in `include/<module>/`; private headers stay next to the implementation.

## Online request

- Key **A** (demo mode only) sends a deposit request; **#** after six digits sends a pickup request.
  Nothing is sent per keystroke.
- Only one request is live at a time. Its ID combines a durable boot counter, a request counter and
  random words.
- A request expires after `request_timeout_ms` (default 10 s). Retries every 2 s reuse the same ID and
  payload. A synchronized clock and a connected transport are required.
- The request buffer is volatile and wiped on completion or timeout; it is never saved to NVS or printed.
- A reply must match device, live request, operation and deadline. A pickup grant also binds compartment
  and shipment, and the compartment must be occupied, closed, with the parcel present and no pulse running.
- Raw pickup commands on `/command` are rejected. Unknown or expired replies never actuate hardware.
  A duplicate grant that was already committed is re-acknowledged without opening.

## Durability and physical completion

- MQTT and keypad tasks only enqueue bounded packets and events; the application task changes state.
- Recovery state, event queue and command result are persisted **before** a lock pulse starts. A failed
  save disables the outputs. Each output also has an independent `esp_timer` cut-off.
- A grant, an accepted command and a completed pickup are three different events. Completion requires
  door open → parcel absent → door closed; the backend sees `state_changed` to EMPTY.
- NVS format v4 stores states, shipments, the event queue and a 16-entry command result cache, with a
  version and checksum. Valid v3 snapshots migrate without erasure: their occupied compartments become
  EXPIRED because old local-demo codes were never registered with the backend.
- After reboot, v4 occupied compartments stay occupied, interrupted operations become FAULT, and a
  pending verification is not restored. A late grant can only be re-acknowledged if already committed.

## Scheduling

| Item | Value | Source |
|---|---|---|
| Keypad scan task | every 5 ms, 10 ms press/release debounce | `LOCKER_KEYPAD_*` |
| Sensor debounce | 40 ms | `LOCKER_DEBOUNCE_MS` |
| Keypad queue | 32 characters | |
| Telemetry period | 5 s | `LOCKER_TELEMETRY_MS` |
| Event retry | 5 s | `LOCKER_EVENT_RETRY_MS` |
| Lock pulse | 3 s | `LOCKER_LOCK_MS` |
| Action window before FAULT | 60 s in the core defaults; 300 s in the ESP32 build | `LOCKER_ACTION_MS`, `config/esp32/sdkconfig.defaults` |
| Parcel reading must hold | 1 s with the door open, 2 s with it shut | `LOCKER_PARCEL_OPEN_STABLE_MS`, `LOCKER_PARCEL_SHUT_STABLE_MS` |
| Lock release while a door operation waits | every 10 s | `LOCKER_REOPEN_MS` |
| Wi-Fi reconnection | every 10 s without an address | `src/platform/esp32/network.c` |
| Keypad lockout | 3 failures → 120 s, alarm 5 s | `LOCKER_MAX_ATTEMPTS`, `LOCKER_BLOCK_MS`, `LOCKER_ALARM_MS` |

A multi-key matrix ambiguity needs a clean release; a held key emits one event.

## Limits

| Resource | Limit |
|---|---|
| Compartments | 1–4 (`LOCKER_COUNT`, from `config/cabinet.json`) |
| Durable events | 32; overflow drops the oldest and increments a counter |
| Command result cache | 16 |
| Incoming network packets | 8, at most 512 bytes each |
| MQTT outbox | 16 KiB |
| IDs / request IDs / shipment IDs | 32 / 32 / 48 bytes |

## Platform notes

ESP-IDF 5.3 legacy RMT and I²C drivers are isolated under `src/platform/esp32/`; moving to IDF 6 means
migrating those adapters. Native tests do not model power loss during a flash write, electrical timing,
lock current, brown-out or mechanics; see [acceptance tests](../testing/acceptance-tests.md).
