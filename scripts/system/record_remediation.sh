#!/usr/bin/env sh
set -eu
LOG_FILE="${1:-/var/log/air/remediation.log}"
printf '%s remediation action completed\n' "$(date -Is)" >> "$LOG_FILE"
