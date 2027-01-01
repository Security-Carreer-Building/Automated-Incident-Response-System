#!/usr/bin/env sh
set -eu

DEMO_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DEMO_DIR/.." && pwd)"
cd "$REPO_ROOT"

docker compose -f demo/docker-compose.yml up -d --build --force-recreate
rm -f /tmp/air-demo-state.json /tmp/air-demo-manager.log

echo "Scenario 1: container recovery"
docker stop air-demo-api >/dev/null
PYTHONPATH=src python3 -m air_manager --config demo/config/01-container-recovery.yaml --once
docker inspect --format '{{.State.Status}}' air-demo-api

for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS http://localhost:18080/health >/dev/null; then break; fi
  sleep 1
done
curl -fsS http://localhost:18080/health >/dev/null
