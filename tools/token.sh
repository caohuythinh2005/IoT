#!/usr/bin/env bash
# Print an access token: tools/token.sh [username] [--api URL]     (default user: shipper)
set -euo pipefail
[ $# -gt 0 ] && [ "${1#-}" = "$1" ] || set -- shipper "$@"
exec python3 "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/get_token.py" "$@"
