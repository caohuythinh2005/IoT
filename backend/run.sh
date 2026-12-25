#!/usr/bin/env bash
# Native Linux launcher for the Smart Locker backend (counterpart of the `backend`,
# `broker`, `setup` and `test` targets in tools/dev.ps1). Run it from anywhere.
#
#   ./run.sh setup     create .venv and install dependencies
#   ./run.sh           start the API (same as `run`); runs setup first if needed
#   ./run.sh broker    start the loopback-only dev MQTT broker (127.0.0.1:1883)
#   ./run.sh test      run the backend unit tests
#   ./run.sh sim       run the C firmware simulator through the MQTT bridge
#                      (build it first: cd ../firmware && sh tools/build.sh host)
#
# Environment overrides: HOST (127.0.0.1), PORT (8000), PYTHON (python3).
set -euo pipefail

# The backend resolves DATABASE_URL, DEVICE_DB and DEVICE_KEY_FILE relative to the
# working directory, so it must always run from backend/.
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

VENV=.venv
PY="$VENV/bin/python"
STAMP="$VENV/.setup-complete"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

die() { echo "error: $*" >&2; exit 1; }

setup() {
  local bootstrap="${PYTHON:-python3}"
  command -v "$bootstrap" >/dev/null || die "$bootstrap not found; install Python 3.10+ (e.g. sudo apt install python3 python3-venv)"
  "$bootstrap" -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
    || die "Python 3.10+ is required (found $("$bootstrap" -V 2>&1))"
  if [ ! -x "$PY" ]; then
    "$bootstrap" -m venv "$VENV" \
      || die "could not create the virtual environment (Debian/Ubuntu: sudo apt install python3-venv)"
  fi
  # requirements-dev.txt = runtime deps + httpx and amqtt (needed by `broker` and `test`).
  "$PY" -m pip install --quiet --upgrade pip
  "$PY" -m pip install -r requirements-dev.txt
  touch "$STAMP"
  echo "Setup complete: $VENV"
}

# The stamp is written only after a full install, so an interrupted setup is redone.
ensure_env() { [ -x "$PY" ] && [ -f "$STAMP" ] || setup; }

# Read MQTT host/port the same way the app does: environment > ../.env.shared.local > .env > default.
dotenv() { cat .env ../.env.shared.local 2>/dev/null | tr -d '\r' | sed -n "s/^$1=//p" | tail -n1 || true; }

check_broker() {
  local host="${MQTT_BROKER_HOST:-$(dotenv MQTT_BROKER_HOST)}" port="${MQTT_BROKER_PORT:-$(dotenv MQTT_BROKER_PORT)}"
  host="${host:-127.0.0.1}"; port="${port:-1883}"
  if ! (exec 3<>"/dev/tcp/$host/$port") 2>/dev/null; then
    echo "warning: no MQTT broker reachable at $host:$port." >&2
    echo "         The API will start, but deposits return 503 until a broker is up" >&2
    echo "         (run './run.sh broker' in another terminal, or use mosquitto)." >&2
  fi
}

run_api() {
  ensure_env
  check_broker
  [ "$HOST" = 127.0.0.1 ] || "$PY" -m app.manage check-network
  # One worker only: the process owns the single MQTT client for this device.
  exec "$PY" -m uvicorn app.main:app --host "$HOST" --port "$PORT"
}

case "${1:-run}" in
  setup)  setup ;;
  run)    run_api ;;
  broker) ensure_env; exec "$PY" ../connectivity/broker/local_broker.py ;;
  test)   ensure_env; exec "$PY" -B -m unittest discover -s tests -v ;;
  sim)
    ensure_env
    sim="../simulation/build/host/host/locker_sim"
    [ -x "$sim" ] || die "simulator not built; run: (cd ../firmware && sh tools/build.sh host)"
    # Type one JSON action per line into this terminal (see docs/integration.md walkthrough).
    exec "$PY" ../simulation/bridge/bridge.py --sim "$sim" ;;
  -h|--help|help) sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
  *) die "unknown command '$1' (use: setup | run | broker | test | sim)" ;;
esac
