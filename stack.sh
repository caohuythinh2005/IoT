#!/usr/bin/env bash
# Forwards every argument to tools/stack.sh.
exec "$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)/tools/stack.sh" "$@"
