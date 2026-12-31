#!/usr/bin/env sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
  exec sudo -E "$0" "$@"
fi

SERVICE_NAME=air-manager.service
systemctl disable --now "$SERVICE_NAME" 2>/dev/null || true
rm -f "/etc/systemd/system/$SERVICE_NAME"
systemctl daemon-reload

rm -rf /opt/air
rm -rf /etc/air
rm -rf /var/lib/air
rm -rf /var/log/air

echo "AIR removed."
