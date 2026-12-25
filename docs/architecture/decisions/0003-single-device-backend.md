# 0003. One backend instance serves one locker device

- Status: Accepted, extended by [0007](0007-optional-postgresql.md)
- Date: 2026-11

## Context

The project builds one cabinet. Supporting many devices needs device-scoped API routes, database keys,
broker ACLs and allocation, which is not needed for the first version.

## Decision

A backend instance serves exactly one device, configured by `DEFAULT_DEVICE_ID` and `TOTAL_SLOTS`, and
runs as one process with one Uvicorn worker that owns one MQTT client.

## Consequences

- Simple routes (`/lockers/{slot_id}`) and tables keyed by compartment number.
- The backend cannot be scaled horizontally; a second worker would compete for the device.
- Multi-locker support requires device-scoped APIs and data before deployment.
