# REST API

Base URL: `http://127.0.0.1:8000/api/v1` in development. Interactive documentation (OpenAPI/Swagger) is
served at `http://127.0.0.1:8000/docs`. `tools/token.sh shipper` prints a token for command-line use. A Postman collection is in `backend/postman/`.

## Authentication

1. `POST /auth/login` with a username and password returns a JWT.
2. Send it on every other call: `Authorization: Bearer <access_token>`.
3. Tokens use HS256 and expire after 1 day (`ACCESS_TOKEN_EXPIRE_MINUTES`).

| Role | Can call |
|---|---|
| `shipper` | Compartments, cabinet layout, deposit, shipments, command results |
| `admin` | Everything a shipper can, plus forced opening, cabinet layout changes, device, connection, statistics and logs |

Errors: `401` for a missing, invalid or expired token; `403` for a role that is not allowed.

## Endpoints

| Method | Path | Auth | Success | Description |
|---|---|---|---|---|
| POST | `/auth/login` | — | 200 | Sign in |
| GET | `/auth/me` | any | 200 | Current account |
| GET | `/lockers` | any | 200 | Latest observed state of every compartment |
| GET | `/lockers/{slot_id}` | any | 200 | Latest observed state of one compartment |
| POST | `/lockers/{slot_id}/force-open` | admin | 202 | Send an `admin_open` command |
| POST | `/packages/deposit` | shipper, admin | 202 | Request a deposit |
| GET | `/packages/active` | shipper, admin | 200 | Shipments not completed or cancelled |
| GET | `/packages/{shipment_id}` | shipper, admin | 200 | One shipment in any state |
| GET | `/packages/commands/{command_id}` | shipper, admin | 200 | Device result of a command |
| GET | `/cabinet` | any | 200 | Cabinet layout: compartment positions and inner sizes |
| PUT | `/cabinet` | admin | 200 | Replace the cabinet layout |
| GET | `/admin/device` | admin | 200 | Device registry entry |
| GET | `/admin/connection` | admin | 200 | Broker link and device heartbeat age |
| GET | `/admin/stats` | admin | 200 | Deposits, pickups, uncollected parcels and connection failures per day |
| GET | `/admin/logs?limit=50` | admin | 200 | System logs, newest first (`limit` 1–500) |
| POST | `/packages/verify-otp` | — | 409 | Deprecated: pickup happens only at the keypad |
| POST | `/admin/alarm` | admin | 501 | Deprecated: not supported by the firmware |
| POST | `/admin/reset-lockout` | admin | 501 | Deprecated: wait for the lockout to expire |

## Requests and responses

### `POST /auth/login`

```json
{"username": "shipper", "password": "shipper123"}
```

```json
{"access_token": "eyJ...", "token_type": "bearer", "role": "shipper", "username": "shipper"}
```

`401` on wrong credentials.

### `GET /lockers`

```json
[
  {"slot_id": 1, "status": "EMPTY", "door": "CLOSED", "lock": "LOCKED", "package": false,
   "vbat": 12.0, "rssi": -60, "last_update": 1766332800}
]
```

`status` is a compartment state (see [state machines](state-machines.md)). `last_update` is epoch
seconds. The data is the latest observation and does not guarantee the device is connected.

### `POST /packages/deposit`

```json
{"receiver_phone": "0987654321", "receiver_email": "recipient@example.com", "slot_id": 2}
```

| Field | Rules |
|---|---|
| `receiver_phone` | Required, 1–32 characters |
| `receiver_email` | Required unless `DEVICE_DEMO_DEPOSIT=true`; valid email, ≤ 254 characters |
| `slot_id` | Optional. A compartment of the configured cabinet; omitted = first free configured compartment |

`202 Accepted`:

```json
{"message": "Deposit requested; waiting for the device", "slot_id": 2,
 "shipment_id": "…", "command_id": "…", "state": "pending"}
```

The response contains no code and does not mean the door opened. Follow `GET /packages/active` and
`GET /packages/commands/{command_id}`.

| Status | Cause | What to do |
|---|---|---|
| 409 | Cabinet disconnected, or no free compartment in a recent live snapshot; `detail` gives the reason | Check the device is online, or free a compartment |
| 422 | Email missing or invalid, or `slot_id` not in the cabinet layout | Fix the input |
| 503 `MQTT broker is unavailable` | Broker down; nothing was sent | Retry later |
| 503 with `shipment_id`, `command_id` | Publish failed after the reservation; delivery uncertain | Do not retry blindly; reconcile |

### `GET /packages/active`

List of shipments with `shipment_id`, `slot_id`, `state`, `expires_at`, `receiver_phone`, `receiver_email` and
`delivery_overdue` (the code is still unsent after 5 minutes). Never contains a code.
States: [shipment lifecycle](../architecture/data-model.md#shipment-lifecycle).

### `GET /packages/{shipment_id}`

One shipment with the same fields, also after it is `completed` or `cancelled`. `404` if it does not exist.

### `GET /packages/commands/{command_id}`

The device's `command_result` (`id`, `result`, `locker`, `replay`), or
`{"id": "…", "result": "unknown_or_pending"}`. `accepted` means the device took the command; the
physical outcome arrives through the compartment state.

### `POST /lockers/{slot_id}/force-open`

```json
{"reason": "Parcel left for more than 3 days"}
```

`reason` is optional (≤ 300 characters) and is written to the system log. `202` with `command_id`;
`404` for an unknown compartment; `503` when the cabinet or the broker is disconnected.

### `GET /cabinet`, `PUT /cabinet`

Describes how the compartments are arranged and their inner size, so the web app can draw the cabinet
and pick a compartment that fits an item. Without a saved layout the 4-compartment variant
(`hardware/variants/tu-4-ngan`) is returned.

```json
{"name": "Tủ 4 ngăn", "variant": "tu-4-ngan", "rows": 2, "columns": 2, "control_column": "right",
 "compartments": [{"slot_id": 1, "row": 0, "col": 0, "row_span": 1, "col_span": 1,
                   "width_mm": 195, "height_mm": 362.5, "depth_mm": 385}],
 "updated_at": null, "updated_by": null}
```

`PUT` takes the same body without `updated_*` and returns `422` when compartment numbers repeat or
exceed `TOTAL_SLOTS`, a compartment lies outside the grid, or two compartments overlap. Rows and
columns are 0-based. Each save is logged as `CABINET_UPDATED`.

### `GET /admin/connection`

```json
{"broker_host": "127.0.0.1", "broker_port": 1883, "broker_tls": false, "mqtt_connected": true,
 "device_id": "smart-locker-01", "schema_version": 4, "last_heartbeat": "2026-12-22T00:09:44",
 "heartbeat_age_s": 1, "device_online": true}
```

`device_online` is true when the last heartbeat is at most 1.5 × `DEVICE_SNAPSHOT_MAX_AGE` old.

### `GET /admin/stats?days=30&tz_minutes=420`

`days` (1–366, default 30) is the number of local calendar days ending today; `tz_minutes`
(−720…840, default 0) is the caller's UTC offset, so days follow the browser's time zone.

```json
{"generated_at": "2026-12-23T13:00:00Z", "days": 30,
 "today": {"deposits": 2, "pickups": 0, "uncollected": 0, "cancelled": 0, "faults": 0,
           "connection_failures": 0, "avg_pickup_minutes": 95.0},
 "month": {"...": "same fields, from the 1st of this month"},
 "range": {"...": "same fields, over the requested days"},
 "uncollected_now": 2,
 "daily": [{"date": "2026-12-23", "deposits": 2, "pickups": 0, "uncollected": 0, "faults": 0,
            "connection_failures": 0}],
 "by_slot": [{"slot_id": 1, "deposits": 52}],
 "recent_connection_events": [{"timestamp": "2026-12-23T08:02:00Z", "event_type": "DEVICE_OFFLINE",
                               "details": "smart-locker-01"}]}
```

- A deposit counts when its shipment becomes `ready` (parcel detected), a pickup when it becomes
  `completed`; both come from `shipment_history` in the device ledger.
- `uncollected` is a parcel still in `ready` whose code has expired, counted on the expiry day.
- `connection_failures` counts `DEVICE_OFFLINE`, `BROKER_DISCONNECTED` and
  `BROKER_CONNECT_FAILED` in `system_logs` (one per outage, not per reconnect attempt).
- `avg_pickup_minutes` is the mean time from `ready` to `completed`, or `null`.

## Conventions

- JSON bodies, UTF-8.
- Device times (`last_update`, `expires_at`) are epoch seconds; server times (`last_heartbeat`, log
  `timestamp`) are ISO 8601 UTC.
- Asynchronous operations return `202` with an ID to poll.
- Breaking changes need a new path or API version and a matching update of `web/` in the same pull request.
