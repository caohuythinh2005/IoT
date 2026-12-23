# State machines

## Compartment (device)

Implemented in `firmware/src/locker/controller.c`; states in `firmware/include/locker/types.h`.
The device reports the state in telemetry and in `state_changed` events.

```mermaid
stateDiagram-v2
  [*] --> EMPTY
  EMPTY --> DEPOSITING: deposit command (door closed, no parcel)
  DEPOSITING --> OCCUPIED: door opened, parcel present, door closed
  OCCUPIED --> PICKING_UP: pickup grant (door closed)
  PICKING_UP --> EMPTY: door opened, parcel absent, door closed
  EMPTY --> ADMIN_OPEN: admin_open
  OCCUPIED --> ADMIN_OPEN: admin_open
  EXPIRED --> ADMIN_OPEN: admin_open
  ADMIN_OPEN --> EMPTY: door opened and closed, no parcel
  ADMIN_OPEN --> EXPIRED: door opened and closed, parcel present
  DEPOSITING --> FAULT: action window elapsed
  PICKING_UP --> FAULT: action window elapsed
  ADMIN_OPEN --> FAULT: action window elapsed
  EMPTY --> FAULT: door open or parcel present
  OCCUPIED --> FAULT: door open
  EXPIRED --> FAULT: door open
  FAULT --> EMPTY: reset_empty (door closed, no parcel)
  EXPIRED --> EMPTY: reset_empty (door closed, no parcel)
```

| State | Meaning | Lock |
|---|---|---|
| `EMPTY` | Free, door closed, no parcel | Locked |
| `DEPOSITING` | Unlocked for a shipper; waiting for open → parcel → close | Pulse, then locked |
| `OCCUPIED` | Parcel inside, bound to a shipment | Locked |
| `PICKING_UP` | Unlocked for a recipient; waiting for open → no parcel → close | Pulse, then locked |
| `EXPIRED` | Parcel inside that is no longer collectable by code (migrated or after admin open) | Locked |
| `ADMIN_OPEN` | Unlocked by an administrator | Pulse, then locked |
| `FAULT` | Sensor invariant broken, or an operation did not finish in the action window | Locked |
| `UNKNOWN` | Web only: no telemetry received yet | — |

Rules:

- Only one lock pulse runs at a time across all compartments.
- A door operation (`DEPOSITING`, `PICKING_UP`, `ADMIN_OPEN`) that does not complete within
  `LOCKER_ACTION_MS` becomes `FAULT` (60 s default, 300 s in the ESP32 build).
- Invariants are checked on every tick: an `EMPTY` compartment must be closed and empty; an `OCCUPIED`
  or `EXPIRED` compartment must be closed.
- `reset_empty` only succeeds when the door is closed and no parcel is detected.
- The door is read continuously; the parcel sensor is sampled every `LOCKER_PARCEL_OPEN_MS` (3 s)
  while the door is open and every `LOCKER_PARCEL_CLOSED_MS` (20 s) while it is shut, plus once
  `LOCKER_PARCEL_SETTLE_MS` (0.5 s) after the door shuts. An operation completes on that fresh sample;
  if it does not show the expected result, the compartment stays busy until a later sample does, the
  door is opened again, or the action window ends.
- The parcel sensor is ignored in `OCCUPIED` and `EXPIRED` (an opened door is still a fault at once)
  and during pickup until the door is shut again, where it only checks that nothing was left.
- If something was left, the compartment stays `PICKING_UP` and the lock releases for `LOCKER_LOCK_MS`
  every `LOCKER_REOPEN_MS` (10 s), with no code, until it is taken out or the action window ends
  (then `FAULT`, locked).

## Keypad lockout (device and backend)

After `LOCKER_MAX_ATTEMPTS` (3) consecutive wrong codes, the keypad is blocked for `LOCKER_BLOCK_MS`
(120 s) and the buzzer sounds for `LOCKER_ALARM_MS` (5 s). The backend enforces the same limit
(`MAX_FAILED_ATTEMPTS`, `LOCKOUT_SECONDS`) and answers `locked` with `retry_after_ms`. A successful
pickup resets the counter.

## Shipment (backend)

See [shipment lifecycle](../architecture/data-model.md#shipment-lifecycle).
