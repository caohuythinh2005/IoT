# Backend and firmware integration

## Ownership and deployment

Backend owns recipients, shipments, credential validity and authorization. Firmware owns physical state, keypad/LCD, actuator timing, interlocks and durable execution results. Both use `locker/smart-locker-01/*`, schema 4. Run only one authorization server for this device. The old firmware `simulation/server/receiver.py` remains an independent test fixture and must not run alongside the backend.

Run backend with one Uvicorn worker; it owns one MQTT client. Current HTTP slot tables describe one configured device. Multiple devices require device-scoped API/database keys before deployment.

## Integrated PC walkthrough

1. Open PowerShell in the workspace root. Run `dev.bat setup` once to install
   backend dependencies, then `dev.bat host` to build the C simulator.
2. Start `dev.bat broker`, `dev.bat backend`, and `dev.bat sim` in three separate
   terminals, each opened in the workspace root. Leave all three running.
3. Open http://127.0.0.1:8000/docs. POST `/api/v1/auth/login` with `shipper` / `shipper123`; paste the returned token into Authorize.
4. POST `/api/v1/packages/deposit` with `{"receiver_phone":"0987654321","receiver_email":"recipient@example.com"}`. It returns HTTP 202, shipment_id and command_id. It does not claim that the door opened or return a pickup code.
5. In the simulator terminal, enter each line separately (use the returned slot_id):

```json
{"action":"sensor","locker":1,"closed":false}
{"action":"sensor","locker":1,"parcel":true}
{"action":"sensor","locker":1,"closed":true}
```

6. After the device confirms OCCUPIED, the backend terminal prints `RECIPIENT DEMO DELIVERY` and the code. With DEMO_EMAIL=false the same content is sent through SMTP instead.
7. Enter the six digits and `#` individually in the simulator, e.g. `{"action":"key","value":"1"}`. Each key is one message. The bridge displays LCD rows; use the actual delivered code.
8. Open the door, remove the parcel and close it:

```json
{"action":"sensor","locker":1,"closed":false}
{"action":"sensor","locker":1,"parcel":false}
{"action":"sensor","locker":1,"closed":true}
```

GET `/api/v1/lockers` reflects physical telemetry; GET `/api/v1/packages/active` no longer lists the completed shipment. GET `/api/v1/packages/commands/{command_id}` reports device acceptance/rejection, not physical completion.

### Postman setup

Import `backend/postman/smart_locker_postman_collection.json` into Postman. The
collection uses `http://127.0.0.1:8000/api/v1` and has no external environment
requirement. Send **Login (local demo shipper)** first; its test script stores the
returned bearer token in the collection variable. Then send **Request deposit
(requires live device)**. A deposit needs a recent live EMPTY device snapshot, so
wait until the simulator is connected. The other collection requests inspect
the observed compartments, command result, and active shipments.

For manual requests, choose **POST**, enter the full local URL, open **Body >
raw > JSON**, and enter the request body. For deposit, open **Authorization >
Bearer Token** and paste the `access_token` returned by login. **Params** is for
URL query parameters, not these JSON request bodies. A successful deposit returns
HTTP 202 with `slot_id` and `command_id`; it does not return a pickup code.

The simulator terminal accepts one JSON action per line. For each sensor action,
replace locker `1` with the returned `slot_id`. For pickup, enter each of the six
delivered digits as its own `{"action":"key","value":"N"}` line, then enter
`{"action":"key","value":"#"}`. Stop each service with Ctrl+C.

## Wokwi

Build `dev.bat firmware`. Open `firmware/simulation/hardware` in VS Code and run Wokwi. Keep the local broker and backend running, but stop the host simulator (only one instance per device identity).

Provision the simulated device through its serial console with:

```json
{"type":"provision","config":{"device_id":"smart-locker-01","ssid":"Wokwi-GUEST","password":"","mqtt_uri":"mqtt://host.wokwi.internal:1883","mqtt_user":"","mqtt_password":"","demo_mode":false}}
```

Use the VS Code private gateway to reach the local broker. GPIO mappings and Wokwi image paths remain relative to the firmware project. For physical hardware use the PC's reachable LAN address and a properly configured broker, not host.wokwi.internal.

Backend deposits normally originate from the authenticated API. The LCD A key is only a local demonstration convenience: to enable it, explicitly set DEVICE_DEMO_DEPOSIT=true in backend/.env and demo_mode=true on the device. Production uses false. B selects the LCD compartment; enter the received code and # for pickup.

## Compatibility changes

- Replaced legacy `smartlocker/*`, keypad and UNLOCK_SLOT messages with the documented schema-v4 contract.
- `/packages/deposit` now returns 202/pending; code delivery waits for a physical OCCUPIED observation.
- `/packages/verify-otp` returns 409 with instructions to use the keypad. A remote HTTP pickup flow needs a separate explicit device authorization design.
- Admin force-open sends `admin_open` and waits for observed physical state. Standalone alarm and remote lockout-reset return 501; firmware does not support those commands.
- Server decisions, retries and consumed credentials are durable; duplicate grants never mean another opening.
- MQTT authentication requests are never logged. HMAC protects stored verification data. Undelivered recipient codes are encrypted in a durable outbox and removed after delivery. SMTP retry can deliver the same email again after a crash; it cannot authorize another pickup.
- A recent non-retained device snapshot is required to allocate a compartment. Broker or device disconnect invalidates allocation freshness. Publish failure keeps the reservation because delivery may be uncertain.

## Data and migration

Existing backend SQLAlchemy databases are not deleted or rewritten. Legacy PackageRecord/OTP rows are retained but are no longer used to authorize access. The new transactional device ledger lives in `backend/data/device.sqlite3`, with its key in `backend/data/device.key`. Back up both together. Reconcile/empty old parcels through service procedures before creating new integrated shipments; old OTPs are not automatically migrated.

Previous root build outputs were preserved under `firmware/build/previous-root/`
to avoid losing old local demo databases. Active builds use `firmware/build/host`
and `firmware/build/esp32`; do not launch binaries from the archived directory.

An uncertain or rejected pickup grant stays consumed. A pending deposit with unknown delivery stays reserved. These cases require operator reconciliation; this change does not automatically reissue codes or reassign compartments.

The default local broker is loopback-only and anonymous for development. Production requires authenticated MQTT, device topic ACLs, verified TLS, private JWT/server keys, and non-demo accounts/email settings.

## Tests

`dev.bat test` runs the existing eight firmware CTest groups, authorization persistence/protocol checks and an isolated end-to-end test. That test starts a real loopback MQTT broker, FastAPI's HTTP test client and the compiled C executable, then verifies login, deposit, delayed code delivery, keypad authorization, duplicate grant, physical pickup, event ACK and code reuse rejection. Databases and recipient delivery are isolated; no real email is sent.
