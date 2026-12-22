# Device architecture

The workspace contains independent `firmware/` and `backend/` projects. Firmware
paths below are relative to `firmware/`. The backend's `app/device/` validates the
shared MQTT contract and translates telemetry into the HTTP digital twin. See
[integration](integration.md) for backend ownership, API changes and deployment.

All first-party firmware and host-device code is C11. Public APIs live under
include/app, locker, panel, edge, protocol, ports and config. Private headers stay
beside implementation files. app_main is the firmware composition point; portable
modules do not include ESP-IDF. Host and ESP32 builds share those same sources.

## Ownership

- Server: generate/deliver pickup code, keyed digest, expiry, rate limits, atomic
  reservation, request deduplication, shipment lifecycle and recipient notification.
- App/edge: one live online request, timeout/retry, response correlation, durable
  event queue, command deduplication, recovery and telemetry.
- Locker: compartment state transitions, sensor invariants and bounded lock pulses.
  It never stores or compares a pickup code.
- Panel: English 20x4 content, masked six-digit input, portable keypad filter.
- Protocol: explicit DTOs and JSON, no access to private app state or port calls.
- Platform: Wi-Fi/MQTT, NVS, monotonic/UTC clocks, GPIO, LCD and keypad scan task.

Ports use context pointers and function tables. Mock ports run on PC; ESP32 ports
use ESP-IDF. Replace drivers/mapping without rewriting the physical workflow.

## Online request

A (demo only) sends a deposit request; # sends a pickup request after six digits.
No request is sent per keystroke. One request is live at a time. Its ID combines a
durable boot counter, request counter and random words. Requests expire in 10 s by
default; retries every 2 s reuse the same ID/payload. Clock synchronization and a
connected transport are required. The private request buffer is volatile and wiped
on completion/timeout; it is never saved to NVS or printed by the ESP32 adapter.

A reply must match device, live request, operation and deadline. A pickup grant
also binds compartment and shipment. The locker must be occupied with the door
closed, parcel present and no existing pulse. Raw pickup commands on /command are
rejected: they cannot replace a correlated /auth_response. Unknown/expired replies
never actuate hardware. Committed duplicate grants can be re-ACKed without opening.

## Durability and physical completion

Only the application task changes domain state. MQTT and keypad tasks enqueue
bounded packets/events. Persist recovery state, event queue and command result
BEFORE starting a lock pulse. A failed save disables outputs. Each output also has
an independent esp_timer cutoff. A server grant, an accepted command and an actual
pickup completion are distinct events. Completion requires door-open, parcel-absent,
then door-closed; server observes state_changed to EMPTY.

NVS v4 keeps states, shipments, event queue and a 16-result command cache. It has a
version and checksum; it is an ABI-bound local format. Valid legacy v3 snapshots
are migrated without erasure; their occupied compartments become EXPIRED for
service because old local-demo codes were not registered with the server. V4
occupied compartments remain occupied after reboot so server-owned codes survive.
Interrupted operations become FAULT. A pending verification is not restored; a late
grant after reboot can only be re-ACKed if already committed, never newly executed.

Server SQLite uses BEGIN IMMEDIATE for atomic verification/reservation, including
across server connections. A keyed HMAC is stored instead of a six-digit plaintext
code; the key file is separate. Same-request retries return the original grant.
New requests cannot reuse a reserved code. Replayed OCCUPIED observations cannot
reactivate it. Rejected/timeout physical execution requires service reconciliation;
the server never automatically re-enables a code or opens the door later.

## Scheduling and limits

Keypad GPIO scans in a separate task every 5 ms, with 10 ms press/release debounce.
Sensor debounce remains 40 ms. A 32-character queue decouples input from LCD/NVS.
Multi-key matrix ambiguity requires a clean release. A held key emits one event.

Four compartments, 32 durable events, 16 command results, 8 incoming network packets
of at most 512 bytes; MQTT outbox 16 KiB. Durable event overflow drops the oldest
and increments a counter. Keypad queue overflow logs a warning without key values.

ESP-IDF 5.3 legacy RMT/I2C drivers are isolated under platform/esp32; an IDF 6 upgrade
requires migrating those adapters. Native tests do not model power loss within a
flash operation, electrical timing, lock current, brownout or mechanical behavior.
