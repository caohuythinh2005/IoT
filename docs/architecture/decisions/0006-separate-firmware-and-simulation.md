# 0006. Separate real-board firmware from simulation

- Status: Accepted
- Date: 2026-12

## Context

Development started on Wokwi and a PC simulator, so `firmware/` mixed board code with simulation:
Kconfig defaults pointed at Wokwi's virtual Wi-Fi and gateway, demo mode was on, and the Wokwi project,
PC simulator and Python bridge sat inside the firmware tree. A physical board is now arriving and
needs its own configuration, flashing and provisioning. The C core must stay shared: the backend's
end-to-end test and every simulation are only meaningful if they run the code that runs on the board.

## Decision

- `firmware/` contains only what runs on the real board: the portable core, the ESP32 platform, the
  in-memory ports used by its unit tests, flashing and provisioning tools. Its defaults have no Wi-Fi
  or broker and demo mode off.
- `simulation/` (repository root) contains the PC simulator, the Wokwi project, the Python bridge and
  demo, and their tests. It builds the core from `../firmware` through CMake and builds the Wokwi
  image from the same sources with the overlay `simulation/wokwi/sdkconfig.wokwi`
  (`LOCKER_SDKCONFIG_OVERLAY`).
- The core is never copied into `simulation/`.

## Consequences

- Board-specific work (pins, drivers, watchdog, OTA) happens in `firmware/` without Wokwi concerns.
- One bug fix in the core reaches the board, Wokwi, the PC simulator and the tests at once.
- Two ESP32 images are built: `firmware/build/platformio/firmware/esp32dev` (board) and
  `simulation/build/wokwi` (staged for Wokwi).
- If the board needs behaviour Wokwi cannot emulate, it goes behind a port or a Kconfig option, not a
  fork of the core.
