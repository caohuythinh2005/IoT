#!/usr/bin/env sh
# Linux counterpart of build.bat; tools/build.sh (counterpart of tools/build.ps1) does the work.
case "${1:-}" in
  --help|help|-h)
    echo 'Usage: build.sh [test|firmware|pipeline|flash|monitor|smoke]'
    echo 'Default: test - build the portable core for the PC and run the unit tests.'
    echo 'flash/monitor use the serial port in $PORT, or the one PlatformIO detects.'
    echo 'smoke: flash the Wi-Fi/MQTT smoke-test image and run it (tests/smoke/README.md).'
    exit 0 ;;
esac
exec sh "$(dirname "$0")/tools/build.sh" "${1:-test}"
