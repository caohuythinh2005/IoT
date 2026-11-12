#!/usr/bin/env bash
# Linux counterpart of dev.bat: forwards every argument to tools/dev.sh.
exec "$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)/tools/dev.sh" "$@"
