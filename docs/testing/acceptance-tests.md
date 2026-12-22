# Acceptance tests

Procedures to verify the [non-functional requirements](../overview/requirements.md#non-functional-requirements)
on the physical locker. Record every run in a table (date, firmware commit, result, notes) and keep
the logs.

## NFR1 — unlock latency

**Target:** lock energised < 1.5 s after the last correct key; held 3 s, then relocked.

1. Add a temporary log of `esp_timer_get_time()` when `#` is accepted and when the lock GPIO goes high.
2. Run 20 pickups with valid codes.
3. Record each latency; the maximum must be < 1.5 s. Measure the pulse length with a logic analyser or
   oscilloscope on the MOSFET gate: 3 s ± 50 ms.

## NFR2 — brute-force protection

**Target:** 3 wrong codes → keypad locked 120 s, buzzer 5 s, administrator alerted within 5 s.

1. Note the time, enter 3 wrong codes.
2. Check: buzzer sounds ~5 s; further keys are refused; the backend answers `locked`.
3. Try a correct code at 60 s (refused) and after 120 s (accepted).
4. Compare the lockout event time with the alert email time (≤ 5 s). *Requires the alert to be wired.*

## NFR3 — backup power

**Target:** on mains loss the locker runs from the battery without resetting, for at least 3 h.

1. Run normally for 10 min; note uptime.
2. Unplug the 12 V adapter.
3. Check the ESP32 did not reset (`esp_reset_reason()`, uptime keeps counting) and telemetry continues.
   Router and server need backup power too for the system to stay online.
4. Leave on battery; record the time until the first failure (≥ 3 h). Perform at least one deposit and
   pickup during the test.

## NFR4 — code security

**Target:** six random digits, unique among active codes, single use, 24 h expiry, stored as HMAC only.

1. Complete a pickup, then type the same code again: denied.
2. Set `OTP_EXPIRE_HOURS` to a short value in a test environment; wait; the code is denied.
3. Inspect `backend/data/device.sqlite3`: `shipments.digest` holds hashes; no column holds a code.
4. Search backend logs (`DEMO_EMAIL=false`) for the code: not present.

## NFR5 — reliability

**Target:** 7 days continuous; ≥ 90 % successful openings over ≥ 50 valid codes; no hang.

1. Run the locker for 7 days on the production configuration.
2. Perform at least 50 deposit/pickup cycles spread over the period.
3. From backend logs, count successful and failed openings; from telemetry, record uptime and the number
   of resets with their reasons.
4. Pass: ≥ 90 % success, no manual reboot needed, every disconnect recovered automatically.

## Electrical and mechanical checks

| Check | Pass |
|---|---|
| Lock current per coil at 12 V | Within MOSFET and adapter ratings; only one lock at a time |
| Flyback diode present | No reset or glitch on the ESP32 when a lock releases |
| Sensor placement | 50 insert/remove cycles per compartment, no false readings |
| Door switch gap | Reliable at < 10 mm |
| Keypad | All keys, 100 presses each, no double or missed keys |
