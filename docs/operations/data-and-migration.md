# Data and migration

## What to back up

| Files | Contents | Note |
|---|---|---|
| `backend/smart_locker.db` | Accounts, digital twin, device registry, logs | |
| `backend/data/device.sqlite3` + `backend/data/device.key` | Shipments, code digests, outbox, limits | Always together: digests are useless without the key, and the key alone reveals nothing |
| PostgreSQL database (if used) + `backend/data/device.key` | All of the above | `pg_dump` or the provider's backups. `clean-db` and `reset_data.py` do not touch it |
| Device NVS | Compartment states, event queue, command results | Lives on the board |

`tools/reset_data.py` writes a timestamped backup of both databases to `backend/data/backups/` before it
deletes anything.

## Resetting

| Command | Effect |
|---|---|
| `tools/stack.sh clean-db` | Delete both databases; the backend recreates and seeds them on start |
| `backend/.venv/bin/python tools/reset_data.py --dry-run` | Show what would be deleted |
| `backend/.venv/bin/python tools/reset_data.py --yes` | Empty every table except `users`, recreate baseline rows, empty the device ledger; `device.key` stays |

Restart the backend afterwards for a completely clean state.

## Operator reconciliation

The backend releases a deposit or a pickup grant that the cabinet never acted on
([exception handling](../architecture/exception-handling.md)). The cases below need a person at the cabinet.

| Situation | How it shows | Procedure |
|---|---|---|
| Shipment stays `pending` or `reserved` | No live telemetry, so nothing can be released | Restore the connection first, then check `GET /packages/{shipment_id}` again |
| Compartment `FAULT` | Web shows FAULT; shipment `fault` | Inspect the sensors and the door, then close it. Force-open the compartment, remove any parcel and close the door: it returns to `EMPTY` and the shipment is cancelled |
| Parcel left too long | Compartment `OCCUPIED` past the code expiry | Admin force-open, remove, close; the compartment returns to EMPTY |

Never copy a code into the database, reissue a code by hand, or open a compartment later on the
strength of an old grant.

## Legacy data

- The legacy SQLAlchemy tables `package_records` and `security_state` are kept for compatibility and
  are not used for authorization. Do not copy their plaintext codes into the ledger.
- Firmware NVS v3 snapshots migrate to v4: empty compartments stay empty, occupied ones become EXPIRED
  because their old local codes are unknown to the backend. Reconcile them before new shipments.
- Old root build outputs, if present, are in `firmware/build/previous-root/`; do not run binaries from it.
