# 0007. Optional PostgreSQL database shared by several backends

- Status: Accepted
- Date: 2026-12

## Context

Team members run the backend on their own computers against one real locker. With a SQLite file each, a
backend refuses codes issued by another one, and the fixed MQTT client ID makes the backends disconnect
each other.

## Decision

- SQLite stays the default. A PostgreSQL `DATABASE_URL` stores the application tables and the device
  ledger in one database.
- `backend/app/device/ledger.py` hides the difference between the engines. On PostgreSQL an advisory lock
  held for each write transaction keeps the one-writer rule of `BEGIN IMMEDIATE`.
- `MQTT_SHARED_GROUP` gives each backend its own client ID and uses MQTT shared subscriptions for
  requests, results and events. Every backend still receives the state and online topics.
- Pickup emails, log entries and administrator commands are claimed in the database, so they are
  handled once.

## Consequences

- All backends need the same `device.key`; a different key is refused at start-up.
- If a backend stops while sending a code, another one takes over after 60 seconds, which can send the
  same email twice in rare cases.
- Requests depend on the latency and availability of the database server.
- Each backend still serves a single device ([decision 0003](0003-single-device-backend.md)).
