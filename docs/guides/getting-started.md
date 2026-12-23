# Getting started

From a fresh clone to a running system on one PC, without hardware.

## Prerequisites

| Tool | Version | Used for |
|---|---|---|
| Git | any recent | Source control |
| Python | 3.11 or newer (with `venv`; on Debian/Ubuntu `sudo apt install python3-venv`) | Backend, broker, tests, PlatformIO |
| C compiler | GCC, Clang, or MSYS2 UCRT64 on Windows | PC build of the firmware core |
| CMake + Ninja | CMake 3.21 or newer | PC build and tests |
| Node.js + npm | 20.19+ or 22.12+ | Web app (Vite) |
| Mailpit | optional | Catch emails locally ([releases](https://github.com/axllent/mailpit/releases)) |
| VS Code + Wokwi extension | optional | Run the ESP32 image in Wokwi |

PlatformIO and the ESP-IDF toolchain are installed into `.tools/` by the setup step; nothing is
installed globally.

## First run

Linux:

```bash
git clone git@github.com:caohuythinh2005/IoT.git
cd IoT
./dev.sh setup      # backend/.venv, PlatformIO in .tools/
./dev.sh test       # firmware, simulation and backend tests: all must pass
./stack.sh          # build the Wokwi image; start broker, Mailpit, backend, web
```

Windows (PowerShell or Command Prompt, repository root):

```powershell
.\dev.bat setup
.\dev.bat test
.\stack.bat
```

`./stack.sh status` shows each service, its port and URL. Open:

| URL | What |
|---|---|
| http://localhost:5173 | Web app: sign in as `shipper` / `shipper123` or `admin` / `admin123` |
| http://127.0.0.1:8000/docs | Backend Swagger UI |
| http://127.0.0.1:8025 | Mailpit dashboard: inbox of pickup code emails |
| http://127.0.0.1:1883 | Broker dashboard: the local broker also answers HTTP on its MQTT port with links to every service |

The services are running but no locker is connected yet. Connect one of:

- **Wokwi**: open `simulation/wokwi/` in VS Code and start the simulator. See
  [Wokwi simulation](wokwi-simulation.md).
- **PC simulator**: `./dev.sh host` once, then `./dev.sh sim` in a terminal. See the
  [end-to-end walkthrough](end-to-end-walkthrough.md).
- **Real board**: see [board bring-up](board-bring-up.md).

Within about 5 seconds the compartments on the web app change from *Unknown* to *Empty*.

## Email

By default (`DEMO_EMAIL=true`) the pickup code is printed in the backend log (`./stack.sh logs backend`).
To see real emails in Mailpit, create `backend/.env` with the values in
[configuration](configuration.md#email) and restart the backend.

## Stopping

```bash
./stack.sh stop
```

Next: [local development](local-development.md).
