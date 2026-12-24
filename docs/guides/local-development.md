# Local development

## Repository entry points

| Script | Purpose |
|---|---|
| `./dev.sh <target>` (`dev.bat` on Windows) | Build, test or run one thing in the foreground |
| `./stack.sh <command>` (`stack.bat`) | Run all services in the background |
| `firmware/build.sh <target>` | Real-board firmware: tests, image, flash, monitor |
| `simulation/build.sh <target>` | PC simulator, simulation tests, demo, Wokwi image |

## `dev.sh` targets

| Target | Does |
|---|---|
| `setup` | Create `backend/.venv`, install backend dependencies, install PlatformIO into `.tools/` |
| `test` | Firmware unit tests, simulation tests, backend tests (including the end-to-end test) |
| `firmware` | Build the ESP32 image for the real board |
| `wokwi` | Build the ESP32 image with the Wokwi profile and stage it in `simulation/build/wokwi/` |
| `host` (default) | Build the PC simulator |
| `sim` | Run the PC simulator connected to the broker (type JSON actions) |
| `demo` | Scripted demo without a broker |
| `broker` | Development MQTT broker on `127.0.0.1:1883` |
| `backend` | Backend on `http://127.0.0.1:8000` |

## `stack.sh` commands

| Command | Does |
|---|---|
| `start [service …]` (default) | Stop, wipe old databases, build the Wokwi image, start services |
| `stop [service …]` | Stop services (also copies of ours started another way) |
| `restart [service …]` | Stop, wipe databases, build, start |
| `status` | Service, port, PID and URL |
| `logs [service]` | Follow logs (all if no service given) |
| `clean-db` | Wipe `smart_locker.db` and `device.sqlite3` |
| `firmware` | Only build the Wokwi image |

Options: `--clean-db` wipes the databases (they are kept by default), `--skip-firmware` skips the build. Services: `broker`,
`mailpit`, `backend`, `web`. Logs and PID files are in `.run/` (ignored).

| Service | Port |
|---|---|
| `broker` | 1883 (MQTT, and an HTTP dashboard on the same port) |
| `mailpit` | 1025 (SMTP), 8025 (inbox dashboard) |
| `backend` | 8000 |
| `web` | 5173 |

## Typical loops

| Changing | Run |
|---|---|
| Firmware core (`firmware/src`, `include`) | `firmware/build.sh test`, then `simulation/build.sh test` |
| ESP32 drivers (`firmware/src/platform/esp32`) | `./dev.sh firmware`; on hardware `firmware/build.sh flash` |
| MQTT contract | `./dev.sh test` (both implementations and the end-to-end test) |
| Backend | `./stack.sh restart backend --keep-db --skip-firmware`, `./dev.sh test` |
| Web | `npm run dev` in `web/` reloads on save; `npm run build` before committing |

## Resetting data

```bash
./stack.sh clean-db                                         # wipe both databases
backend/.venv/bin/python tools/reset_data.py --dry-run      # keep accounts, show what would go
backend/.venv/bin/python tools/reset_data.py --yes          # keep accounts, wipe the rest (backup first)
```

See [data and migration](../operations/data-and-migration.md).
