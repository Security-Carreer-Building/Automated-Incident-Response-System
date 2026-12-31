#!/usr/bin/env sh
set -eu
LOG_FILE="${1:-/var/log/air/direct-service.log}"
printf '%s direct service metric action completed\n' "$(date -Is)" >> "$LOG_FILE"
