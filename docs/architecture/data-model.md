# Data model

The backend keeps two SQLite databases with different jobs. Back up each database together with the
files listed next to it. With a PostgreSQL `DATABASE_URL`, all tables below live in that one database.

## Application database — `backend/smart_locker.db`

Managed by SQLAlchemy (`backend/app/db/models.py`).

| Table | Key columns | Purpose |
|---|---|---|
| `users` | `username` (unique), `hashed_password`, `role` (`admin` or `shipper`) | Accounts. Passwords are PBKDF2-HMAC-SHA256 hashes |
| `locker_slots` | `slot_id` (1 to `TOTAL_SLOTS`), `status`, `door`, `lock`, `package`, `vbat`, `rssi`, `last_update` | Digital twin: the latest observed state of each compartment |
| `device_registry` | `device_id`, `fw_ver`, `total_slots`, `ip`, `mac`, `last_heartbeat` | The locker device and its last live heartbeat |
| `cabinet_config` | `id` (always 1), `layout` (JSON), `updated_at`, `updated_by` | Cabinet layout: compartment positions and inner sizes, validated by `app/services/cabinet.py`. Absent until an admin saves one; the 4-compartment default is used meanwhile |
| `system_logs` | `timestamp`, `event_type`, `slot_id`, `details` | Operation log shown on `/admin/logs`. Connectivity events (`DEVICE_ONLINE`, `DEVICE_OFFLINE`, `BROKER_DISCONNECTED`, `BROKER_CONNECT_FAILED`) feed the statistics |
| `package_records`, `security_state` | — | Legacy tables kept for data compatibility; no longer used for authorization |

New databases are seeded with the development accounts `shipper` / `shipper123` and `admin` / `admin123`.
Change them before any deployment.

## Device ledger — `backend/data/device.sqlite3` + `backend/data/device.key`

Managed with SQL in `backend/app/device/authorization.py`; tables are created by `backend/app/device/ledger.py`. `device.key` holds the 32-byte HMAC key,
created on first start. Without the key, stored digests cannot be verified: back up both files together.

| Table | Columns | Purpose |
|---|---|---|
| `shipments` | `shipment` (PK), `device`, `slot`, `state`, `digest`, `expires`, `command` | One row per shipment. `digest` is HMAC-SHA256 of `device:shipment:code`. A unique index allows only one active shipment per compartment |
| `recipients` | `shipment`, `phone`, `email` | Recipient of each shipment |
| `deliveries` | `shipment`, `payload`, `sent` | Outbox of code emails. The payload (which contains the code) is encrypted with a key derived from `device.key` and cleared once sent |
| `access_limits` | `device`, `failures`, `blocked_until` | Consecutive wrong codes and lockout deadline |
| `access_cache` | `device`, `request`, `fingerprint`, `response` | Answer per `request_id`, so retries get the identical answer |
| `auth_snapshots` | `device`, `payload` | Latest telemetry used for allocation |
| `device_events` | `event_id`, `payload` | Events already committed (deduplication) |
| `device_results` | `command`, `payload` | Command results reported by the device |
| `device_status` | `device`, `online` | Last connection status, so that several backends log a change once |
| `admin_commands` | `command`, `slot` | Openings an administrator asked for, until the device answers |
| `delivery_claims` | `shipment`, `owner`, `until` | PostgreSQL only: which backend is sending a pickup code |
| `ledger_key` | `id`, `fingerprint` | PostgreSQL only: fingerprint of `device.key`, to refuse a backend with another key |
| `shipment_history` | `shipment`, `device`, `slot`, `state`, `at` | Append-only state changes, written by database triggers on `shipments`; source of `/admin/stats`. Shipments created before the table existed have no history |

## Shipment lifecycle

```mermaid
stateDiagram-v2
  [*] --> pending: deposit command issued
  pending --> ready: device reports OCCUPIED → code generated and queued
  pending --> cancelled: device rejects the deposit command
  ready --> reserved: correct code at the keypad (grant issued)
  reserved --> opening: device reports PICKING_UP
  opening --> completed: device reports EMPTY
  reserved --> completed: device reports EMPTY
  pending --> fault: device reports FAULT
  ready --> fault: device reports FAULT
  reserved --> fault: device reports FAULT
  opening --> fault: device reports FAULT
  pending --> cancelled: device never takes up the deposit (30 s)
  reserved --> ready: grant refused, or unused for 30 s
  opening --> ready: forced opening whose door never moved
  pending --> cancelled: administrator opened the door
  ready --> cancelled: administrator opened the door
  reserved --> cancelled: administrator opened the door
  opening --> cancelled: administrator opened the door
  fault --> cancelled: administrator opened the door
  completed --> [*]
  cancelled --> [*]
```

| State | Meaning | Code usable? |
|---|---|---|
| `pending` | Waiting for the shipper to put the parcel in | No code yet |
| `ready` | Code generated and queued for delivery | Yes, until `expires` (24 h) |
| `reserved` | Code accepted; grant sent to the device | No. Returns to `ready` if the device refuses the grant or does not act on it within 30 s |
| `opening` | Device is executing the pickup | No |
| `completed` | Parcel collected | No |
| `cancelled` | Deposit refused or never taken up by the device, or an administrator opened the door | No |
| `fault` | The compartment reported FAULT during the shipment | No; needs reconciliation |

`GET /packages/active` hides `completed` and `cancelled`; `fault` stays visible. A `fault` needs
[reconciliation](../operations/data-and-migration.md#operator-reconciliation).

## Device storage (NVS)

The firmware keeps its own durable state in ESP32 NVS (format v4, versioned and checksummed):
compartment states, shipment bindings, the event queue (32 events) and a cache of 16 command results.
See [firmware](firmware.md#durability-and-physical-completion).
