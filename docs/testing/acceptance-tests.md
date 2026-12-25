# Acceptance tests

Procedures to verify the [non-functional requirements](../overview/requirements.md#non-functional-requirements)
on the physical locker. Record every run in a table (date, firmware commit, result, notes) and keep
the logs. Results of 25 December 2026 are in [requirements](../overview/requirements.md#non-functional-requirements).

## NFR1 — unlock latency

**Target:** lock energised < 3 s after a correct code; held 3 s, then relocked.

1. Film the LCD while entering a valid code (30 frames per second is enough).
2. Count the frames from the "verifying" screen to the "open" screen. Repeat at least 20 times; the maximum must be < 3 s.
3. Measure the pulse on the MOSFET input with a logic analyser or oscilloscope: 3 s ± 50 ms.

## NFR2 — brute-force protection

**Target:** 3 wrong codes in a row → keypad locked 120 s, buzzer 5 s, administrator alerted within 1 minute.

1. Note the time, enter 3 wrong codes.
2. Check: buzzer sounds ~5 s; further keys are refused.
3. Try a correct code at 60 s (refused) and after 120 s (accepted).
4. Compare the time of the third wrong code with the arrival of the alert at `ADMIN_EMAIL`.

## NFR3 — self-recovery

**Target:** reconnects within 60 s after losing the connection; restores compartments and shipments after a power cycle.

1. Turn the access point off for a minute, then on. In `/admin/logs`, compare `DEVICE_OFFLINE` with the next
   `DEVICE_ONLINE`, and note when the network came back. Repeat at least 10 times.
2. With a parcel inside, unplug and reconnect the cabinet. The compartment must still be OCCUPIED and the code must work.
3. Unplug the cabinet during a deposit. After the restart the compartment must be in FAULT, not open.

## NFR4 — code security

**Target:** six random digits, unique among active codes, single use, 24 h expiry, stored as HMAC only.

1. Complete a pickup, then type the same code again: denied.
2. Set `OTP_EXPIRE_HOURS=1` in a test environment; wait; the code is denied.
3. Inspect the `shipments` table: `digest` holds hashes; no column holds a code.
4. Search backend logs (`DEMO_EMAIL=false`) for the code: not present.

## NFR5 — reliability

**Target:** 8 hours continuous; ≥ 90 % successful openings over ≥ 30 valid codes.

1. Run the cabinet for 8 hours on the deployment configuration.
2. Perform at least 30 deposit and pickup cycles spread over the period. Record the shipment ID and outcome of each.
3. From `/admin/logs`, record disconnections and faults.
4. Pass: ≥ 90 % success, no manual reboot, every disconnection recovered by itself.

## Extended tests

For a cabinet with backup power, or before unattended use:

| Test | Pass |
|---|---|
| Unplug the adapter while running on a UPS and battery | No reset; at least 3 h of operation with one deposit and pickup. The router needs backup power too |
| Run for 7 days with at least 50 pickups | ≥ 90 % success, no manual reboot |

## Electrical and mechanical checks

| Check | Pass |
|---|---|
| Lock current per coil at 12 V | Within MOSFET and adapter ratings; only one lock at a time |
| Flyback diode present | No reset or glitch on the ESP32 when a lock releases |
| Sensor placement | 50 insert/remove cycles per compartment, no false readings |
| Door switch gap | Reliable at < 10 mm |
| Keypad | All keys, 100 presses each, no double or missed keys |
