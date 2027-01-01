#!/usr/bin/env sh
set -eu

REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$REPO_ROOT"

docker compose -f demo/docker-compose.yml up -d --build --force-recreate
docker compose -f demo/docker-compose.yml ps

rm -f /tmp/air-demo-state.json /tmp/air-demo-manager.log /tmp/air-demo-recovery.log /tmp/air-demo-direct-service.log
docker rm -f air-demo-recovery >/dev/null 2>&1 || true

echo "Scenario 1: stopping API container..."
docker stop air-demo-api >/dev/null
PYTHONPATH=src python3 -m air_manager --config demo/config/demo.yaml --once
docker inspect --format '{{.State.Status}}' air-demo-api

echo "Waiting for API health..."
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS http://localhost:18080/health >/dev/null; then break; fi
  sleep 1
done
curl -fsS http://localhost:18080/health >/dev/null

echo "Scenario 2: creating three simulated API errors..."
for _ in 1 2 3; do
  curl -sS -o /dev/null -w "%{http_code}\n" http://localhost:18080/error
done
PYTHONPATH=src python3 -m air_manager --config demo/config/demo.yaml --once
docker inspect --format '{{.Name}} {{.State.Status}} {{index .Config.Labels "air.demo.recovery"}}' air-demo-recovery
cat /tmp/air-demo-recovery.log
docker rm -f air-demo-recovery >/dev/null

echo "Scenario 3: direct systemd service metric..."
PYTHONPATH=src python3 -m air_manager --config demo/config/demo.yaml --once
cat /tmp/air-demo-direct-service.log

echo "Demo complete. Logs:"
echo "  /tmp/air-demo-manager.log"
echo "  /tmp/air-demo-recovery.log"
echo "  /tmp/air-demo-direct-service.log"
