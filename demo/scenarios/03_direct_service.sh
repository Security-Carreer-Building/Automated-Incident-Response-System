#!/usr/bin/env sh
set -eu

DEMO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DEMO_DIR/.." && pwd)"
cd "$REPO_ROOT"

rm -f /tmp/air-demo-state.json /tmp/air-demo-manager.log /tmp/air-demo-direct-service.log

echo "Scenario 3: direct systemd service"
PYTHONPATH=src python3 -m air_manager --config demo/config/03-direct-service.yaml --once
cat /tmp/air-demo-direct-service.log
