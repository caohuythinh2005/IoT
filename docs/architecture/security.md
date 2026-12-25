# Security

## Assets and threats

| Asset | Threat | Control |
|---|---|---|
| Parcel in a compartment | Guessing the pickup code at the keypad | 10⁶ codes; 3 wrong codes → 120 s lockout (backend and device) and an email to the administrator; codes expire after 24 h |
| Parcel in a compartment | Forcing the door open | Door switch: buzzer, `FAULT` and an email to the administrator |
| Pickup code | Leak from the database | Only HMAC-SHA256 digests are stored; the key is in a separate file |
| Pickup code | Leak from logs or telemetry | `auth_request` payloads are never logged; telemetry carries no codes; the device never displays a code |
| Pickup code | Reuse | Reserved in one transaction on first use; a reserved code cannot be accepted again |
| Lock | Replayed or forged open command | Grants are bound to device, request, compartment, shipment and a deadline ≤ 30 s; standalone pickup commands are rejected; retained commands are discarded; command IDs are cached so a replay never actuates |
| Lock | Stale state after reboot | Late grants after reboot can only be re-acknowledged if already committed, never newly executed |
| Accounts | Password theft | PBKDF2-HMAC-SHA256 with random salt and 100 000 iterations |
| API | Unauthorised use | JWT (HS256, 1 day) with roles `shipper` and `admin` |

## Development defaults to replace

The defaults suit local development only. Close these gaps before a deployment (see the
[deployment checklist](../operations/deployment-checklist.md)); the backend container refuses to start while an
account still has its default password, unless its start command is overridden.

| Gap | Risk | Fix |
|---|---|---|
| Anonymous local broker, plaintext MQTT on 1883 | Anyone on the network can read and publish device topics, including open commands | Broker accounts per device, topic ACLs, TLS on 8883 (`MQTT_TLS=true`, `MQTT_CA_FILE`) |
| Default `SECRET_KEY` in `core/config.py` | Anyone can forge JWTs | Set a random secret through the environment |
| Seeded `shipper` / `admin` accounts | Known passwords | Remove or change them |
| HTTP without TLS | Tokens and recipient data in clear | Serve behind HTTPS (Cloud Run does) |

## Known limitations

- Login attempts are not rate limited, and the web app cannot change a password; use `python -m app.manage
  set-password`.
- Every shipper sees all active shipments, not only their own.
- The web app keeps its token in `localStorage`; it lasts one day and cannot be revoked.
- Admin commands rely on a unique ID and a short deadline; they carry no separate nonce.

## Handling secrets

- Secrets come from the environment, `backend/.env` or `.env.shared.local`, never from committed files. On Cloud Run
  they come from Secret Manager.
- `backend/data/` (device key, databases, Mailpit certificate) is git-ignored.
- Device Wi-Fi and MQTT credentials are provisioned over the serial console into NVS, not compiled in.
