#!/usr/bin/env bash
# Start, stop and inspect every background process the system needs, except the Wokwi simulator:
#
#   broker    local MQTT broker           127.0.0.1:1883   tools/dev.sh broker
#   mailpit   development mail catcher    127.0.0.1:1025 (SMTP), http://127.0.0.1:8025 (inbox)
#   backend   FastAPI + MQTT gateway      http://127.0.0.1:8000
#   web       Vite dev server             http://localhost:5173
#
# Usage: tools/stack.sh [start|stop|restart|clean-db|status|logs|firmware] [service ...]      (default: start)
#   start     [service ...]   stop, build the Wokwi image and launch services
#   stop      [service ...]   stop them (also stops copies of ours started some other way)
#   restart   [service ...]   stop, build the Wokwi image, then start
#   clean-db                  wipe backend SQLite databases (smart_locker.db, device.sqlite3)
#   firmware                  build the ESP32 image with the Wokwi profile and stage it (simulation/build/wokwi)
#   status                    show what is running
#   logs      [service]       follow a service's log (all of them if none is given)
#
# Options:
#   --clean-db                wipe the databases on start or restart (they are kept by default)
#   --skip-firmware           skip building the Wokwi image
#   --lan                     open the API (not the web app) to phones and computers on the local network
#
# Logs and pid files live in .run/ (git-ignored). Start Wokwi yourself from VS Code afterwards.
set -uo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
run="$root/.run"
ALL=(broker mailpit backend web)

port()    { case "$1" in broker) echo 1883;; mailpit) echo 1025;; backend) echo 8000;; web) echo 5173;; esac; }
url()     { case "$1" in broker) echo "http://127.0.0.1:1883";; mailpit) echo "http://127.0.0.1:8025";;
                         backend) echo "http://127.0.0.1:8000";; web) echo "http://localhost:5173";; esac; }
listener() {
  local p
  p="$(ss -ltnpH "sport = :$(port "$1")" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)"
  if [ -z "$p" ]; then
    case "$1" in
      mailpit) p="$(pgrep -x mailpit 2>/dev/null | head -1 || true)" ;;
    esac
  fi
  echo "$p"
}
listening() { ss -ltnH "sport = :$(port "$1")" 2>/dev/null | grep -q .; }
is_ours() {
  [ -n "$1" ] || return 1
  [ -r "/proc/$1/cmdline" ] && tr '\0' ' ' < "/proc/$1/cmdline" | grep -qF "$root"
}

build_firmware() {
  echo "Building the Wokwi firmware image:"
  sh "$root/simulation/tools/build.sh" wokwi || return 1
}

check() {
  case "$1" in
    broker|backend)
      if [ ! -x "$root/backend/.venv/bin/python" ]; then
        echo "backend/.venv missing: running tools/dev.sh setup..."
        "$root/tools/dev.sh" setup || return 1
      fi
      ;;
    mailpit)
      command -v mailpit >/dev/null || [ -x "$root/.tools/bin/mailpit" ] || [ -x "$HOME/.local/bin/mailpit" ] \
        || { echo "mailpit not installed (see connectivity/mail/mailpit.sh)" >&2; return 1; }
      ;;
    web)
      if [ ! -d "$root/web/node_modules" ]; then
        echo "web/node_modules missing: running 'npm install' in web/..."
        (cd "$root/web" && npm install) || return 1
      fi
      ;;
  esac
}

launch() {  # run in its own session (own process group) so it survives this shell and can be stopped as a group
  case "$1" in
    broker)   setsid nohup "$root/tools/dev.sh" broker   >"$run/$1.log" 2>&1 < /dev/null & ;;
    mailpit)  setsid nohup "$root/connectivity/mail/mailpit.sh"      >"$run/$1.log" 2>&1 < /dev/null & ;;
    backend)  setsid nohup "$root/tools/dev.sh" backend  >"$run/$1.log" 2>&1 < /dev/null & ;;
    web) (cd "$root/web" && setsid nohup npm run dev >"$run/$1.log" 2>&1 < /dev/null &) ;;
  esac
  echo $! > "$run/$1.pid"
}

start_one() {
  local s="$1" i pid
  if listening "$s"; then
    pid="$(listener "$s")"
    [ -n "$pid" ] && pid=" (pid $pid)"
    echo "  $s: already running  $(url "$s")$pid"
    return 0
  fi
  check "$s" || return 1
  launch "$s"
  for i in $(seq 1 60); do
    if listening "$s"; then
      pid="$(listener "$s")"
      [ -n "$pid" ] && pid=" (pid $pid)"
      echo "  $s: started  $(url "$s")$pid"
      return 0
    fi
    sleep 0.5
  done
  echo "  $s: did NOT start within 30 s; last log lines:" >&2
  tail -n 8 "$run/$s.log" 2>/dev/null | sed 's/^/      /' >&2
  return 1
}

stop_one() {
  local s="$1" pid pgid="" i found=0
  if [ -f "$run/$s.pid" ]; then
    pid="$(cat "$run/$s.pid")"
    if kill -0 "$pid" 2>/dev/null && is_ours "$pid"; then
      pgid="$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')"
      [ -n "$pgid" ] && kill -TERM -- "-$pgid" 2>/dev/null && found=1
    fi
    rm -f "$run/$s.pid"
  fi
  pid="$(listener "$s")"   # something of ours started by hand, or left over, still holds the port
  if [ -n "$pid" ]; then
    if is_ours "$pid"; then
      kill -TERM "$pid" 2>/dev/null && found=1
    else
      echo "  $s: port $(port "$s") is used by external process (pid $pid); leaving it alone"
      return 0
    fi
  elif listening "$s"; then
    echo "  $s: port $(port "$s") is used by external process; leaving it alone"
    return 0
  fi
  if [ "$found" = 1 ]; then
    for i in $(seq 1 20); do listening "$s" || break; sleep 0.25; done
    if listening "$s"; then echo "  $s: still listening after SIGTERM" >&2; return 1; fi
    echo "  $s: stopped"
  else
    echo "  $s: was not running"
  fi
}

clean_database() {
  echo "Cleaning old databases:"
  local backend_dir="$root/backend"
  local files=(
    "$backend_dir/smart_locker.db"
    "$backend_dir/smart_locker.db-wal"
    "$backend_dir/smart_locker.db-shm"
    "$backend_dir/smart_locker.db-journal"
    "$backend_dir/data/device.sqlite3"
    "$backend_dir/data/device.sqlite3-wal"
    "$backend_dir/data/device.sqlite3-shm"
    "$backend_dir/data/device.sqlite3-journal"
  )
  if [ -f "$backend_dir/.env" ]; then
    local env_db env_dev
    env_db="$(sed -n 's/^DATABASE_URL=sqlite:\/\/\///p' "$backend_dir/.env" | tr -d '\r"' || true)"
    if [ -n "$env_db" ]; then
      case "$env_db" in
        /*) files+=("$env_db" "$env_db-wal" "$env_db-shm" "$env_db-journal") ;;
        *)  files+=("$backend_dir/$env_db" "$backend_dir/$env_db-wal" "$backend_dir/$env_db-shm" "$backend_dir/$env_db-journal") ;;
      esac
    fi
    env_dev="$(sed -n 's/^DEVICE_DB=//p' "$backend_dir/.env" | tr -d '\r"' || true)"
    if [ -n "$env_dev" ]; then
      case "$env_dev" in
        /*) files+=("$env_dev" "$env_dev-wal" "$env_dev-shm" "$env_dev-journal") ;;
        *)  files+=("$backend_dir/$env_dev" "$backend_dir/$env_dev-wal" "$backend_dir/$env_dev-shm" "$backend_dir/$env_dev-journal") ;;
      esac
    fi
  fi

  local count=0
  for f in "${files[@]}"; do
    if [ -e "$f" ]; then
      rm -f "$f"
      echo "  Removed: $(basename "$f")"
      count=$((count + 1))
    fi
  done
  if [ $count -eq 0 ]; then
    echo "  No old database files found (already clean)."
  fi
}

status() {
  local s pid
  printf '%-9s %-6s %-8s %s\n' SERVICE PORT PID URL
  for s in "${ALL[@]}"; do
    if listening "$s"; then
      pid="$(listener "$s")"
      [ -n "$pid" ] || pid="ext"
      printf '%-9s %-6s %-8s %s\n' "$s" "$(port "$s")" "$pid" "$(url "$s")"
    else
      printf '%-9s %-6s %-8s %s\n' "$s" "$(port "$s")" "-" "(stopped)"
    fi
  done
}

cmd=""
build_fw=0
skip_fw=0
clean_db=0 # keep the databases: they hold the parcels now in the cabinet
raw_services=()

for arg in "$@"; do
  case "$arg" in
    --skip-firmware|--no-firmware)
      skip_fw=1
      ;;
    --lan)
      export BACKEND_HOST=0.0.0.0
      ;;
    --keep-db|--no-clean|--no-clean-db)
      clean_db=0
      ;;
    --clean-db|--reset-db)
      clean_db=1
      ;;
    start|stop|restart|status|logs|clean-db|reset-db|-h|--help|help)
      if [ -z "$cmd" ]; then
        cmd="$arg"
      else
        raw_services+=("$arg")
      fi
      ;;
    firmware)
      if [ -z "$cmd" ]; then
        cmd="firmware"
      else
        build_fw=1
      fi
      ;;
    *)
      raw_services+=("$arg")
      ;;
  esac
done

[ -z "$cmd" ] && cmd="start"

if [ "$cmd" = "firmware" ]; then
  mkdir -p "$run"
  build_firmware
  exit $?
fi

if [ "$cmd" = "clean-db" ] || [ "$cmd" = "reset-db" ]; then
  echo "Stopping backend if running:"
  stop_one backend || true
  clean_database
  exit 0
fi

if [ ${#raw_services[@]} -eq 0 ]; then
  services=("${ALL[@]}")
  [ "$skip_fw" = 0 ] && build_fw=1
else
  services=("${raw_services[@]}")
fi

for s in "${services[@]}"; do
  case " ${ALL[*]} " in *" $s "*) ;; *) echo "Unknown service '$s' (choose from: ${ALL[*]} firmware)" >&2; exit 2 ;; esac
done
mkdir -p "$run"

rc=0
case "$cmd" in
  start|restart)
           echo "Stopping:"; for s in "${services[@]}"; do stop_one "$s" || true; done
           if [ "$clean_db" = 1 ]; then
             case " ${services[*]} " in
               *" backend "*) clean_database ;;
             esac
           fi
           if [ "$build_fw" = 1 ]; then
             build_firmware || rc=1
           fi
           echo "Starting:"; for s in "${services[@]}"; do start_one "$s" || rc=1; done
           [ $rc = 0 ] && echo "Logs: $run/*.log   (tools/stack.sh logs)   Start Wokwi from VS Code now." ;;
  stop)    echo "Stopping:"; for s in "${services[@]}"; do stop_one "$s" || rc=1; done ;;
  status)  status ;;
  logs)    files=(); for s in "${services[@]}"; do [ -f "$run/$s.log" ] && files+=("$run/$s.log"); done
           [ ${#files[@]} -gt 0 ] || { echo "No logs yet in $run" >&2; exit 1; }
           exec tail -n 30 -F "${files[@]}" ;;
  -h|--help|help) sed -n '2,25p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
  *)       echo "Usage: tools/stack.sh [start|stop|restart|clean-db|status|logs|firmware] [service ...]" >&2; exit 2 ;;
esac
exit $rc
