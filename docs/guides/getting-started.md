# Getting started

From a fresh clone to a running system on one PC, without hardware.

## Prerequisites

| Tool | Version | Used for |
|---|---|---|
| Git | any recent | Source control |
| Python | 3.11 or newer (with `venv`; on Debian/Ubuntu `sudo apt install python3-venv`) | Backend, tests, PlatformIO |
| C compiler | GCC, Clang, or MSYS2 UCRT64 on Windows | PC build of the firmware core |
| CMake + Ninja | CMake 3.21 or newer | PC build and tests |
| Node.js + npm | 20.19+ or 22.12+ | Web app (Vite) |
| MQTT broker | any with MQTT 3.1.1; the example uses Docker and Mosquitto | Connects the cabinet and the backend |
| Mailpit | in `PATH`, `.tools/bin/` or `~/.local/bin/` ([releases](https://github.com/axllent/mailpit/releases)) | Catches emails locally; started by `tools/stack.sh` |
| VS Code + Wokwi extension | optional | Run the ESP32 image in Wokwi |

PlatformIO and the ESP-IDF toolchain are installed into `.tools/` by the setup step; nothing is
installed globally.

## First run

Linux:

```bash
git clone git@github.com:caohuythinh2005/IoT.git
cd IoT
tools/dev.sh setup                                      # backend/.venv, PlatformIO in .tools/
tools/dev.sh test                                       # firmware, simulation and backend tests: all must pass
docker compose -f simulation/bridge/compose.yaml up -d  # local broker on 127.0.0.1:1883
tools/stack.sh                                          # build the Wokwi image; start Mailpit, backend, web
```

Windows (PowerShell or Command Prompt, repository root):

```powershell
.\tools\dev.bat setup
.\tools\dev.bat test
docker compose -f simulation/bridge/compose.yaml up -d
.\tools\stack.bat
```

To use another broker, set `MQTT_BROKER_HOST` and the related values in `backend/.env`
([configuration](configuration.md#device-and-mqtt)). `tools/stack.sh --skip-firmware` is faster when you do not need Wokwi.

`tools/stack.sh status` shows each service, its port and URL. Open:

| URL | What |
|---|---|
| http://localhost:5173 | Web app: sign in as `shipper` / `shipper123` or `admin` / `admin123` |
| http://127.0.0.1:8000/docs | Backend Swagger UI |
| http://127.0.0.1:8025 | Mailpit dashboard: inbox of pickup code emails |

The services are running but no locker is connected yet. Connect one of:

- **Wokwi**: open `simulation/wokwi/` in VS Code and start the simulator. See
  [Wokwi simulation](wokwi-simulation.md).
- **PC simulator**: `tools/dev.sh host` once, then `tools/dev.sh sim` in a terminal. See the
  [end-to-end walkthrough](end-to-end-walkthrough.md).
- **Real board**: see [board bring-up](board-bring-up.md).

Within about 5 seconds the compartments on the web app change from *Unknown* to *Empty*.

## Email

By default (`DEMO_EMAIL=true`) the pickup code is printed in the backend log (`tools/stack.sh logs backend`).
To see the emails in Mailpit, create `backend/.env` with the values in
[configuration](configuration.md#email) and restart the backend.

## Stopping

```bash
tools/stack.sh stop
docker compose -f simulation/bridge/compose.yaml down
```

Next: [local development](local-development.md).
