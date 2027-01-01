#!/usr/bin/env sh
set -eu

DEMO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"

"$DEMO_DIR/scenarios/01_container_recovery.sh"
"$DEMO_DIR/scenarios/02_incident_escalation.sh"
"$DEMO_DIR/scenarios/03_direct_service.sh"
"$DEMO_DIR/scenarios/04_backup_restore.sh"

echo "All four demo scenarios completed."
