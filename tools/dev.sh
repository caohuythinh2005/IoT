#!/usr/bin/env bash
# Linux counterpart of tools/dev.ps1 (same targets, same commands). Run it from anywhere:
#
#   tools/dev.sh [setup|host|firmware|wokwi|test|backend|broker|sim|demo]   (default: host)
#
#   setup     create backend/.venv and install the backend and firmware tool requirements
#   host      build the PC simulator (simulation/)
#   firmware  build the ESP32 image for the real board (firmware/)
#   wokwi     build the ESP32 image with the Wokwi profile and stage it for Wokwi (simulation/)
#   test      firmware unit tests, simulation tests, then backend tests
#   backend   API on http://127.0.0.1:8000 (BACKEND_HOST=0.0.0.0 opens it to the local network)
#   broker    loopback-only development MQTT broker on 127.0.0.1:1883
#   sim       the host firmware simulator through the MQTT bridge (type JSON actions)
#   demo      scripted firmware demo
set -euo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
python="$root/backend/.venv/bin/python"
target="${1:-host}"
cd "$root"

usage() { echo "Usage: tools/dev.sh [setup|host|firmware|wokwi|test|backend|broker|sim|demo] (default: host)"; }

case "$target" in
  setup)
    bootstrap="$root/.tools/pio-venv/bin/python"
    if [ ! -x "$bootstrap" ]; then
      echo "Setting up PlatformIO in .tools/pio-venv..."
      mkdir -p "$root/.tools"
      if command -v uv >/dev/null 2>&1; then
        uv venv "$root/.tools/pio-venv"
        uv pip install --python "$root/.tools/pio-venv/bin/python" platformio
      else
        python3 -m venv "$root/.tools/pio-venv"
        "$root/.tools/pio-venv/bin/pip" install platformio
      fi
      bootstrap="$root/.tools/pio-venv/bin/python"
    fi
    if [ ! -x "$python" ]; then
      "$bootstrap" -m venv --without-pip backend/.venv \
        || { echo "Virtual environment creation failed (Debian/Ubuntu: sudo apt install python3-venv)" >&2; exit 1; }
    fi
    "$bootstrap" -m pip --python "$python" install -r backend/requirements-dev.txt \
      -r firmware/tools/requirements.txt
    ;;
  host)     sh simulation/tools/build.sh host ;;
  firmware) sh firmware/tools/build.sh firmware ;;
  wokwi)    sh simulation/tools/build.sh wokwi ;;
  demo)     sh simulation/tools/build.sh demo ;;
  test)
    sh firmware/tools/build.sh test
    sh simulation/tools/build.sh test
    cd backend
    "$python" -B -m unittest discover -s tests -v
    ;;
  backend)
    cd backend
    host="${BACKEND_HOST:-127.0.0.1}"
    [ "$host" = 127.0.0.1 ] || "$python" -m app.manage check-network
    exec "$python" -m uvicorn app.main:app --host "$host" --port 8000
    ;;
  broker)
    exec "$python" connectivity/broker/local_broker.py
    ;;
  sim)
    exec "$python" simulation/bridge/bridge.py --sim simulation/build/host/host/locker_sim
    ;;
  -h|--help|help) usage ;;
  *) usage >&2; exit 2 ;;
esac
