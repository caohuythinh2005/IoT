# Wokwi simulation

Wokwi runs the real ESP32 image, built with the Wokwi profile, inside VS Code. The diagram wires the
same pins as the board.

## Prerequisites

- VS Code with the Wokwi extension and a Wokwi licence.
- An MQTT broker on port 1883 of the PC, for example `docker compose -f simulation/bridge/compose.yaml up -d`.
- The local stack running: `tools/stack.sh` (this also builds and stages the Wokwi image).

## Run

1. `tools/stack.sh` (or `tools/dev.sh wokwi` to rebuild only the image).
2. Open the folder `simulation/wokwi/` in VS Code and start *Wokwi: Start Simulator*.
3. The image connects to `Wokwi-GUEST` and to the broker on your PC through
   `mqtt://host.wokwi.internal:1883`. The web app shows the compartments within a few seconds.

The profile comes from `simulation/wokwi/sdkconfig.wokwi`; the staged files are in
`simulation/build/wokwi/` and `wokwi.toml` points to them.

## Controls in the diagram

| Part | Use |
|---|---|
| DOOR switch per compartment | Left: closed, right: open |
| PARCEL switch per compartment | Left: absent, right: present |
| Keypad | Digits, `#` submit, `*` clear, `B` next compartment, `A` local deposit (demo) |
| LCD | Status and prompts; it never shows the pickup code |

## Deposit and pickup

1. In the web app (as `shipper`), request a deposit. Note the compartment number.
2. In Wokwi: DOOR right (open), PARCEL right (present), DOOR left (closed).
3. The backend issues the code: Mailpit inbox or `tools/stack.sh logs backend`.
4. Type the six digits and `#` on the keypad.
5. DOOR right, PARCEL left (absent), DOOR left. The shipment completes.

## Serial provisioning

Wokwi rebuilds flash on each start, so provisioning lasts for one run only. To override the profile
for a run, send on the serial console (example in `simulation/wokwi/device.example.json`):

```json
{"type":"provision","config":{"device_id":"smart-locker-01","ssid":"Wokwi-GUEST","password":"","mqtt_uri":"mqtt://host.wokwi.internal:1883","mqtt_user":"","mqtt_password":"","demo_mode":true}}
```

## Rules

- One device identity at a time: stop `tools/dev.sh sim` while Wokwi runs.
- Wokwi's clock can run slower than real time (about 0.66× observed) and pauses when the window is
  hidden. The backend compensates the offset; see [troubleshooting](../operations/troubleshooting.md).
- A Wokwi run does not prove electrical timing, Wi-Fi robustness or power behaviour.
