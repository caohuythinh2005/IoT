# Connectivity

Everything that connects the components: the MQTT broker, email delivery and the interface contracts.

| Directory | Contents |
|---|---|
| [`broker/`](broker/) | `local_broker.py`: loopback-only MQTT broker on `127.0.0.1:1883` for development. Production Mosquitto config, per-device ACLs and TLS 8883 go here |
| [`mail/`](mail/) | `mailpit.sh` / `mailpit.ps1`: Mailpit catches pickup-code emails in development (SMTP `127.0.0.1:1025`, inbox http://127.0.0.1:8025) |
| [`contracts/`](contracts/) | [`mqtt-protocol.md`](contracts/mqtt-protocol.md): the schema-v4 MQTT contract between firmware and backend |

The MQTT contract is implemented twice; change both together with the document:

- Firmware (C): `firmware/src/protocol/json.c`, fixtures in `firmware/tests/fixtures/*.json`
- Backend (Python): `backend/app/device/protocol.py`, `backend/app/device/handlers.py`

REST API for web and Android: `backend/API_DOCUMENTATION.md`.

```bash
./dev.sh broker                    # MQTT broker in the foreground
connectivity/mail/mailpit.sh       # Mailpit in the foreground
```
