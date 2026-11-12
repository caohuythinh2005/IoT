#!/usr/bin/env sh
# Linux counterpart of build.bat: default target is `host`, then tools/build.sh
# (the counterpart of tools/build.ps1) does the work.
case "${1:-}" in
  --help|help|-h)
    echo 'Usage: build.sh [host|test|firmware|pipeline|demo]'
    echo 'Default: host - configure and build the PC simulator with CMake.'
    exit 0 ;;
esac
exec sh "$(dirname "$0")/tools/build.sh" "${1:-host}"
