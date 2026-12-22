# Requirements

Status legend: **Done** — implemented and covered by automated tests on the simulator;
**Partial** — part of the requirement works; **Open** — not implemented. Nothing has been verified on
physical hardware yet; see [acceptance tests](../testing/acceptance-tests.md).

## Functional requirements

| ID | Requirement | Implementation | Status |
|---|---|---|---|
| FR1 | **Compartment status.** Detect and show each compartment as empty, occupied, expired or faulty. | Firmware state machine (`firmware/src/locker/controller.c`) publishes telemetry every 5 s; web shows it on `/` | Done |
| FR2 | **Automatic deposit.** The shipper enters the recipient on the web; the system picks an empty compartment and unlocks it. | `POST /api/v1/packages/deposit` → deposit command over MQTT | Done |
| FR3 | **Dual-sensor parcel detection.** A magnetic switch reports the door; an infrared sensor reports the parcel. | Both read through a 74HC165 shift register; state changes require both | Done (simulated) |
| FR4 | **Code generation and delivery.** Generate a random six-digit one-time code and send it to the recipient. | Generated only after the device reports OCCUPIED; delivered by email (SMTP) | Partial: email only, tested with Mailpit |
| FR5 | **Keypad pickup.** Enter the code on the 4×4 keypad; the correct compartment opens if valid. | Device sends `access_request`; backend verifies and answers with a bound grant | Done |
| FR6 | **Code invalidation after pickup.** When the parcel is gone and the door closed, invalidate the code and mark the compartment empty. | Code consumed at reservation; shipment completes on the physical transition to EMPTY | Done |
| FR7 | **Emergency open.** An administrator can force any compartment open. | `POST /api/v1/lockers/{id}/force-open` → `admin_open` command | Done; see [known issue 2](../operations/troubleshooting.md#admin-open-compartment-turns-fault) |

## Non-functional requirements

| ID | Criterion | Target | Verification | Status |
|---|---|---|---|---|
| NFR1 | Unlock latency | Lock energised < 1.5 s after the last correct key; held 3 s, then relocks | Log `millis()` from last key to lock pin; 20 runs, take the maximum | Partial: 3 s pulse implemented (`LOCKER_LOCK_MS`), latency not measured on hardware |
| NFR2 | Brute-force protection | 3 wrong codes in a row → keypad locked 120 s, buzzer 5 s, administrator alerted within 5 s | Enter 3 wrong codes; compare event time with alert time; try during the 120 s | Partial: lockout and buzzer done; the admin alert function exists but is not wired |
| NFR3 | Backup power | On mains loss the battery powers the locker without an ESP32 reset, for ≥ 3 h | Unplug the adapter while running; read `esp_reset_reason()` and uptime | Open: needs hardware |
| NFR4 | Code security | Exactly six random digits; unique among pending codes of the locker; single use; expires after 24 h; stored only as HMAC | Reuse a consumed code; shorten expiry to test; inspect the database | Done |
| NFR5 | Reliability | 7 days continuous; ≥ 90 % successful openings over ≥ 50 correct codes; no hang (watchdog, reconnect) | Backend log of every opening; ESP32 uptime and reset count; summary after 7 days | Open: needs hardware |

## Constraints

- One backend instance serves one locker device (`DEFAULT_DEVICE_ID`), with one Uvicorn worker.
- The device must have synchronized UTC time to send authorization requests.
- The design assumes a building with Wi-Fi coverage and mains power at the locker.
