# Troubleshooting

## Quick checks

```bash
tools/stack.sh status            # every service listening?
tools/stack.sh logs backend      # "MQTT connected; subscribed to firmware schema v4"?
curl -s http://127.0.0.1:8000/ | python3 -m json.tool   # mqtt_connected: true?
```

On the web app, compartments in *Unknown* mean no telemetry has arrived since the backend started.

## Symptoms

### Deposit returns 409

The message says why: the cabinet is disconnected, or the reason for each compartment.

Allocation needs a telemetry snapshot younger than `DEVICE_SNAPSHOT_MAX_AGE` (60 s) with an EMPTY,
closed compartment.

- Is a device connected? (`tools/dev.sh sim`, Wokwi running, or the board online.)
- Wokwi paused or slow: its clock runs at about 0.66× and stops when the window is hidden, which can put
  the device clock several minutes behind. The backend compensates the offset from telemetry; keep the
  Wokwi window visible. Root cause (NTP in the simulation) is still open.
- All compartments occupied, open or in FAULT.

### Deposit returns 503

`MQTT broker is unavailable`: start your broker, or check `MQTT_BROKER_HOST` in `backend/.env`. A 503 with `shipment_id` and
`command_id` means delivery is uncertain: see [reconciliation](data-and-migration.md#operator-reconciliation).

### No pickup code arrives

- `DEMO_EMAIL=true` (default): the code is in the backend log, not in an inbox.
- Mailpit: check `backend/.env` ([configuration](../guides/configuration.md#email)) and
  `http://127.0.0.1:8025`.
- The code is issued only after the device reports OCCUPIED: door opened, parcel present, door closed.

### Compartment stays in FAULT

A compartment becomes FAULT when its door opens without an order, when a parcel appears in an empty compartment, or
when a door operation does not finish within the action window (300 s in the ESP32 build). Check the sensors, then
force-open it, remove any parcel and close the door. It returns to EMPTY. A forced opening whose door was never opened
returns to the previous state by itself.

### Correct code refused

- The keypad is locked out after 3 wrong codes: wait 120 s.
- The code was already used once (single use), or it is older than 24 h.
- The cabinet did not act on the first grant: wait 30 s and type the code again.
- The device must have UTC time; without it requests are not sent (LCD shows a clock error).

### Wokwi does not connect

- The image must be the Wokwi build: `tools/dev.sh wokwi` (the real-board image has no Wi-Fi configured).
- Only one device identity: stop `tools/dev.sh sim`.
- Broker must be running on the PC.

### Real board does not connect

- Provisioned? See [board bring-up](../guides/board-bring-up.md#provision).
- The Mosquitto in `simulation/bridge/compose.yaml` listens on `127.0.0.1` only; the board needs a broker it can
  reach over the network.
- For `mqtts://`, the device needs the right time and the broker a certificate from a public authority.
- 2.4 GHz network required.

### Web app shows network errors

Open it at `http://localhost:5173`, not `127.0.0.1`: the backend CORS list is exact.

## Known issues

| # | Issue | Status |
|---|---|---|
| 1 | Simulated clock drift (Wokwi ~0.66×); allocation 409 after > 60 s of missing state | Compensated in the backend; NTP root cause open |
| 2 | The web app cannot change a password; `python -m app.manage set-password` can | Open |
| 3 | Login attempts are not rate limited | Open |
| 4 | No backup power in the real cabinet | Open |
| 5 | The Android app has run on an emulator only | Open |
