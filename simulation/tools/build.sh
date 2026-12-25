#!/usr/bin/env sh
# Build and run the simulations: the PC simulator (host), its tests, the scripted demo and the
# Wokwi ESP32 image. The C core and ESP32 sources come from ../firmware.
set -eu
cd "$(dirname "$0")/.."
root=$(cd .. && pwd)
cache="$root/.tools"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) bin="$cache/pio-venv/Scripts" ;;
  *) bin="$cache/pio-venv/bin" ;;
esac
[ -d "$bin" ] && PATH="$bin:$PATH" && export PATH
[ -d "$cache/platformio" ] && PLATFORMIO_CORE_DIR="$cache/platformio" && export PLATFORMIO_CORE_DIR
python=$(command -v python3 || command -v python)
sim=build/host/host/locker_sim
usage='Usage: sh tools/build.sh [host|test|demo|wokwi] (default: host)'
case "${1:-host}" in
  host) cmake --preset host; cmake --build --preset host ;;
  test) cmake --preset host; cmake --build --preset host; ctest --preset host ;;
  demo) cmake --preset host; cmake --build --preset host; "$python" -B bridge/demo.py --sim "$sim" ;;
  wokwi)
    command -v platformio >/dev/null 2>&1 || { echo "PlatformIO missing: run tools/dev.sh setup" >&2; exit 1; }
    mkdir -p "$root/firmware/build/config"
    platformio run --project-dir "$root/firmware" --project-conf "$(pwd)/wokwi/platformio.ini"
    "$python" -B tools/stage_wokwi.py
    ;;
  -h|--help|help) echo "$usage" ;;
  *) echo "$usage" >&2; exit 2 ;;
esac
