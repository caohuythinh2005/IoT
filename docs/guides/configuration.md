# Configuration

## Backend

Settings are read from environment variables, then `.env.shared.local` in the project root (optional and
git-ignored, see [shared settings file](#shared-settings-file)), then `backend/.env` (see
`backend/.env.example`);
defaults are in `backend/app/core/config.py`. Restart the backend after a change.

### General

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./smart_locker.db` | Application database. A `postgresql://` (or `postgres://`) URL also holds the device ledger, so one database serves everything |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSLMODE` | empty, `5432`, `defaultdb`, empty, empty, `require` | PostgreSQL connection in separate parts. `DB_HOST` replaces `DATABASE_URL` |
| `SECRET_KEY` | development value | JWT signing key. **Must** be replaced outside development |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (1 day) |

### Device and MQTT

| Variable | Default | Meaning |
|---|---|---|
| `DEFAULT_DEVICE_ID` | `smart-locker-01` | The one device this backend serves |
| `TOTAL_SLOTS` | `locker_count` in `config/cabinet.json` | Number of compartments (1–4). The firmware build reads the same file, so change the file, not this variable: a value that differs from the device's makes the backend reject its telemetry. After a change, rebuild the firmware, erase the board's flash (its saved state depends on the count), flash and provision again |
| `MQTT_BROKER_HOST` / `MQTT_BROKER_PORT` | `127.0.0.1` / `1883` | Broker address |
| `MQTT_USERNAME` / `MQTT_PASSWORD` | empty | Broker credentials |
| `MQTT_TLS` / `MQTT_CA_FILE` | `false` / empty | TLS to the broker and its CA certificate |
| `MQTT_KEEPALIVE` | `60` | Seconds |
| `DEVICE_DB` / `DEVICE_KEY_FILE` | `data/device.sqlite3` / `data/device.key` | Device ledger (unused with PostgreSQL) and its HMAC key |
| `DEVICE_KEY` | empty | The HMAC key itself in base64, used instead of the file |
| `MQTT_SHARED_GROUP` | empty | Set the same name on every backend that shares one PostgreSQL database, see [several backends](#several-backends-on-one-database) |
| `DEVICE_SNAPSHOT_MAX_AGE` | `60` | Seconds a telemetry snapshot stays usable for allocating a compartment |
| `DEVICE_DEMO_DEPOSIT` | `false` | Accept keypad `A` deposits from a device in demo mode |

### Shared settings file

`.env.shared.local` in the repository root holds the settings of the real locker. It has priority over `backend/.env`,
and Cloud Run uses the same content through Secret Manager.

1. `cp .env.shared.local.example .env.shared.local`, or get the file from a teammate over a private channel.
2. Replace every `<placeholder>`. The comments in the file say where each value comes from.
3. Start the backend and open `http://127.0.0.1:8000/`: `mqtt_connected` must be `true`.

While the file exists, your backend works with the real locker and the shared data. Rename it to go back to a local
database. After changing it, update the [Cloud Run settings](../operations/google-cloud.md#operate) too.

### Several backends on one database

Several computers can run the backend for the same locker when all of them have the same
`.env.shared.local` in the project root. Send the file over a private channel only. It holds:

1. the PostgreSQL connection (`DB_HOST` and the other `DB_` settings);
2. the broker connection and `MQTT_SHARED_GROUP`, for example `lockers`. Each backend then gets its own MQTT client ID, and
   the broker hands every request and event to only one of them. The broker must support shared
   subscriptions (EMQX, HiveMQ and Mosquitto do);
3. `DEVICE_KEY`, the content of the first backend's `device.key` in base64. A backend with a different key
   refuses to start, because it could not check the pickup codes of the others;
4. `SECRET_KEY` and the email settings.

The `locker_count` in `config/cabinet.json` must be the same too. Remove or rename the file to work with a
local database again.

A backend without `MQTT_SHARED_GROUP`, or an older version, must not run at the same time.

### Pickup codes and lockout

| Variable | Default | Meaning |
|---|---|---|
| `OTP_EXPIRE_HOURS` | `24` | Code lifetime |
| `MAX_FAILED_ATTEMPTS` | `3` | Wrong codes before lockout |
| `LOCKOUT_SECONDS` | `120` | Lockout duration |

### Email

| Variable | Default | Meaning |
|---|---|---|
| `DEMO_EMAIL` | `true` | Print codes in the log instead of sending email |
| `SMTP_HOST` / `SMTP_PORT` | `smtp.gmail.com` / `587` | SMTP server (STARTTLS and login are always used) |
| `SMTP_USER` / `SMTP_PASSWORD` | placeholders | Account; for Gmail an app password |
| `ADMIN_EMAIL` | placeholder | Recipient of administrator alerts |

Mailpit (development):

```
DEMO_EMAIL=false
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_USER=locker@example.com
SMTP_PASSWORD=mailpit
ADMIN_EMAIL=admin@example.com
```

`connectivity/mail/mailpit.sh` creates a self-signed certificate in `backend/data/mailpit/` and accepts
any login.

## Web

| Variable | Default | Meaning |
|---|---|---|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000/api/v1` | Backend base URL (`web/.env` or `web/.env.local`) |

## Device

### Build-time (Kconfig)

`firmware/config/esp32/Kconfig.projbuild`, menu *Smart Locker*. Defaults for the real board have no
Wi-Fi or broker and demo mode off; `simulation/wokwi/sdkconfig.wokwi` overrides them for Wokwi.

| Option | Default | Meaning |
|---|---|---|
| `LOCKER_DEVICE_ID` | `smart-locker-01` | Device identity and topic prefix |
| `LOCKER_WIFI_SSID`, `LOCKER_WIFI_PASSWORD` | empty | Wi-Fi (normally provisioned) |
| `LOCKER_MQTT_URI`, `LOCKER_MQTT_USER`, `LOCKER_MQTT_PASSWORD` | empty | Broker (normally provisioned) |
| `LOCKER_DEMO_MODE` | `n` | Keypad `A` / `C` / `D` demo controls |
| `LOCKER_LOCK_MS` | `3000` | Lock pulse |
| `LOCKER_ACTION_MS` | `60000` (`300000` in `sdkconfig.defaults`) | Door-operation window before FAULT |
| `LOCKER_REQUEST_TIMEOUT_MS` | `10000` | Online request timeout |
| `LOCKER_MAX_ATTEMPTS`, `LOCKER_BLOCK_MS`, `LOCKER_ALARM_MS` | `3`, `120000`, `5000` | Keypad lockout |
| `LOCKER_TELEMETRY_MS`, `LOCKER_EVENT_RETRY_MS` | `5000`, `5000` | Reporting periods |
| `LOCKER_PARCEL_OPEN_STABLE_MS`, `LOCKER_PARCEL_SHUT_STABLE_MS` | `1000`, `2000` | How long a parcel reading must hold, door open and shut |
| `LOCKER_REOPEN_MS` | `10000` | Period of lock releases while a door operation waits |
| `LOCKER_DEBOUNCE_MS`, `LOCKER_KEYPAD_*` | `40`; `5`, `10`, `10` | Input timing |
| Pins | see [hardware interface](../interfaces/hardware-interface.md) | |

### Runtime (provisioning)

`device_id`, `ssid`, `password`, `mqtt_uri`, `mqtt_user`, `mqtt_password`, `demo_mode`, sent as JSON over
the serial console with `firmware/tools/provision.py` and stored in NVS. Template:
`firmware/config/device.example.json`. Put real values in `config/*.local.json`, which Git ignores.
