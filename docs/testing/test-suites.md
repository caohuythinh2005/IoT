# Test suites

`tools/dev.sh test` runs all automated tests: firmware, simulation, then backend. Everything runs on the PC;
no broker, Docker, hardware or Wokwi is needed, and no real email is sent.

## Firmware — `firmware/build.sh test`

CTest groups on the portable core with in-memory ports (`firmware/tests/`):

| Test | Covers |
|---|---|
| `locker_unit` | Physical workflow, shipment binding, durable replay across reboot, commit-before-actuation failure, bounded outbox |
| `protocol_unit` | Malformed JSON, direct pickup bypass, wrong request, orphan/late/stale grants, wrong shipment, local lockout, corrupt storage |
| `presentation_unit` | LCD content, masking, waiting for the server, pickup steps, offline/timeout/clock failures, device error |
| `keypad_unit` | Short clicks, repeated digits, holds, bounce, matrix ambiguity, all 16 keys through the portable filter |
| `repository_tools` | Module boundaries (no platform headers in the core), allowed files, no C++ or binaries, Python syntax |

## Simulation — `simulation/build.sh test`

CTest groups in `simulation/tests/`:

| Test | Covers |
|---|---|
| `simulator_integration` | The compiled PC simulator against the standalone authorization server: deposit, delivery, pickup, replay, completion, single use |
| `bridge_receiver` | Standalone receiver: event commit, deduplication and re-ACK, topic/device/schema checks |
| `bridge_authorization` | Standalone server: reservation and retry, restart, concurrent authorization across connections, rate limit, expiry, device mismatch, stale OCCUPIED |
| `wokwi_tools` | Wokwi diagram consistency; staging: partition offsets, SHA-256 manifest, oversize and tampered images, path traversal |

## Backend — `backend/tests/`

| Test | Covers |
|---|---|
| `test_authorization.py` | The production ledger: clock offset, delivery after commit and restart, lockout across restart, protocol validation, stale snapshots, single use and retry |
| `test_postgres.py` | The ledger cases again on PostgreSQL, plus two backends on one database. Skipped unless `TEST_POSTGRES_URL` is set, for example `postgresql://postgres@127.0.0.1:5432/test`; it only uses temporary schemas |
| `test_manage.py` | Password changes, and the API staying closed to the network with default credentials |
| `test_cabinet.py` | Cabinet layout validation and storage |
| `test_stats.py` | Daily statistics and connection failures |
| `test_mqtt.py` | Slow processing does not block the MQTT network thread |
| `test_email.py` | SMTP delivery with STARTTLS and login |
| `test_end_to_end.py` | A real loopback broker, the FastAPI app and the compiled simulator: login, deposit, delayed code delivery, keypad pickup, duplicate grant, physical completion, event ACK, code reuse rejected |

Run only the backend: `cd backend && .venv/bin/python -B -m unittest discover -s tests -v`.

## Web and Android

- `cd web && npm run build` checks the language files and types, then builds. There are no component tests.
- `cd android && ./gradlew :app:testDebugUnitTest` checks the compartment choice and layout rules; it needs the Android SDK.

## Full pipeline

`firmware/build.sh pipeline` cleans, builds and tests the core, then builds the ESP32 image, writing a
JSON report and logs to `firmware/build/validation/`.

## On-board smoke test

`firmware/build.sh smoke` needs a real ESP32 on USB and a 2.4 GHz network; it is not part of
`tools/dev.sh test`. It runs the production network code against a temporary broker: Wi-Fi, NTP, MQTT round
trips, reconnection and last will. See [`firmware/tests/smoke`](../../firmware/tests/smoke/README.md).

## What automated tests do not cover

Live Wi-Fi and Wokwi networking, broker ACLs, electrical timing, lock current, brown-out,
power loss during a flash write, sensor placement and long runs. These are covered by the
[acceptance tests](acceptance-tests.md).
