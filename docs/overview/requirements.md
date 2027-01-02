# Requirements

Status legend: **Done** — implemented and checked by automated tests, on the real one-compartment cabinet, or
both; **Open** — not implemented. Results of the runs on 25 December 2026 are in the
[final report](../report/final/NhomT3M_Report.pdf); see also [acceptance tests](../testing/acceptance-tests.md).

## Functional requirements

| ID | Requirement | Implementation | Status |
|---|---|---|---|
| FR1 | **Compartment status.** Detect and show each compartment as empty, occupied, expired or faulty. | Firmware state machine (`firmware/src/locker/controller.c`) publishes telemetry every 5 s; web shows it on `/` | Done |
| FR2 | **Automatic deposit.** The shipper enters the recipient on the web or in the Android app; the system picks an empty compartment and unlocks it. | `POST /api/v1/packages/deposit` → deposit command over MQTT | Done |
| FR3 | **Dual-sensor parcel detection.** A magnetic switch reports the door; an infrared sensor reports the parcel. | Both read through a 74HC165 shift register; state changes require both | Done |
| FR4 | **Code generation and delivery.** Generate a random six-digit one-time code and send it to the recipient. | Generated only after the device reports OCCUPIED; delivered by email (SMTP) | Done: email through Gmail |
| FR5 | **Keypad pickup.** Enter the code on the 4×4 keypad; the correct compartment opens if valid. | Device sends `access_request`; backend verifies and answers with a bound grant | Done |
| FR6 | **Code invalidation after pickup.** When the parcel is gone and the door closed, invalidate the code and mark the compartment empty. | Code consumed at reservation; shipment completes on the physical transition to EMPTY | Done |
| FR7 | **Emergency open.** An administrator can force any compartment open. | `POST /api/v1/lockers/{id}/force-open` → `admin_open` command | Done; see [exception handling](../architecture/exception-handling.md#forced-opening) |

## Non-functional requirements

| ID | Criterion | Target | Verification | Status |
|---|---|---|---|---|
| NFR1 | Unlock latency | Lock energised < 3 s after a correct code; held 3 s, then relocks | Video of the LCD from "verifying" to "open" | Done: about 2.9 s, one measurement |
| NFR2 | Brute-force protection | 3 wrong codes in a row → keypad locked 120 s, buzzer 5 s, administrator alerted within 1 minute | Enter 3 wrong codes; compare event time with alert time | Done: alert email received in the same minute |
| NFR3 | Self-recovery | Reconnects within 60 s after losing the connection; restores compartments and shipments after a power cycle | Connection log; restart tests | Done: 15 of 15 reconnections, longest 57 s; restore covered by automated tests |
| NFR4 | Code security | Exactly six random digits; unique among pending codes of the locker; single use; expires after 24 h; stored only as HMAC | Reuse a consumed code; shorten expiry to test; inspect the database | Done |
| NFR5 | Reliability | 8 hours continuous; ≥ 90 % successful openings over ≥ 30 codes | Manual run, counted by hand | Done: about 28 of 30 |

The targets of NFR1, NFR2, NFR3 and NFR5 were changed from the original proposal (1.5 s; alert within 5 s; 3 hours
of backup power; 7 days and 50 codes). Backup power is **Open**.

## Constraints

- A backend serves one locker device (`DEFAULT_DEVICE_ID`) with one Uvicorn worker. Several backends can serve the
  same device when they share a PostgreSQL database ([decision 0007](../architecture/decisions/0007-optional-postgresql.md)).
- The device must have synchronized UTC time to send authorization requests.
- The design assumes a building with Wi-Fi coverage and mains power at the locker.
