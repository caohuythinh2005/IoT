# Glossary

| Term | Meaning |
|---|---|
| **Compartment** (locker, slot) | One lockable cell of the cabinet. JSON uses `locker` 1–4; the firmware HAL uses zero-based slots 0–3. `config/cabinet.json` sets how many exist. |
| **Device** | The ESP32 controller of one cabinet, identified by `device_id` (default `smart-locker-01`). |
| **Shipment** | One parcel's journey from deposit request to pickup, identified by `shipment_id`. |
| **Pickup code** | The six-digit one-time code the recipient types on the keypad. Called OTP in older code and slides. |
| **Digest** | HMAC-SHA256 of device, shipment and code. The only form in which the backend stores a code. |
| **Grant** | A backend `access_response` with `decision: granted`, bound to one device, request, compartment, shipment and deadline. |
| **Command** | A privileged backend message on `/command`: `deposit`, `admin_open`, `reset_empty`. |
| **Command result** | The device's answer on `/ack`. `accepted` means the device took the command, not that a door physically opened. |
| **Event** | A durable device message on `/events` with an `event_id`; the backend commits it and acknowledges on `/event_ack`. |
| **Telemetry** / **snapshot** | The retained device state on `/state`, published every 5 s. Used to allocate compartments only when recent and non-retained. |
| **Digital twin** | The backend's copy of the latest observed compartment states (`locker_slots` table). |
| **Lock pulse** | Energising a solenoid lock for `LOCKER_LOCK_MS` (default 3 s). |
| **Action window** | The time a compartment may stay in a door-operation state before it becomes FAULT (`LOCKER_ACTION_MS`). |
| **Lockout** | Keypad blocked for 120 s after 3 consecutive wrong codes. |
| **Reconciliation** | Manual operator procedure for cases the system does not resolve by itself (unknown delivery, FAULT). |
| **Host simulator** | The same C firmware compiled for the PC with mock hardware ports, driven by JSON lines. |
| **Schema v4** | Version 4 of the application JSON payload format on MQTT. Not the MQTT protocol version. |
| **Mailpit** | A local SMTP server with a web inbox, used to catch emails during development. |
