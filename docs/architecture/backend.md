# Backend

FastAPI service in `backend/`. It serves the REST API for the applications and is the MQTT gateway and
authorization server for one locker device.

## Structure

```text
backend/app/
  main.py                  App, lifespan (database init, MQTT start/stop), CORS, routers
  api/deps.py              Authentication and role dependencies (JWT bearer)
  api/routers/             auth, lockers, packages, cabinet, admin
  core/config.py           Settings from environment variables and backend/.env
  core/security.py         Password hashing (PBKDF2-HMAC-SHA256) and JWT (HS256)
  db/                      SQLAlchemy models, session, seeding of the application database
  device/protocol.py       Schema-v4 message validation (mirror of firmware/src/protocol/)
  device/mqtt.py           MQTT client: subscriptions, commands, responses
  device/handlers.py       Dispatch of incoming device messages
  device/authorization.py  Transactional device ledger: shipments, codes, limits, events
  manage.py                Command line: set passwords, check that the API may open to a network
  services/                Email delivery, statistics, cabinet layout, MQTT manager used by the routers
  schemas/                 Pydantic request and response models
backend/tests/             unittest suites, including the end-to-end test with the C firmware
backend/postman/           Postman collection and exported OpenAPI
```

## Runtime model

- **One process, one worker.** The lifespan hook initialises the databases and starts one MQTT client.
  Several workers would create several clients competing for the same device, so Uvicorn must run with
  exactly one worker.
- **One device.** `DEFAULT_DEVICE_ID` (default `smart-locker-01`) and `TOTAL_SLOTS` (from `config/cabinet.json`) configure the
  only locker this instance serves. See [decision 0003](decisions/0003-single-device-backend.md).
- **Threads.** The MQTT network loop runs in its own thread. Handlers write to the device ledger under a
  lock, and SQLite transactions use `BEGIN IMMEDIATE`, so verifying and reserving a code is atomic even
  across connections.
- **Clock offset.** The ledger measures the offset between the device clock and the server clock from
  telemetry and applies it to expiry checks, so a slow simulated clock (Wokwi) still works.

## Two databases

| Database | Access | Purpose |
|---|---|---|
| `backend/smart_locker.db` | SQLAlchemy ORM | Accounts, digital twin of compartments, device registry, system logs |
| `backend/data/device.sqlite3` with `data/device.key` | `sqlite3` with SQL | Shipments, code digests, recipients, delivery outbox, rate limits, processed events and results |

With a PostgreSQL `DATABASE_URL` both sets of tables live in that one database, and several backends can
share it. Details: [data model](data-model.md). Rationale: [decision 0002](decisions/0002-sqlite-two-databases.md)
and [decision 0007](decisions/0007-optional-postgresql.md).

## Incoming device messages

| Topic | Handling |
|---|---|
| `/state` | Validate; update the digital twin and the snapshot used for allocation; update the clock offset |
| `/events` | Deduplicate by `event_id`, commit, then publish `/event_ack`. A transition to OCCUPIED issues the code; a transition to EMPTY completes the shipment |
| `/auth_request` | Verify against the ledger and answer on `/auth_response`. Answers are cached per request so retries get the same answer. The payload is never logged |
| `/ack` | Store the command result for `GET /packages/commands/{id}` |
| `/online` | Device online or offline (last will) |

## Code delivery

When the device confirms a parcel, the backend generates a six-digit code with `secrets.randbelow`,
rejects a collision with any other active code of the device, stores only the HMAC and queues the
message in the `deliveries` outbox. A background task sends pending deliveries over SMTP and marks them
sent. Failed deliveries are retried with growing delays, up to 2 minutes. With `DEMO_EMAIL=true` the message is
printed to the backend log instead.

A crash between sending and marking can deliver the same email twice. It can never authorize a second
pickup.

## Error semantics

| Situation | HTTP | Meaning |
|---|---|---|
| No recent live snapshot with an empty compartment | 409 | The message gives the reason: cabinet disconnected, or why each compartment is unavailable |
| Forced opening while the cabinet is disconnected | 503 | No command was sent |
| Broker disconnected | 503 | Nothing was sent |
| Publish failed after the reservation | 503 with `shipment_id` and `command_id` | Delivery uncertain: reconcile, do not retry blindly |
| Remote pickup (`POST /packages/verify-otp`) | 409 | Pickup happens only at the keypad |
| Unsupported device command (`/admin/alarm`, `/admin/reset-lockout`) | 501 | Firmware has no such command |
