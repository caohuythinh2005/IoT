# Testing and simulation

From the workspace root run `dev.bat test` for firmware and backend integration
tests. From `firmware/`, run build.bat test for native tests, or build.bat pipeline
for a fresh complete host/test/firmware/staging/hash pipeline. Reports/logs:
firmware/build/validation. CMake
requires Python >=3.11 and runs all tests; there are no silently skipped groups.

Eight CTest groups:

1. locker_unit: physical workflow, shipment binding, durable replay across reboot,
   commit-before-actuation failure and bounded outbox.
2. protocol_unit: malformed JSON, direct pickup bypass, wrong request, orphan/late
   and stale grants, wrong shipment, local lockout and corrupt storage.
3. presentation_unit: English online LCD, masking, server waiting, physical pickup
   steps, offline/timeout/clock failures and device error.
4. keypad_unit: short clicks, repeated digits, holds, bounce, matrix ambiguity and
   all 16 mappings using the actual portable filter.
5. locker_integration: starts the actual compiled C executable, forwards requests
   into actual Python Authorization, delivers replies/events, tests deposit/code
   delivery/pickup/replay/completion/single use, including a different selected view.
6. server_receiver: SQLite event commit, dedup/re-ACK and topic/device/schema checks.
7. repository_tools: nine cases for root layout, module boundaries, source syntax,
   Wokwi IDs and artifact offset/size/hash/path validation.
8. server_authorization: code reservation/retry, restart, concurrent authorization
   across separate DB connections, rate limit, expiry/device mismatch and stale
   OCCUPIED observations. Codes are not persisted in plaintext.

## Interactive PC demo

build.bat demo builds and runs the same C device with the same server, without
requiring MQTT, Docker, real electronics or Wokwi. It shows actual panel_render
output. Server recipient-delivery output is distinct from the device LCD.
Enter send, open 1, put 1, close 1; then key CODE#, open 1, take 1, close 1.
Wait for Ready for pickup before entering a code. offline/online change the link.

## Wokwi

Build firmware, run a broker and the backend, provision the MQTT endpoint, open
firmware/simulation/hardware in VS Code and start Wokwi. Normal pickup requires the server;
LCD no longer shows Demo code. The simulation has no moving door: use DOOR and
PARCEL switches. See [integration](integration.md) for networking and provisioning.
The standalone receiver.py is only for independent firmware tests; never run it
alongside the integrated backend for the same device.

## Acceptance beyond native tests

Live Wokwi networking, TLS/broker credentials/ACLs and real peripheral timing must
be exercised separately. Measure lock cutoff/current/flyback, debounce and sensor
placement, brownout/watchdog, power transfer and flash exhaustion. Test delayed,
dropped and reordered responses, key input under load, queue limits and long runs.
A successful server grant is not proof of a door opening or a parcel being removed.
