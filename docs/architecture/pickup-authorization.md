# Pickup authorization

How a pickup code is issued, verified, consumed and, when something goes wrong, reconciled.
Rationale: [decision 0004](decisions/0004-server-owned-pickup-codes.md).

## Principles

- The backend owns recipients, shipments, code generation, authorization, expiry, rate limits and
  delivery. The firmware owns the keypad, physical state, lock timing and durable execution results.
- A code is created only after the backend observes that a parcel was physically deposited.
- The device never stores, generates, compares or displays a code.
- A grant is never evidence that a door opened. Only the reported physical transitions are.

## Issuing

1. The device reports the compartment OCCUPIED for a `pending` shipment.
2. The backend draws a six-digit code, rejecting any collision with active codes of the device.
3. It stores `HMAC-SHA256(device:shipment:code)` in `shipments.digest` with an expiry of
   `OTP_EXPIRE_HOURS` (24 h), and queues an encrypted delivery in the outbox.
4. The delivery task sends the email (or prints it when `DEMO_EMAIL=true`) and clears the payload.

## Verifying and consuming

1. The recipient types six digits and `#`. The device sends one `access_request` (operation `pickup`).
2. The backend checks the lockout, then compares the code with the digests of `ready` shipments in
   constant time.
3. On a match it moves the shipment from `ready` to `reserved` **in one database transaction**
   (`BEGIN IMMEDIATE` on SQLite, an advisory lock on PostgreSQL) and answers `granted`, bound to compartment, shipment and a deadline.
4. Retrying the same `request_id` returns the same answer from `access_cache`. A new request cannot
   reuse a reserved code.
5. The device checks the grant, saves the result, then pulses the lock. A duplicate committed grant is
   acknowledged without reopening.
6. The shipment completes only when the device reports the compartment EMPTY.

Wrong code: `denied`. Three consecutive failures: `locked` with `retry_after_ms`, for 120 s.

## Failure cases

| Case | Behaviour | Action |
|---|---|---|
| Device refuses the grant | The shipment returns to `ready`; the code can be typed again | None |
| Grant never acted on | After 30 s, if live telemetry still shows the compartment OCCUPIED, the shipment returns to `ready`. The grant has expired by then, so it cannot open the lock later | None |
| Device reboots during a pickup | Interrupted operation becomes FAULT; late grants cannot open | [Reconcile](../operations/data-and-migration.md#operator-reconciliation) |
| Deposit publish failed | HTTP 503 with IDs; the shipment is cancelled 30 s after live telemetry shows that the device does not hold it | Check the command result |
| Email sent twice after a crash | Same code twice; still single use | None |

The system never reissues a code or opens a compartment later by itself. Cases outside authorization are listed in
[exception handling](exception-handling.md).

Flow diagram sources: [Mermaid](../diagrams/online-pickup.mmd), [SVG](../diagrams/online-pickup.svg).
