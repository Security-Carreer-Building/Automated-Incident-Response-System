#!/usr/bin/env sh
set -eu

DEMO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DEMO_DIR/.." && pwd)"
cd "$REPO_ROOT"

docker compose -f demo/docker-compose.yml down -v >/dev/null
docker compose -f demo/docker-compose.yml up -d --build
rm -f /tmp/air-demo-state.json /tmp/air-demo-manager.log /tmp/air-demo-backup-request /tmp/air-demo-backup.log /tmp/air-demo-restore.log

echo "Scenario 4: backup and restore"
docker exec air-demo-backup-app sh -c "mkdir -p /data/app && printf 'original-data\n' > /data/app/app.txt"
printf 'backup\n' > /tmp/air-demo-backup-request
PYTHONPATH=src python3 -m air_manager --config demo/config/04-backup-restore.yaml --once
docker exec air-demo-backup-app sh -c "ls -l /data/backups/latest.tgz"
cat /tmp/air-demo-backup.log

docker exec air-demo-backup-app sh -c "printf 'corrupted-data\n' > /data/app/app.txt"
printf 'restore\n' > /tmp/air-demo-backup-request
PYTHONPATH=src python3 -m air_manager --config demo/config/04-backup-restore.yaml --once
docker exec air-demo-backup-app sh -c "cat /data/app/app.txt"
cat /tmp/air-demo-restore.log
