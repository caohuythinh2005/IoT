#!/usr/bin/env bash
# Linux counterpart of tools/dev.ps1 (same targets, same commands). Run it from anywhere:
#
#   tools/dev.sh [setup|host|firmware|test|backend|broker|sim|demo]   (default: host)
#
#   setup     create backend/.venv and install backend/requirements-dev.txt
#   host      configure and build the PC firmware simulator
#   firmware  build the ESP32 image and stage the Wokwi files
#   test      firmware (CMake/CTest) tests, then backend unit tests
#   backend   API on http://127.0.0.1:8000
#   broker    loopback-only development MQTT broker on 127.0.0.1:1883
#   sim       the host firmware simulator through the MQTT bridge (type JSON actions)
#   demo      scripted firmware demo
set -euo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
python="$root/backend/.venv/bin/python"
target="${1:-host}"
cd "$root"

usage() { echo "Usage: tools/dev.sh [setup|host|firmware|test|backend|broker|sim|demo] (default: host)"; }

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
    "$bootstrap" -m pip --python "$python" install -r backend/requirements-dev.txt
    ;;
  host)     sh firmware/tools/build.sh host ;;
  firmware) sh firmware/tools/build.sh firmware ;;
  demo)     sh firmware/tools/build.sh demo ;;
  test)
    sh firmware/tools/build.sh test
    cd backend
    "$python" -B -m unittest discover -s tests -v
    ;;
  backend)
    cd backend
    exec "$python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    ;;
  broker)
    exec "$python" connectivity/broker/local_broker.py
    ;;
  sim)
    exec "$python" firmware/simulation/server/bridge.py --sim firmware/build/host/simulation/host/locker_sim
    ;;
  -h|--help|help) usage ;;
  *) usage >&2; exit 2 ;;
esac
