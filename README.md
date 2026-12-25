# Smart Locker workspace

Smart locker system: ESP32 cabinet, FastAPI backend, React web app, connected over MQTT and REST.
One repository, one directory per component:

| Directory | Component |
|---|---|
| [`firmware/`](firmware/) | Real-board ESP32 firmware: portable C11 core, ESP32 drivers, unit tests, flashing and provisioning |
| [`simulation/`](simulation/) | PC simulator, Wokwi project and profile, Python bridge and demo, built from the firmware core |
| [`backend/`](backend/) | FastAPI: accounts, pickup authorization, pickup-code delivery, MQTT device gateway; SQLite or PostgreSQL |
| [`web/`](web/) | React 18 + TypeScript: shipper and admin UI |
| [`android/`](android/) | Android app (Kotlin + Jetpack Compose): shipper and admin UI |
| [`connectivity/`](connectivity/) | MQTT broker, Mailpit, [schema-v4 MQTT contract](connectivity/contracts/mqtt-protocol.md) |
| [`hardware/`](hardware/) | Shared cabinet architecture, cabinet variants (1-compartment demo, 4 compartments), cut lists, BOM, 3D configurator |
| [`docs/`](docs/) | Architecture, integration, testing; [`docs/report/`](docs/report/) LaTeX reports and slides, midterm and final; [`docs/images/`](docs/images/) README pictures |
| [`tools/`](tools/) | Development scripts: `dev.*`, `stack.*`, `reset_data.py` |

`dev.sh` / `dev.bat` / `stack.sh` / `stack.bat` at the root are the entry points.
`.tools/` is the git-ignored local compiler/SDK cache.

The workspace root is the only Git repository; `backend/` and `firmware/` are
ordinary directories tracked from this root.

## Demo

**Videos:** [Google Drive folder](https://drive.google.com/drive/folders/1ed3ric8BZdNR_jYOwjM3VL3lSJ7PZpSL?usp=sharing)

| Video | Content |
|---|---|
| `01_web_full_cycle.mp4` | Deposit from the web app, pickup with the emailed code, statistics and activity log |
| `02_android_app.mp4` | Deposit from the Android app |
| `03_three_wrong_codes.mp4` | Wrong codes entered on the keypad until pickup is blocked |

**Real cabinet**

| Compartment open | LCD and keypad | Alert after 3 wrong codes |
|:---:|:---:|:---:|
| <img src="docs/images/locker-open.jpg" alt="Open compartment with a parcel" width="340"> | <img src="docs/images/locker-keypad.jpg" alt="LCD asking for the pickup code" width="340"> | <img src="docs/images/lockout-alert-email.png" alt="Security alert email" width="130"> |

**Web app**

| Deposit | Overview | Statistics |
|:---:|:---:|:---:|
| <img src="docs/images/web-deposit.png" alt="Web deposit page" width="280"> | <img src="docs/images/web-overview.png" alt="Web overview page" width="280"> | <img src="docs/images/web-stats.png" alt="Web statistics page" width="280"> |

**Android app**

| Overview | Parcel | Code sent | Completed |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/android-overview.png" alt="Android overview" width="180"> | <img src="docs/images/android-parcel.png" alt="Android parcel form" width="180"> | <img src="docs/images/android-code-sent.png" alt="Android pickup code sent" width="180"> | <img src="docs/images/android-done.png" alt="Android shipment completed" width="180"> |

## How the system connects

The browser or Postman calls the FastAPI backend over HTTP. The backend and the
device exchange JSON messages through an MQTT broker using the project's
schema-v4 topic contract. `schema_version: 4` names the application payload
format; it is not the MQTT protocol version. The PC simulator runs the same C
device logic as the ESP32 build and connects through a Python MQTT bridge.

The local broker listens only on `127.0.0.1:1883` and allows anonymous clients
for development. A deployment needs broker authentication, per-device topic ACLs,
verified TLS, private keys, and non-demo accounts and delivery settings.

## Linux

`dev.sh` is the Linux counterpart of `dev.bat`: it forwards every argument to
`tools/dev.sh`, which has the same targets (`setup`, `host`, `firmware`, `wokwi`, `test`,
`backend`, `broker`, `sim`, `demo`). Each target runs in the foreground.

```bash
./dev.sh setup        # Create backend/.venv and install backend dependencies
./dev.sh test         # Firmware unit tests + simulation tests + backend tests
./dev.sh firmware     # Build the ESP32 image for the real board (flash it with firmware/build.sh flash)
./stack.sh            # Build the Wokwi image, then start broker, mailpit, backend and web in the background
```

Then open `simulation/wokwi/` in VS Code and start Wokwi. It reaches the broker
through `host.wokwi.internal:1883`.

## Development scripts in `tools/`

| Script | Purpose |
|---|---|
| `dev.bat` / `dev.sh` (`tools/dev.ps1` / `tools/dev.sh`) | Build, test and run one target in the foreground (see above). |
| `stack.bat` / `stack.sh` (`tools/stack.ps1` / `tools/stack.sh`) | Build firmware, start, stop and inspect all background processes except Wokwi. |
| `connectivity/mail/mailpit.ps1` / `connectivity/mail/mailpit.sh` | Run the Mailpit development mail catcher in the foreground. |
| `tools/reset_data.py` | Delete all database data except the accounts. |
| `connectivity/broker/local_broker.py` | The loopback-only MQTT broker started by the `broker` target. |

### Background stack (`stack.bat` / `tools/stack.sh`)

Windows (Command Prompt / PowerShell):
```powershell
.\stack.bat                       # start everything (broker, mailpit, backend, web)
.\stack.bat status                # service, port, pid and URL of each process
.\stack.bat stop                  # stop everything
.\stack.bat restart               # stop, then start
.\stack.bat logs [service]        # follow the logs (all of them if no service is named)
.\stack.bat reset                 # reset database baseline (keeps user accounts)
.\stack.bat start backend         # every command also accepts service names
```

Linux:
```bash
tools/stack.sh                    # start everything (same as: start)
tools/stack.sh status             # service, port, pid and URL of each process
tools/stack.sh stop               # stop everything
tools/stack.sh restart            # stop, then start
tools/stack.sh logs [service]     # follow the logs (all of them if no service is named)
tools/stack.sh start backend      # every command also accepts service names
```

| Service | Address |
|---|---|
| `broker` | MQTT `127.0.0.1:1883`, dashboard <http://127.0.0.1:1883> |
| `mailpit` | SMTP `127.0.0.1:1025`, inbox dashboard <http://127.0.0.1:8025> |
| `backend` | <http://127.0.0.1:8000> |
| `web` | <http://localhost:5173> |

Each service starts detached in the background and the script waits until its port listens. A
service that is already running is not started twice. `stop` also stops copies
started by hand, but leaves alone any process that is not from this workspace.
On Windows, `stack.bat` automatically verifies preconditions (runs `tools\dev.ps1 setup`
if `backend/.venv` is missing, and runs `npm install` if `web/node_modules` is missing)
and keeps existing data (pass `-Reset` for a baseline database reset). `stack.sh` also keeps the
databases unless given `--clean-db`.
Logs and pid files are stored in `.run/`, which is git-ignored.

### `connectivity/mail/mailpit.sh`: email without a real mail server

Mailpit catches every email the backend sends and shows it in a web inbox; nothing
leaves your machine. The backend always uses STARTTLS and logs in, so the script
creates a self-signed certificate in `backend/data/mailpit/` and accepts any login.
Install the `mailpit` binary from <https://github.com/axllent/mailpit/releases>
(for example into `~/.local/bin`), then point the backend at it in `backend/.env`:

```
DEMO_EMAIL=false
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_USER=locker@example.com
SMTP_PASSWORD=mailpit
ADMIN_EMAIL=admin@example.com
```

Restart the backend after changing `.env`. The pickup code email is sent after the
device reports a physically occupied compartment, not when the deposit is requested.
For real delivery, use a real provider's `SMTP_*` values instead (for Gmail, an app
password).

### `tools/reset_data.py`: reset the databases, keep the accounts

```bash
backend/.venv/bin/python tools/reset_data.py --dry-run    # only show what would be deleted
backend/.venv/bin/python tools/reset_data.py              # asks for confirmation
backend/.venv/bin/python tools/reset_data.py --yes        # no prompt
backend/.venv/bin/python tools/reset_data.py --no-backup  # skip the backup
```

It empties every table except `users` in `backend/smart_locker.db`, then re-creates
the baseline rows (locker slots, security state, device registry). It also empties
every table in `backend/data/device.sqlite3`; the `device.key` file is untouched.
A timestamped backup of both databases is written to `backend/data/backups/` first.
Restart the backend afterwards for a completely clean state.

## Windows

Open PowerShell or Command Prompt in the workspace root.

### Fast start with `stack.bat` (recommended)

Start all background services (MQTT broker, Mailpit, FastAPI backend, Vite web) with a single command:

```powershell
.\stack.bat           # Auto-checks setup and starts all services in background
.\stack.bat status    # Check running services, ports, PIDs and URLs
.\stack.bat logs      # Stream logs (or specify service: .\stack.bat logs backend)
.\stack.bat stop      # Stop all background services
```

Once the stack is running, build and connect the simulator or run Wokwi from VS Code:

```powershell
.\dev.bat host        # Build host C simulation (first time or after C changes)
.\dev.bat sim         # Connect real C firmware simulator over MQTT
```

### Foreground / individual targets

To run builds, tests, or services individually:

```powershell
.\dev.bat setup       # Install backend and local test dependencies
.\dev.bat host        # Build the PC simulator (simulation/)
.\dev.bat test        # Firmware unit tests + simulation tests + backend tests + HTTP/MQTT/C integration
.\dev.bat firmware    # Build the ESP32 image for the real board
.\dev.bat wokwi       # Build and stage the ESP32 image with the Wokwi profile
```

For manual interactive debugging in separate PowerShell terminals:

```powershell
.\dev.bat broker      # Terminal 1, localhost:1883; no Docker required
.\dev.bat backend     # Terminal 2, http://127.0.0.1:8000/docs
.\dev.bat sim         # Terminal 3, real C firmware over MQTT
```

### Send requests with Postman

Import `backend/postman/smart_locker_postman_collection.json`. It contains the
local base URL, login request, bearer token variable, deposit request, and status
requests. Run **Login (local demo shipper)** first, then **Request deposit**.
The login test stores the returned token in the collection variable. Keep the
broker, backend, and simulator running while sending the deposit request.

For a manual request, POST `http://127.0.0.1:8000/api/v1/auth/login` with a raw
JSON body `{"username":"shipper","password":"shipper123"}`. Copy `access_token`
into Postman's **Authorization > Bearer Token** for POST
`http://127.0.0.1:8000/api/v1/packages/deposit` with a raw JSON body such as
`{"receiver_phone":"0987654321","receiver_email":"recipient@example.com"}`.
The deposit returns HTTP 202 and a `slot_id`; the pickup code is delivered only
after the simulator reports a physically occupied compartment. See the
[step-by-step walkthrough](docs/guides/end-to-end-walkthrough.md) for sensor and keypad input.

### Validation pipeline

`dev.bat test` runs the firmware unit tests, the simulation tests and the backend tests.
`firmware/build.bat pipeline` performs a clean host configure/build/test and builds
the ESP32 image; the report and logs are under `firmware/build/validation/`.
`simulation/build.bat wokwi` builds the Wokwi image and verifies the staged paths,
sizes and hashes. Local MQTT
integration tests need permission to open loopback sockets.

The default identity is `smart-locker-01`. Demo recipient delivery prints to the backend terminal; real email requires explicit configuration. New test databases seed local accounts `shipper/shipper123` and `admin/admin123`; replace these and the JWT secret before deployment.

See [the integration walkthrough](docs/guides/end-to-end-walkthrough.md) for deposit, keypad and sensor actions, Wokwi setup, API compatibility and migration.

Standalone firmware instructions: [firmware/README.md](firmware/README.md).
Backend instructions: [backend/README.md](backend/README.md).
