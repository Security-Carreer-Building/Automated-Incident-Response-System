# AIR mini automation system

AIR is a flexible, systemd-managed Python automation daemon for monitoring containerized applications, microservices, and directly installed system services. It collects personalized metrics, evaluates safe trigger expressions, and executes personalized shell scripts or Ansible playbooks.

## What it does

- Runs as `air-manager.service` under systemd.
- Collects command, Docker, systemd, HTTP, and file metrics.
- Evaluates trigger expressions such as `error_count >= 5 and container_status == "running"`.
- Runs shell scripts or Ansible playbooks when triggers match.
- Supports per-trigger cooldown and one-time firing.
- Persists trigger state in `/var/lib/air/state.json`.
- Logs to `/var/log/air/manager.log`.

## Install on your computer

From the repository root:

```sh
sudo ./scripts/setup.sh
```

The setup script installs Python YAML support and Ansible, installs AIR under `/opt/air`, creates `/etc/air`, installs the systemd unit, and enables the service.

The setup script supports openSUSE/SLES, Debian, and Ubuntu. openSUSE/SLES uses `zypper`; Debian/Ubuntu use `apt`.

Uninstall:

```sh
sudo ./scripts/uninstall.sh
```

## Demo lab

The demo uses Docker Compose and three realistic scenarios:

1. An API container is stopped; AIR detects `exited` and runs an Ansible playbook to restart it.
2. Three simulated API errors are generated while the API and worker are healthy; AIR combines all three metrics and Ansible deploys a new recovery container.
3. A directly installed `docker.service` is active; AIR reads it through systemd and runs a direct-service audit script.

Run:

```sh
./demo/run_demo.sh
```

The script starts the Docker lab, stops/restarts the API, generates errors, runs AIR in one-shot mode, verifies the new recovery container, and prints the audit evidence.

## Important locations

| Purpose | Location |
|---|---|
| Main configuration | `/etc/air/config.yaml` |
| Personalized scripts | `/etc/air/scripts/` |
| Ansible playbooks | `/etc/air/playbooks/` |
| Application | `/opt/air/lib/` |
| Trigger state | `/var/lib/air/state.json` |
| Manager log | `/var/log/air/manager.log` |
| systemd unit | `/etc/systemd/system/air-manager.service` |

Repository example configuration is at `config/config.yaml`. Demo configuration is at `demo/config/demo.yaml`.

## Documentation

- [Configuration syntax](CONFIGURATION.md)
- [Manual](MANUAL.md)

## Basic commands

```sh
sudo systemctl status air-manager.service
sudo journalctl -u air-manager.service -f
sudo /usr/bin/python3 /opt/air/lib/__main__.py --config /etc/air/config.yaml --validate
sudo /usr/bin/python3 /opt/air/lib/__main__.py --config /etc/air/config.yaml --once
```
