# AIR configuration syntax

AIR reads one YAML file. The installed default is `/etc/air/config.yaml`; the demo uses `demo/config/demo.yaml`.

## Top-level structure

```yaml
manager:
  poll_seconds: 1
  state_file: /var/lib/air/state.json
  log_file: /var/log/air/manager.log
  action_timeout: 300

scenarios:
  - name: my-scenario
    enabled: true
    interval_seconds: 10
    metrics:
      - name: metric_name
        source: command
        command: ["sh", "-c", "my-command"]
    triggers:
      - name: trigger-name
        expression: metric_name >= 5
        cooldown_seconds: 30
        once: false
        action:
          type: script
          path: /etc/air/scripts/my-script.sh
          args: ["/var/log/air/my-script.log"]
```

## Manager

- `poll_seconds`: daemon loop sleep interval. Must be greater than zero.
- `state_file`: JSON state file for cooldown and `once`.
- `log_file`: manager log file.
- `action_timeout`: maximum seconds for a script or playbook.

## Scenario

- `name`: unique human-readable name.
- `enabled`: boolean.
- `interval_seconds`: how often the scenario collects metrics and evaluates triggers.
- `metrics`: list of metric definitions.
- `triggers`: list of trigger definitions.

## Metric sources

Every metric requires `name` and `source`. Metric names must contain letters, digits, and underscores. Optional `key` extracts a nested JSON key using dotted notation.

### command

Runs an argument list without a shell:

```yaml
- name: error_count
  source: command
  command: ["sh", "-c", "docker logs my-app 2>&1 | grep -c ERROR || true"]
```

Command output is parsed as JSON, integer, float, or string.

### docker

Runs `docker inspect` and reads `.State`:

```yaml
- name: container_status
  source: docker
  target: my-app
  key: Status
```

`key: Status` extracts the Docker status. `key: Running` extracts the boolean.

### systemd

Reads `systemctl show`:

```yaml
- name: service_active
  source: systemd
  target: docker.service
  key: active
```

The output keys are `active` and `sub_state`.

### http

Reads a URL and parses the response:

```yaml
- name: api_latency
  source: http
  url: http://localhost:8080/metrics
  timeout: 5
  key: latency_ms
```

### file

Reads a local text/JSON file:

```yaml
- name: queue_depth
  source: file
  path: /var/lib/my-app/queue.json
  key: depth
```

Relative `path` values are resolved from the configuration file directory.

## Trigger

- `name`: trigger name.
- `expression`: safe expression using metric names.
- `enabled`: optional boolean, default `true`.
- `cooldown_seconds`: minimum seconds before the trigger can fire again.
- `once`: optional boolean. If true, the trigger fires only once according to persisted state.
- `description`: optional documentation text.
- `action`: script or playbook action.

Expressions support:

- comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=`
- membership: `in`, `not in`
- boolean: `and`, `or`, `not`
- arithmetic: `+`, `-`, `*`, `/`, `%`
- literals: strings, numbers, booleans, lists, tuples, dictionaries

Examples:

```yaml
expression: container_status == "exited"
expression: error_count >= 5 and service_active == "active"
expression: container_status in ["exited", "dead"]
expression: not (queue_depth > 100)
```

Function calls and arbitrary Python code are intentionally rejected.

## Script action

```yaml
action:
  type: script
  path: /etc/air/scripts/record_remediation.sh
  args: [/var/log/air/remediation.log]
  timeout: 120
```

`args` is an optional list of strings. `timeout` is optional; the manager default is used otherwise. Relative script paths resolve from the configuration file directory. The script must be executable.

## Ansible playbook action

```yaml
action:
  type: playbook
  path: /etc/air/playbooks/restart_container.yml
  extra_vars:
    container: my-app
```

AIR runs:

```sh
ansible-playbook -i localhost, -c local PLAYBOOK --extra-vars '{"container":"my-app"}'
```

The playbook is personalized through `extra_vars`. Relative playbook paths resolve from the configuration file directory.
