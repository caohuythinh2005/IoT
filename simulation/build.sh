#!/usr/bin/env sh
# Linux counterpart of build.bat. Targets: host (default), test, demo, wokwi.
exec sh "$(dirname "$0")/tools/build.sh" "${1:-host}"
