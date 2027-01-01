#!/usr/bin/env sh
set -eu

DEMO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DEMO_DIR/.." && pwd)"
cd "$REPO_ROOT"

docker compose -f demo/docker-compose.yml up -d --build --force-recreate
rm -f /tmp/air-demo-state.json /tmp/air-demo-manager.log /tmp/air-demo-recovery.log
docker rm -f air-demo-recovery >/dev/null 2>&1 || true

echo "Scenario 2: incident escalation and recovery container"
for _ in 1 2 3; do
  curl -sS -o /dev/null -w "%{http_code}\n" http://localhost:18080/error
done
PYTHONPATH=src python3 -m air_manager --config demo/config/02-incident-escalation.yaml --once
docker inspect --format '{{.Name}} {{.State.Status}} {{index .Config.Labels "air.demo.recovery"}}' air-demo-recovery
cat /tmp/air-demo-recovery.log
docker rm -f air-demo-recovery >/dev/null
