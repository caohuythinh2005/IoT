# Smart Locker

An unattended parcel locker. A shipper books a compartment from the web or Android app, puts the parcel in and
leaves; the recipient gets a one-time six-digit code by email and types it on the cabinet keypad.

The system is an ESP32 cabinet, an MQTT broker, a FastAPI backend, a React web app and an Android app. A real
one-compartment cabinet runs it end to end with the backend on Google Cloud Run. Without hardware, the same C
firmware runs on a PC simulator and in Wokwi.

[Demo](#demo) · [Quick start](#quick-start) · [Documentation](docs/README.md) ·
[Final report (PDF, Vietnamese)](docs/report/final/NhomT3M_Report.pdf)

## Features

- **Contactless handover.** The code is generated only after the door and parcel sensors confirm that the parcel
  is inside, and it works once.
- **Server-side authorization.** The cabinet never stores or checks codes. The backend keeps only an HMAC of each
  code and answers with a grant valid for a few seconds.
- **Brute-force protection.** Three wrong codes block the keypad for 120 s, sound the buzzer and email the
  administrator.
- **Recovery.** The cabinet reconnects by itself, keeps its state and unsent events in flash, and never runs the
  same open command twice.
- **Administration.** Live cabinet view, forced opening, statistics, activity log and USB provisioning from the
  browser.
- **One firmware core.** The board, the PC simulator, Wokwi and the automated tests all run the same C11 code.

## Demo

**Videos:** [Google Drive folder](https://drive.google.com/drive/folders/1Jk2EdmcZntOoRxX8nT35jb7XymO_9oZ8?usp=sharing)

| Video | Content |
|---|---|
| `01_web_full_cycle.mp4` | Deposit from the web app, pickup with the emailed code, statistics and activity log |
| `02_android_app.mp4` | Deposit from the Android app |
| `03_three_wrong_codes.mp4` | Wrong codes entered on the keypad until pickup is blocked |
| `04_demo_combined.mp4` | Full cycle with the web app and the cabinet side by side, including the pickup notification and the statistics |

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

## Architecture

```mermaid
flowchart LR
  cabinet["Cabinet<br/>ESP32, C11 firmware"] <-- "MQTT / TLS" --> broker["MQTT broker"]
  broker <--> api["Backend<br/>FastAPI"]
  api --> db[("SQLite or<br/>PostgreSQL")]
  api -- SMTP --> mail["Recipient email"]
  web["Web app<br/>React"] -- "REST / JWT" --> api
  android["Android app<br/>Kotlin"] -- "REST / JWT" --> api
```

The backend decides who may open which compartment. The cabinet drives the lock and reports what physically
happened. Details: [system overview](docs/architecture/system-overview.md) and
[security](docs/architecture/security.md).

| Layer | Technology |
|---|---|
| Cabinet | ESP32 DevKit V1, ESP-IDF 5.3, C11; 74HC165, 4×4 keypad, 20×4 LCD, 12 V solenoid lock |
| Messaging | MQTT 3.1.1 with a versioned JSON schema (v4) |
| Backend | Python, FastAPI, SQLAlchemy, paho-mqtt; SQLite or PostgreSQL |
| Web | React 18, TypeScript, Vite, TanStack Query |
| Android | Kotlin, Jetpack Compose, Retrofit |
| Deployment | Docker, Google Cloud Run, managed MQTT broker and PostgreSQL, Gmail SMTP |

## Quick start

Run the whole system on one PC, without hardware. You need Python 3.11+, Node.js 20.19+ or 22.12+, CMake 3.21+
with Ninja, a C compiler, [Mailpit](https://github.com/axllent/mailpit/releases), and an MQTT broker on port 1883
(the example uses Docker).

```bash
git clone git@github.com:caohuythinh2005/IoT.git && cd IoT
tools/dev.sh setup                                      # Python environment and PlatformIO, once
docker compose -f simulation/bridge/compose.yaml up -d  # local Mosquitto broker
tools/dev.sh host                                       # build the PC simulator
tools/stack.sh --skip-firmware                          # Mailpit, backend and web in the background
tools/dev.sh sim                                        # cabinet simulator; keep this terminal open
```

Open <http://localhost:5173> and sign in as `shipper` / `shipper123` or `admin` / `admin123`. These accounts are for
local development only; change them before opening the API to a network.

Then follow the [end-to-end walkthrough](docs/guides/end-to-end-walkthrough.md) to deposit and collect a parcel. On
Windows use `tools\dev.bat` and `tools\stack.bat` with the same targets. Full instructions:
[getting started](docs/guides/getting-started.md).

| To | Read |
|---|---|
| Run the real board | [Board bring-up](docs/guides/board-bring-up.md), [cabinet wiring](docs/guides/cabinet-wiring.md) |
| Simulate the ESP32 image | [Wokwi simulation](docs/guides/wokwi-simulation.md) |
| Run only the web app against a remote backend | `tools/web.sh <API base URL>` ([web/README.md](web/README.md)) |
| Build the Android app | [android/README.md](android/README.md) |
| Use the shared, real locker | [Settings files](#settings-files) |
| Deploy the backend to Google Cloud Run | [Google Cloud deployment](docs/operations/google-cloud.md) |

## Settings files

The defaults work for local development. Copy an example only when you need to change something; Git ignores the copies.

| Copy | To | For |
|---|---|---|
| [`backend/.env.example`](backend/.env.example) | `backend/.env` | A backend on your own computer |
| [`.env.shared.local.example`](.env.shared.local.example) | `.env.shared.local` | The shared, real locker: PostgreSQL, cloud broker, keys, Gmail. Also the source of the Cloud Run settings |
| [`web/.env.example`](web/.env.example) | `web/.env.local` | Address of the API used by the web app |
| [`firmware/config/device.example.json`](firmware/config/device.example.json) | `firmware/config/device.local.json` | Wi-Fi and broker of the cabinet, sent over USB |

`.env.shared.local` wins over `backend/.env`: while it exists, a local backend works with the real locker. All settings
are explained in [configuration](docs/guides/configuration.md).

## Repository structure

| Directory | Contents |
|---|---|
| [`firmware/`](firmware/) | ESP32 firmware: portable C11 core, board drivers, unit tests, flashing and provisioning |
| [`simulation/`](simulation/) | PC simulator, Wokwi project and Python MQTT bridge, built from the firmware core |
| [`backend/`](backend/) | FastAPI service: accounts, pickup authorization, email delivery, MQTT gateway |
| [`web/`](web/) | React app for shippers and administrators |
| [`android/`](android/) | Android app with the same roles and API |
| [`connectivity/`](connectivity/) | [MQTT contract](connectivity/contracts/mqtt-protocol.md) and Mailpit for development email |
| [`hardware/`](hardware/) | Cabinet design rules, variants, cut lists, bills of materials, 3D design tool |
| [`config/`](config/) | `cabinet.json`: number of compartments, read by the firmware build and the backend |
| [`docs/`](docs/) | Technical documentation, and the course [reports and slides](docs/report/) |
| [`tools/`](tools/) | Development scripts: `dev` (build, test, run one part), `stack` (background services), web only, access token, data reset, sensor checks |

## Testing

```bash
tools/dev.sh test        # firmware, simulation and backend, including an end-to-end test with the C firmware
cd web && npm run build  # translations, type check and production build
```

The suites need no hardware, broker or real email. See [test suites](docs/testing/test-suites.md) and the
[acceptance tests](docs/testing/acceptance-tests.md) for the physical cabinet.

## Results on the real cabinet

Measured on 25 December 2026. All seven functional requirements were exercised on the cabinet.

| Criterion | Target | Result |
|---|---|---|
| Unlock after a correct code | under 3 s | about 2.9 s (one measurement) |
| Alert after three wrong codes | within 1 minute | received in the same minute |
| Reconnection | within 60 s | 15 of 15, longest 57 s |
| Continuous run of 8 hours | at least 90 % successful openings | about 28 of 30, counted by hand |

There is no backup power yet: the cabinet stops during a power cut. The full list is in
[requirements](docs/overview/requirements.md).

## Contributing

- Work on a short-lived branch named `<component>/<topic>`, for example `web/realtime`. `main` changes only through pull
  requests.
- `tools/dev.sh test` must pass, and `npm run build` in `web/` when the web app changes.
- Update the [MQTT contract](connectivity/contracts/mqtt-protocol.md), both implementations and the fixtures together.
- Code, comments, commit messages and documentation are in English. Texts shown to users live in the language files.
- Never commit secrets, databases or build output.

## Team

Team T3M, Hanoi University of Science and Technology. Course *IoT and Applications*, class 175680, supervised by
Đặng Tuấn Linh: Nguyễn Hà Anh Tuấn, Vũ Đức Tâm, Nguyễn Đình Tuấn Minh, Cao Huy Thịnh.
