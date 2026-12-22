#!/usr/bin/env bash
# Local development mail catcher for the backend (never sends real mail).
#
#   connectivity/mail/mailpit.sh        SMTP on 127.0.0.1:1025, web inbox on http://127.0.0.1:8025
#
# The backend always does STARTTLS + login, so Mailpit is started with a self-signed certificate
# (created once in backend/data/mailpit/, which is git-ignored) and accepts any login.
# Point the backend at it in backend/.env:
#   DEMO_EMAIL=false  SMTP_HOST=127.0.0.1  SMTP_PORT=1025  SMTP_USER=locker@example.com  SMTP_PASSWORD=mailpit
set -euo pipefail

root="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)"
bin="$(command -v mailpit || true)"
[ -n "$bin" ] || [ -x "$root/.tools/bin/mailpit" ] && bin="$root/.tools/bin/mailpit"
[ -n "$bin" ] && [ -x "$bin" ] || bin="$HOME/.local/bin/mailpit"
[ -x "$bin" ] || { echo "mailpit not found. Install it from https://github.com/axllent/mailpit/releases" >&2; exit 1; }

dir="$root/backend/data/mailpit"
mkdir -p "$dir"
if [ ! -f "$dir/cert.pem" ] || [ ! -f "$dir/key.pem" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=localhost" \
    -keyout "$dir/key.pem" -out "$dir/cert.pem" >/dev/null 2>&1
  chmod 600 "$dir/key.pem"
fi

exec "$bin" --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 \
  --smtp-tls-cert "$dir/cert.pem" --smtp-tls-key "$dir/key.pem" \
  --smtp-auth-accept-any --database "$dir/mailpit.db"
