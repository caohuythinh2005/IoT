#!/usr/bin/env bash
# Run only the web app, against a backend that is already running elsewhere (for example on Cloud Run).
#
# Usage: tools/web.sh [API base URL]     e.g. tools/web.sh https://<service URL>/api/v1
#
# Without an argument the URL comes from VITE_API_BASE_URL in web/.env.local. Stop with Ctrl+C.
set -euo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
url="${1:-$(sed -n 's/^VITE_API_BASE_URL=//p' "$root/web/.env.local" 2>/dev/null | tr -d '\r' | tail -n1 || true)}"
if [ -z "$url" ]; then
  echo "No API address: pass it as an argument or set VITE_API_BASE_URL in web/.env.local" >&2
  exit 1
fi
export VITE_API_BASE_URL="${url%/}"

"$root/tools/stack.sh" stop web
cd "$root/web"
[ -d node_modules ] || npm install
echo "API: $VITE_API_BASE_URL"
# The backend accepts only http://localhost:5173, so never fall back to another port.
exec npm run dev -- --port 5173 --strictPort
