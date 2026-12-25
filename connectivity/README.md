# Connectivity

Everything that connects the components: email delivery and the interface contracts. The MQTT broker is
not part of the repository; set `MQTT_BROKER_HOST` in `backend/.env` to the broker you use.

| Directory | Contents |
|---|---|
| [`mail/`](mail/) | `mailpit.sh` / `mailpit.ps1`: Mailpit catches pickup-code emails in development (SMTP `127.0.0.1:1025`, inbox http://127.0.0.1:8025) |
| [`contracts/`](contracts/) | [`mqtt-protocol.md`](contracts/mqtt-protocol.md): the schema-v4 MQTT contract between firmware and backend |

The MQTT contract is implemented twice; change both together with the document:

- Firmware (C): `firmware/src/protocol/json.c`, fixtures in `firmware/tests/fixtures/*.json`
- Backend (Python): `backend/app/device/protocol.py`, `backend/app/device/handlers.py`

REST API for web and Android: `backend/API_DOCUMENTATION.md`.

```bash
connectivity/mail/mailpit.sh       # Mailpit in the foreground
```
