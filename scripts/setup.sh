#!/usr/bin/env sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
  exec sudo -E "$0" "$@"
fi

REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
SERVICE_NAME=air-manager.service

if [ ! -r /etc/os-release ]; then
  echo "Cannot detect operating system: /etc/os-release is missing." >&2
  exit 1
fi
. /etc/os-release

PYTHON_MAJOR_MINOR="$(/usr/bin/python3 -c 'import sys; print(f"{sys.version_info.major}{sys.version_info.minor}")')"

echo "Installing AIR dependencies..."
case "$ID $ID_LIKE" in
  *opensuse*|*suse*|*sles*)
    YAML_PACKAGE="python${PYTHON_MAJOR_MINOR}-PyYAML"
    zypper --non-interactive refresh
    zypper --non-interactive install --no-recommends "$YAML_PACKAGE"
    if ! zypper --non-interactive install --no-recommends ansible-core; then
      zypper --non-interactive install --no-recommends ansible
    fi
    if ! command -v docker >/dev/null 2>&1; then
      zypper --non-interactive install --no-recommends docker
    fi
    ;;
  *debian*|*ubuntu*)
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y python3-yaml ansible
    if ! command -v docker >/dev/null 2>&1; then
      apt-get install -y docker.io
    fi
    ;;
  *)
    echo "Unsupported operating system: ${PRETTY_NAME:-$ID}" >&2
    echo "Supported: openSUSE/SLES, Debian, and Ubuntu." >&2
    exit 1
    ;;
esac

if ! /usr/bin/python3 -c 'import yaml' >/dev/null 2>&1; then
  echo "PyYAML is unavailable to /usr/bin/python3 after dependency installation." >&2
  exit 1
fi
if ! command -v ansible-playbook >/dev/null 2>&1; then
  echo "ansible-playbook is unavailable after dependency installation." >&2
  exit 1
fi
if command -v docker >/dev/null 2>&1; then
  systemctl enable --now docker.service
fi

install -d -m 0755 /opt/air/lib
install -d -m 0755 /etc/air/scripts /etc/air/playbooks
install -d -m 0750 /var/lib/air
install -d -m 0750 /var/log/air

echo "Installing AIR application..."
cp -a "$REPO_ROOT/src/." /opt/air/lib/
install -m 0644 "$REPO_ROOT/playbooks/restart_container.yml" /etc/air/playbooks/restart_container.yml
install -m 0755 "$REPO_ROOT/scripts/system/record_remediation.sh" /etc/air/scripts/record_remediation.sh
install -m 0755 "$REPO_ROOT/scripts/system/audit_direct_service.sh" /etc/air/scripts/audit_direct_service.sh

if [ ! -f /etc/air/config.yaml ]; then
  install -m 0640 "$REPO_ROOT/config/config.yaml" /etc/air/config.yaml
fi

cat >/etc/systemd/system/$SERVICE_NAME <<'UNIT'
[Unit]
Description=AIR mini automation manager
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /opt/air/lib/__main__.py --config /etc/air/config.yaml
WorkingDirectory=/opt/air/lib
Restart=always
RestartSec=5
User=root
Group=root

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now "$SERVICE_NAME"

echo "AIR installed."
echo "Config:    /etc/air/config.yaml"
echo "Scripts:   /etc/air/scripts/"
echo "Playbooks: /etc/air/playbooks/"
echo "Application: /opt/air/lib/"
echo "State:     /var/lib/air/state.json"
echo "Log:       /var/log/air/manager.log"
echo "Status:    systemctl status $SERVICE_NAME"
