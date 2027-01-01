# AIR manual

## Architecture

AIR has five main parts:

1. `air_manager.config_parser` validates YAML and resolves relative paths.
2. `air_manager.metrics` collects command, Docker, systemd, HTTP, and file values.
3. `air_manager.triggers` validates and evaluates safe expressions.
4. `air_manager.actions` executes scripts or Ansible playbooks.
5. `air_manager.manager` schedules scenarios, applies cooldown/once state, logs, and persists state.

The systemd service runs the Python manager continuously. Each scenario has its own interval. The manager loop wakes at the configured poll interval and runs scenarios whose next run time has arrived.

## Installation

```sh
cd /home/brendanlinux/Projects/air
sudo ./scripts/setup.sh
```

The setup script:

- installs `python3-yaml` and Ansible
- installs Docker if `docker` is unavailable
- copies application files to `/opt/air/lib`
- creates `/etc/air/scripts` and `/etc/air/playbooks`
- copies the example configuration if `/etc/air/config.yaml` does not exist
- copies example scripts/playbook
- creates `/etc/systemd/system/air-manager.service`
- enables and starts the service

On openSUSE/SLES, dependencies are installed with `zypper`. The script detects `/usr/bin/python3`'s major/minor version and installs the matching `python<version>-PyYAML` package, then installs `ansible-core` (falling back to `ansible`) and Docker. Debian/Ubuntu use `apt`.

The setup script explicitly enables and starts `docker.service` when Docker is installed.

Existing `/etc/air/config.yaml` is preserved during setup.

## Installed locations

| Item | Location |
|---|---|
| Application | `/opt/air/lib/` |
| Configuration | `/etc/air/config.yaml` |
| Personalized scripts | `/etc/air/scripts/` |
| Personalized playbooks | `/etc/air/playbooks/` |
| State | `/var/lib/air/state.json` |
| Log | `/var/log/air/manager.log` |
| systemd unit | `/etc/systemd/system/air-manager.service` |

The repository example configuration is `config/config.yaml`. The demo configuration is `demo/config/demo.yaml`.

## Service commands

```sh
sudo systemctl status air-manager.service
sudo systemctl restart air-manager.service
sudo systemctl stop air-manager.service
sudo journalctl -u air-manager.service -f
```

Validate configuration:

```sh
sudo /usr/bin/python3 /opt/air/lib/__main__.py --config /etc/air/config.yaml --validate
```

Run once:

```sh
sudo /usr/bin/python3 /opt/air/lib/__main__.py --config /etc/air/config.yaml --once
```

## Designing a scenario

1. Define metrics that describe the desired state.
2. Give each metric a unique name.
3. Write a trigger expression using those names.
4. Attach a script or Ansible playbook action.
5. Set interval, cooldown, and `once` behavior.
6. Validate and run once.
7. Enable the scenario and restart the service.

Example:

```yaml
- name: api-health
  interval_seconds: 5
  metrics:
    - name: api_status
      source: http
      url: http://localhost:8080/health
      key: status
  triggers:
    - name: api-not-ok
      expression: api_status != "ok"
      cooldown_seconds: 60
      action:
        type: script
        path: /etc/air/scripts/restart_api.sh
```

## Flexibility

Personalized scenarios can combine metrics:

```yaml
expression: container_status == "exited" and error_count >= 5
```

A command metric can execute any local command, including a custom script. A file metric can read JSON from another application. HTTP metrics can read application APIs. Docker metrics can inspect containers. systemd metrics can read directly installed services.

Actions are intentionally separate from triggers. The same script or playbook can be reused by many scenarios, and `extra_vars`/arguments personalize the action.

## Demo lab

The demo uses Docker Compose:

```sh
./demo/run_demo.sh
```

### Scenario 1: container recovery

The demo script stops `air-demo-api`. The container metric reports `Status: exited`. The trigger runs `demo/playbooks/restart_container.yml`, which uses Ansible's `command` module to run `docker restart air-demo-api`.

### Scenario 2: incident escalation and recovery container

The demo script requests `/error` three times. The command metric counts `ERROR` lines in Docker logs. Docker metrics also check that the API and worker containers are running. The trigger fires only when all three conditions match:

```text
error_count >= 3
api_status == "running"
worker_status == "running"
```

The trigger runs `demo/playbooks/deploy_recovery_container.yml`. Ansible removes any old recovery container, runs a new `demo-api:latest` container named `air-demo-recovery` on the Compose network, labels it as a recovery container, and writes evidence to `/tmp/air-demo-recovery.log`.

This demonstrates that a personalized trigger can create infrastructure, not merely restart an existing container.

### Scenario 3: direct installed service

The systemd metric reads `docker.service` and extracts `active`. When it is `active`, the trigger runs `demo/scripts/audit_direct_service.sh`, which writes evidence to `/tmp/air-demo-direct-service.log`.

The demo uses a real Docker service target. It does not stop Docker.

### Scenario 4: backup and restore

The backup app container uses the named `air-demo-data` volume on the dedicated `air-demo-network` bridge network. The scenario metric reads `/tmp/air-demo-backup-request`.

When the file contains `backup`, the trigger runs `demo/playbooks/backup_container_data.yml`. Ansible executes inside `air-demo-backup-app`, creates a timestamped archive in `/data/backups`, and updates `/data/backups/latest.tgz`.

After the data is deliberately changed to `corrupted-data`, the demo writes `restore` to the request file. The restore trigger runs `demo/playbooks/restore_container_data.yml`, which removes the application directory, recreates it, extracts `latest.tgz`, and restores `original-data`.

## Independent scenario scripts

Each scenario has a separate executable script and configuration:

```text
demo/scenarios/01_container_recovery.sh
demo/config/01-container-recovery.yaml

demo/scenarios/02_incident_escalation.sh
demo/config/02-incident-escalation.yaml

demo/scenarios/03_direct_service.sh
demo/config/03-direct-service.yaml

demo/scenarios/04_backup_restore.sh
demo/config/04-backup-restore.yaml
```

Run a scenario directly from the repository root. Scenario 1 and 2 reset/recreate the Compose lab, scenario 3 reads `docker.service`, and scenario 4 resets the named volume before creating a fresh backup/restore test.

## Troubleshooting

- `configuration error`: run `--validate` and inspect the YAML.
- Metric failed: inspect the manager log and test the command/docker/systemd target manually.
- Action failed: inspect the return code and stderr in the log.
- Trigger never fires: run `--once`, inspect collected metrics in the log, and test the expression.
- systemd service not running: `systemctl status air-manager.service` and `journalctl -u air-manager.service`.
- Ansible missing: setup script installs it. Check `ansible-playbook --version`.

## Uninstall

```sh
sudo ./scripts/uninstall.sh
```

This stops/disables the systemd unit, removes `/opt/air`, `/etc/air`, `/var/lib/air`, `/var/log/air`, and removes the unit file.
