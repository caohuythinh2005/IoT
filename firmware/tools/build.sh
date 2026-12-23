#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
task_root=$(pwd)
task_cache="$task_root/.tools"
if [ ! -d "$task_cache" ]; then task_cache="$task_root/../.tools"; fi
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) task_bin="$task_cache/pio-venv/Scripts" ;;
  *) task_bin="$task_cache/pio-venv/bin" ;;
esac
if [ -d "$task_bin" ]; then
  PATH="$task_bin:$PATH"
  export PATH
fi
if ! command -v platformio >/dev/null 2>&1 && ! command -v pio >/dev/null 2>&1; then
  echo "Setting up PlatformIO in $task_cache/pio-venv..."
  mkdir -p "$task_cache"
  if command -v uv >/dev/null 2>&1; then
    uv venv "$task_cache/pio-venv"
    uv pip install --python "$task_cache/pio-venv/bin/python" platformio
  elif command -v python3 >/dev/null 2>&1; then
    python3 -m venv "$task_cache/pio-venv"
    "$task_cache/pio-venv/bin/pip" install platformio
  fi
  [ -d "$task_bin" ] && PATH="$task_bin:$PATH" && export PATH
fi
if [ -d "$task_cache/platformio" ]; then
  # Native Windows tools need a Windows path when invoked through Git Bash.
  if command -v cygpath >/dev/null 2>&1; then
    PLATFORMIO_CORE_DIR=$(cygpath -w "$task_cache/platformio")
  else
    PLATFORMIO_CORE_DIR="$task_cache/platformio"
  fi
  export PLATFORMIO_CORE_DIR
fi
task_python() {
  if [ -x "$task_bin/python.exe" ]; then
    "$task_bin/python.exe" "$@"
  elif [ -x "$task_bin/python" ]; then
    "$task_bin/python" "$@"
  elif command -v python3 >/dev/null 2>&1; then
    python3 "$@"
  else
    python "$@"
  fi
}
pio_project() { set -- --project-dir . --project-conf config/esp32/platformio.ini "$@"; echo "$@"; }
usage='Usage: sh tools/build.sh [test|firmware|pipeline|flash|monitor|smoke] (default: test)'
case "${1:-test}" in
  test) cmake --preset host; cmake --build --preset host; ctest --preset host ;;
  firmware) task_python -B tools/pipeline.py --firmware-only --incremental ;;
  pipeline) task_python -B tools/pipeline.py ;;
  flash) platformio run $(pio_project) -t upload ${PORT:+--upload-port "$PORT"} ;;
  monitor) platformio device monitor -b 115200 ${PORT:+--port "$PORT"} ;;
  smoke)
    smoke_port="${PORT:-/dev/ttyUSB0}"
    mkdir -p build/config
    platformio run --project-dir tests/smoke -t upload --upload-port "$smoke_port"
    "$(dirname "$task_root")/backend/.venv/bin/python" -B tests/smoke/run.py --port "$smoke_port"
    ;;
  -h|--help|help) echo "$usage" ;;
  *) echo "$usage" >&2; exit 2 ;;
esac
