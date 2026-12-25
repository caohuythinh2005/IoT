# Troubleshooting

## Quick checks

```bash
./stack.sh status            # every service listening?
./stack.sh logs backend      # "MQTT connected; subscribed to firmware schema v4"?
curl -s http://127.0.0.1:8000/ | python3 -m json.tool   # mqtt_connected: true?
```

On the web app, compartments in *Unknown* mean no telemetry has arrived since the backend started.

## Symptoms

### Deposit returns 409 "No available compartment"

Allocation needs a telemetry snapshot younger than `DEVICE_SNAPSHOT_MAX_AGE` (60 s) with an EMPTY,
closed compartment.

- Is a device connected? (`./dev.sh sim`, Wokwi running, or the board online.)
- Wokwi paused or slow: its clock runs at about 0.66× and stops when the window is hidden, which can put
  the device clock several minutes behind. The backend compensates the offset from telemetry; keep the
  Wokwi window visible. Root cause (NTP in the simulation) is still open.
- All compartments occupied or in FAULT.

### Deposit returns 503

`MQTT broker is unavailable`: start the broker (`./stack.sh start broker`). A 503 with `shipment_id` and
`command_id` means delivery is uncertain: see [reconciliation](data-and-migration.md#operator-reconciliation).

### No pickup code arrives

- `DEMO_EMAIL=true` (default): the code is in the backend log, not in an inbox.
- Mailpit: check `backend/.env` ([configuration](../guides/configuration.md#email)) and
  `http://127.0.0.1:8025`.
- The code is issued only after the device reports OCCUPIED: door opened, parcel present, door closed.

### Admin-open compartment turns FAULT

After a force-open the device waits for the door to be opened and closed. If nobody does it within the
action window (300 s in the ESP32 build), the compartment becomes FAULT and stays there. Open and close
the door, then reset it if empty. Automatic recovery is not implemented.

### Correct code refused

- The keypad is locked out after 3 wrong codes: wait 120 s.
- The code was already used once (single use), or it is older than 24 h.
- The device must have UTC time; without it requests are not sent (LCD shows a clock error).

### Wokwi does not connect

- The image must be the Wokwi build: `./dev.sh wokwi` (the real-board image has no Wi-Fi configured).
- Only one device identity: stop `./dev.sh sim`.
- Broker must be running on the PC.

### Real board does not connect

- Provisioned? See [board bring-up](../guides/board-bring-up.md#provision).
- The development broker listens on `127.0.0.1` only; the board needs a broker on the LAN address.
- 2.4 GHz network required.

### Web app shows network errors

Open it at `http://localhost:5173`, not `127.0.0.1`: the backend CORS list is exact.

## Known issues

| # | Issue | Status |
|---|---|---|
| 1 | Simulated clock drift (Wokwi ~0.66×); allocation 409 after > 60 s of missing state | Compensated in the backend; NTP root cause open |
| 2 | Admin-open compartment becomes FAULT without automatic recovery | Open |
| 3 | Development broker occasionally reports waiting for a packet acknowledgement | Cause unknown |
| 4 | `GET /lockers` does not require authentication | Fixed: any signed-in user |
| 5 | Brute-force alert email not wired | Open |
