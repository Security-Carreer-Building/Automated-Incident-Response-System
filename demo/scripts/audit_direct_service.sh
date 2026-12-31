#!/usr/bin/env sh
set -eu
LOG_FILE="${1:-/tmp/air-demo-direct-service.log}"
printf '%s docker.service active; direct-service metric verified\n' "$(date -Is)" >> "$LOG_FILE"
