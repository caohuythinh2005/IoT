#!/usr/bin/env bash
# Start, stop and inspect every background process the system needs, except the Wokwi simulator:
#
#   broker    local MQTT broker           127.0.0.1:1883   tools/dev.sh broker
#   mailpit   development mail catcher    127.0.0.1:1025 (SMTP), http://127.0.0.1:8025 (inbox)
#   backend   FastAPI + MQTT gateway      http://127.0.0.1:8000
#   frontend  Vite dev server             http://localhost:5173
#
# Usage: tools/stack.sh [start|stop|restart|status|logs] [service ...]      (default: start)
#   start   [service ...]   launch the services (all of them by default), wait until each listens
#   stop    [service ...]   stop them (also stops copies of ours started some other way)
#   restart [service ...]   stop, then start
#   status                  show what is running
#   logs    [service]       follow a service's log (all of them if none is given)
#
# Logs and pid files live in .run/ (git-ignored). Start Wokwi yourself from VS Code afterwards.
set -uo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
run="$root/.run"
ALL=(broker mailpit backend frontend)

port()    { case "$1" in broker) echo 1883;; mailpit) echo 1025;; backend) echo 8000;; frontend) echo 5173;; esac; }
url()     { case "$1" in broker) echo "mqtt://127.0.0.1:1883";; mailpit) echo "http://127.0.0.1:8025";;
                         backend) echo "http://127.0.0.1:8000";; frontend) echo "http://localhost:5173";; esac; }
listener() { ss -ltnpH "sport = :$(port "$1")" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2; }
listening() { ss -ltnH "sport = :$(port "$1")" 2>/dev/null | grep -q .; }
is_ours() { [ -r "/proc/$1/cmdline" ] && tr '\0' ' ' < "/proc/$1/cmdline" | grep -qF "$root"; }

check() {
  case "$1" in
    broker|backend) [ -x "$root/backend/.venv/bin/python" ] || { echo "backend/.venv missing: run tools/dev.sh setup" >&2; return 1; } ;;
    mailpit)  command -v mailpit >/dev/null || [ -x "$HOME/.local/bin/mailpit" ] \
                || { echo "mailpit not installed (see tools/mailpit.sh)" >&2; return 1; } ;;
    frontend) [ -d "$root/frontend/node_modules" ] || { echo "frontend/node_modules missing: run 'npm install' in frontend/" >&2; return 1; } ;;
  esac
}

launch() {  # run in its own session (own process group) so it survives this shell and can be stopped as a group
  case "$1" in
    broker)   setsid nohup "$root/tools/dev.sh" broker   >"$run/$1.log" 2>&1 < /dev/null & ;;
    mailpit)  setsid nohup "$root/tools/mailpit.sh"      >"$run/$1.log" 2>&1 < /dev/null & ;;
    backend)  setsid nohup "$root/tools/dev.sh" backend  >"$run/$1.log" 2>&1 < /dev/null & ;;
    frontend) (cd "$root/frontend" && setsid nohup npm run dev >"$run/$1.log" 2>&1 < /dev/null &) ;;
  esac
  echo $! > "$run/$1.pid"
}

start_one() {
  local s="$1" i
  if listening "$s"; then echo "  $s: already running on port $(port "$s") (pid $(listener "$s"))"; return 0; fi
  check "$s" || return 1
  launch "$s"
  for i in $(seq 1 60); do
    listening "$s" && { echo "  $s: started  $(url "$s")  (pid $(listener "$s"))"; return 0; }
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
    if is_ours "$pid"; then kill -TERM "$pid" 2>/dev/null && found=1
    else echo "  $s: port $(port "$s") is used by pid $pid, which is not ours; leaving it alone" >&2; return 1; fi
  fi
  for i in $(seq 1 20); do listening "$s" || break; sleep 0.25; done
  if listening "$s"; then echo "  $s: still listening after SIGTERM" >&2; return 1; fi
  [ "$found" = 1 ] && echo "  $s: stopped" || echo "  $s: was not running"
}

status() {
  local s pid
  printf '%-9s %-6s %-8s %s\n' SERVICE PORT PID URL
  for s in "${ALL[@]}"; do
    if listening "$s"; then pid="$(listener "$s")"; printf '%-9s %-6s %-8s %s\n' "$s" "$(port "$s")" "$pid" "$(url "$s")"
    else printf '%-9s %-6s %-8s %s\n' "$s" "$(port "$s")" "-" "(stopped)"; fi
  done
}

cmd="${1:-start}"; [ $# -gt 0 ] && shift
services=("$@"); [ ${#services[@]} -eq 0 ] && services=("${ALL[@]}")
for s in "${services[@]}"; do
  case " ${ALL[*]} " in *" $s "*) ;; *) echo "Unknown service '$s' (choose from: ${ALL[*]})" >&2; exit 2 ;; esac
done
mkdir -p "$run"

rc=0
case "$cmd" in
  start)   echo "Starting:"; for s in "${services[@]}"; do start_one "$s" || rc=1; done
           [ $rc = 0 ] && echo "Logs: $run/*.log   (tools/stack.sh logs)   Start Wokwi from VS Code now." ;;
  stop)    echo "Stopping:"; for s in "${services[@]}"; do stop_one "$s" || rc=1; done ;;
  restart) echo "Stopping:"; for s in "${services[@]}"; do stop_one "$s" || rc=1; done
           echo "Starting:"; for s in "${services[@]}"; do start_one "$s" || rc=1; done ;;
  status)  status ;;
  logs)    files=(); for s in "${services[@]}"; do [ -f "$run/$s.log" ] && files+=("$run/$s.log"); done
           [ ${#files[@]} -gt 0 ] || { echo "No logs yet in $run" >&2; exit 1; }
           exec tail -n 30 -F "${files[@]}" ;;
  -h|--help|help) sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
  *)       echo "Usage: tools/stack.sh [start|stop|restart|status|logs] [service ...]" >&2; exit 2 ;;
esac
exit $rc
