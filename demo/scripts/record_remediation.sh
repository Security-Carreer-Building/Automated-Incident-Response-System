#!/usr/bin/env sh
set -eu
LOG_FILE="${1:-/tmp/air-demo-remediation.log}"
printf '%s ERROR burst handled by AIR demo scenario\n' "$(date -Is)" >> "$LOG_FILE"
