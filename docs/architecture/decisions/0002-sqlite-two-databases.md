# 0002. SQLite, with separate application and device databases

- Status: Accepted, extended by [0007](0007-optional-postgresql.md)
- Date: 2026-11

## Context

The project needs persistent storage for accounts and the digital twin, and a strictly transactional
ledger for pickup codes: verifying and reserving a code must be atomic, retries must be idempotent and
stored codes must be useless without a separate key. The scale is one locker and a few users.

## Decision

- Use SQLite: no separate database server, enough for this scale.
- Keep two databases. `smart_locker.db` (SQLAlchemy) holds accounts, the twin, the device registry and
  logs. `data/device.sqlite3` (plain SQL, `BEGIN IMMEDIATE` transactions) holds shipments, digests,
  recipients, the delivery outbox, rate limits and processed events, with its HMAC key in
  `data/device.key`.

## Consequences

- The security-critical ledger is small, explicit and independent of the ORM.
- Two files plus a key must be backed up together.
- One writer process only; this matches [decision 0003](0003-single-device-backend.md).
- Moving to several lockers or several backend instances means migrating to PostgreSQL and merging the
  databases (planned).
