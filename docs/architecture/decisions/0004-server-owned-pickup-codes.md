# 0004. The server owns pickup codes

- Status: Accepted
- Date: 2026-11

## Context

An earlier version generated and checked codes on the device. That made codes readable from flash,
hard to deliver, impossible to revoke remotely, and tied to a single device's storage.

## Decision

- The backend generates a code only after the device reports the parcel inside, stores only an HMAC with
  a separate key, delivers it, and verifies it.
- The device forwards the typed code once per attempt in an `access_request` and opens only on a grant
  bound to device, request, compartment, shipment and deadline.
- A code is consumed (reserved) in the same transaction that grants it.

## Consequences

- Codes never rest on the device and never appear in telemetry or logs.
- Pickup needs the backend online; offline pickup (hashes cached on the device) is future work.
- Uncertain cases (timeouts, missing ACKs, reboots) leave the code consumed and require operator
  reconciliation rather than automatic reissue.
