# Online pickup and migration

The integrated backend owns recipients, shipments, pickup-code generation,
authorization, expiry, rate limits, and delivery. Firmware owns the keypad,
physical compartment state, lock timing, and durable execution results. A code
is created only after the backend observes that a parcel was deposited. The
device never stores, generates, compares, or displays pickup codes.

The backend stores a keyed digest of each code in
`backend/data/device.sqlite3`. The matching key is in
`backend/data/device.key`; back up both files together. Undelivered recipient
codes are encrypted in the backend delivery outbox and removed after delivery.
With `DEMO_EMAIL=true`, delivery is printed in the backend terminal. Configure
SMTP and `DEMO_EMAIL=false` for actual email delivery. Do not expose demo output
to other users.

A code moves from ready to reserved in one SQLite transaction. Retrying the
same access request returns the same grant. A new request cannot reuse a
reserved code. The device accepts a grant only for its current request, device,
compartment, shipment, and deadline, then saves the result before pulsing the
lock. A duplicate committed grant can be acknowledged without reopening. The
backend marks pickup complete only after it receives the device's physical
transition to EMPTY.

If a grant times out or physical execution is uncertain, keep the reservation
and reconcile it through service. An absent ACK does not prove the lock stayed
closed. Do not automatically reissue the code or open a compartment later.

Firmware NVS snapshots are checksum validated. Valid v3 empty compartments
migrate to v4; v3 occupied compartments become EXPIRED for service because their
old local-demo codes are unknown to the backend. V4 occupied compartments keep
their shipment state after reboot, while interrupted operations become FAULT.
Late responses cannot create a new opening after reboot.

Existing backend SQLAlchemy package and OTP rows remain for data compatibility,
but the new device authorization ledger does not use them. Reconcile old parcels
before creating integrated shipments; do not copy plaintext legacy codes into
the new ledger.

See the [integration guide](integration.md) for the complete PC and Wokwi flows,
and the [MQTT contract](../connectivity/contracts/mqtt-protocol.md) for device messages. Flow sources:
[SVG](diagrams/online-pickup.svg) and [Mermaid](diagrams/online-pickup.mmd).
