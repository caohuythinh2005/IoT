# Security

## Assets and threats

| Asset | Threat | Control |
|---|---|---|
| Parcel in a compartment | Guessing the pickup code at the keypad | 10⁶ codes; 3 wrong codes → 120 s lockout (backend and device); codes expire after 24 h |
| Pickup code | Leak from the database | Only HMAC-SHA256 digests are stored; the key is in a separate file |
| Pickup code | Leak from logs or telemetry | `auth_request` payloads are never logged; telemetry carries no codes; the device never displays a code |
| Pickup code | Reuse | Reserved in one transaction on first use; a reserved code cannot be accepted again |
| Lock | Replayed or forged open command | Grants are bound to device, request, compartment, shipment and a deadline ≤ 30 s; standalone pickup commands are rejected; retained commands are discarded; command IDs are cached so a replay never actuates |
| Lock | Stale state after reboot | Late grants after reboot can only be re-acknowledged if already committed, never newly executed |
| Accounts | Password theft | PBKDF2-HMAC-SHA256 with random salt and 100 000 iterations |
| API | Unauthorised use | JWT (HS256, 1 day) with roles `shipper` and `admin` |

## Gaps before production

These are acceptable only for local development and must be closed before a deployment
(see the [deployment checklist](../operations/deployment-checklist.md)):

| Gap | Risk | Fix |
|---|---|---|
| Anonymous broker, plaintext MQTT on 1883 | Anyone on the network can read and publish device topics | Broker accounts per device, topic ACLs, TLS on 8883 (`MQTT_TLS=true`, `MQTT_CA_FILE`) |
| Default `SECRET_KEY` in `core/config.py` | Anyone can forge JWTs | Set a random secret through the environment |
| Seeded `shipper` / `admin` accounts | Known passwords | Remove or change them |
| `GET /lockers` and `GET /lockers/{id}` need no authentication | Compartment states are public | Require a signed-in user |
| HTTP without TLS | Tokens and recipient data in clear | Serve behind HTTPS |
| Brute-force alert to the administrator is not wired | Attacks go unnoticed | Call the existing `send_brute_force_alert` on keypad lockout |
| No nonce on admin commands beyond ID and deadline | Limited replay window | Add nonce and timestamp checks |

## Handling secrets

- Secrets come from `backend/.env` or the environment, never from committed files.
- `backend/data/` (device key, databases, Mailpit certificate) is git-ignored.
- Device Wi-Fi and MQTT credentials are provisioned over the serial console into NVS, not compiled in.
