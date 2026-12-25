# Architecture decision records

Each record states one decision, the context that led to it and its consequences. Records are not
edited after acceptance; a new record supersedes an old one.

| # | Decision | Status |
|---|---|---|
| [0001](0001-wifi-and-mqtt.md) | Wi-Fi and MQTT between the locker and the server | Accepted |
| [0002](0002-sqlite-two-databases.md) | SQLite, with separate application and device databases | Accepted, extended by 0007 |
| [0003](0003-single-device-backend.md) | One backend instance serves one locker device | Accepted, extended by 0007 |
| [0004](0004-server-owned-pickup-codes.md) | The server owns pickup codes; the device never sees them stored | Accepted |
| [0005](0005-single-repository.md) | One repository with one directory per component | Accepted |
| [0006](0006-separate-firmware-and-simulation.md) | Separate real-board firmware from simulation, sharing one core | Accepted |
| [0007](0007-optional-postgresql.md) | Optional PostgreSQL database shared by several backends | Accepted |

## Template

```markdown
# NNNN. Title

- Status: Proposed | Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
## Decision
## Consequences
```
