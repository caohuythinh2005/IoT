# HTTP API (backend v2 / device schema v4)

Use `/docs` for interactive requests or import `postman/openapi.yaml`. Base path: `/api/v1`.

Get a token from the command line with `python3 tools/get_token.py shipper` (it asks for the password).

| Endpoint | Behavior |
|---|---|
| POST /auth/login | JSON username/password; returns bearer access_token |
| GET /auth/me | Current authenticated account |
| GET /lockers | Any user; latest observed physical state; not a guarantee of connectivity |
| GET /lockers/{slot_id} | Any user; latest observed compartment state |
| POST /packages/deposit | Shipper/admin; optional `slot_id`; returns 202 with shipment_id, command_id, slot_id, pending state |
| GET /cabinet, PUT /cabinet | Any user reads, admin replaces the cabinet layout (positions and inner sizes) |
| GET /packages/active | Shipper/admin; shipment lifecycle and recipient information; no OTP |
| GET /packages/{shipment_id} | Shipper/admin; one shipment in any state |
| GET /packages/commands/{command_id} | Shipper/admin; device result or unknown_or_pending |
| POST /lockers/{slot_id}/force-open | Admin; 202 service command, no assumed physical opening |
| GET /admin/device | Admin; device registry and last live heartbeat |
| GET /admin/connection | Admin; broker link state and device heartbeat age |
| GET /admin/stats | Admin; deposits, pickups, uncollected parcels and connection failures per day |
| GET /admin/logs | Admin HTTP operation logs |
| POST /packages/verify-otp | 409: pickup must originate at the device keypad |
| POST /admin/alarm | 501: command not supported by firmware |
| POST /admin/reset-lockout | 501: remote reset not supported by firmware |

Deposit JSON: `{"receiver_phone":"0987654321","receiver_email":"recipient@example.com"}`.
A recent live EMPTY snapshot and broker connection are required. Code delivery happens only after physical OCCUPIED confirmation, through the configured recipient channel. Accepted commands are not evidence that the door opened or a parcel was removed.

Existing frontend code must stop expecting an OTP or immediate OPEN state from the deposit response. It should show pending and refresh the twin/command result. See [integration](../docs/guides/end-to-end-walkthrough.md).
