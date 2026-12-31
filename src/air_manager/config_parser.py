from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    pass


def _require_dict(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{where} must be a mapping")
    return value


def _require_list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        raise ConfigError(f"{where} must be a list")
    return value


def _require_str(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where} must be a non-empty string")
    return value


def _resolve_path(value: str, config_dir: Path) -> str:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = config_dir / path
    return str(path.resolve())


def _validate_metric(metric: dict[str, Any], config_dir: Path, where: str) -> None:
    name = _require_str(metric.get("name"), f"{where}.name")
    source = _require_str(metric.get("source"), f"{where}.source")
    if source not in {"command", "docker", "systemd", "http", "file"}:
        raise ConfigError(f"{where}.source has unsupported value {source!r}")
    if source == "command":
        command = metric.get("command")
        if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
            raise ConfigError(f"{where}.command must be a non-empty string list")
    elif source == "docker":
        _require_str(metric.get("target"), f"{where}.target")
    elif source == "systemd":
        _require_str(metric.get("target"), f"{where}.target")
    elif source == "http":
        _require_str(metric.get("url"), f"{where}.url")
    elif source == "file":
        path = _require_str(metric.get("path"), f"{where}.path")
        metric["path"] = _resolve_path(path, config_dir)
    if "key" in metric and metric["key"] is not None:
        _require_str(metric["key"], f"{where}.key")
    if not name.replace("_", "").isalnum():
        raise ConfigError(f"{where}.name must contain only letters, digits and underscores")


def _validate_action(action: dict[str, Any], config_dir: Path, where: str) -> None:
    action_type = _require_str(action.get("type"), f"{where}.type")
    if action_type not in {"script", "playbook"}:
        raise ConfigError(f"{where}.type must be script or playbook")
    path = _require_str(action.get("path"), f"{where}.path")
    action["path"] = _resolve_path(path, config_dir)
    if "args" in action and (not isinstance(action["args"], list) or not all(isinstance(x, str) for x in action["args"])):
        raise ConfigError(f"{where}.args must be a string list")
    if "extra_vars" in action and not isinstance(action["extra_vars"], dict):
        raise ConfigError(f"{where}.extra_vars must be a mapping")
    if "timeout" in action and (
        not isinstance(action["timeout"], (int, float)) or action["timeout"] <= 0
    ):
        raise ConfigError(f"{where}.timeout must be greater than zero")


def _validate_trigger(trigger: dict[str, Any], config_dir: Path, where: str) -> None:
    _require_str(trigger.get("name"), f"{where}.name")
    _require_str(trigger.get("expression"), f"{where}.expression")
    action = _require_dict(trigger.get("action"), f"{where}.action")
    _validate_action(action, config_dir, f"{where}.action")
    if "cooldown_seconds" in trigger and (
        not isinstance(trigger["cooldown_seconds"], (int, float)) or trigger["cooldown_seconds"] < 0
    ):
        raise ConfigError(f"{where}.cooldown_seconds must be zero or greater")
    if "once" in trigger and not isinstance(trigger["once"], bool):
        raise ConfigError(f"{where}.once must be boolean")


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path).expanduser().resolve()
    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read {config_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {config_path}: {exc}") from exc
    root = _require_dict(raw, "root")
    manager = _require_dict(root.get("manager", {}), "manager")
    scenarios = _require_list(root.get("scenarios"), "scenarios")
    if not scenarios:
        raise ConfigError("scenarios must contain at least one scenario")
    config_dir = config_path.parent

    manager.setdefault("poll_seconds", 1)
    manager.setdefault("state_file", "/var/lib/air/state.json")
    manager.setdefault("log_file", "/var/log/air/manager.log")
    manager.setdefault("action_timeout", 300)
    if not isinstance(manager["poll_seconds"], (int, float)) or manager["poll_seconds"] <= 0:
        raise ConfigError("manager.poll_seconds must be greater than zero")
    if not isinstance(manager["action_timeout"], (int, float)) or manager["action_timeout"] <= 0:
        raise ConfigError("manager.action_timeout must be greater than zero")
    manager["state_file"] = _resolve_path(_require_str(manager["state_file"], "manager.state_file"), config_dir)
    manager["log_file"] = _resolve_path(_require_str(manager["log_file"], "manager.log_file"), config_dir)

    for scenario_index, scenario_raw in enumerate(scenarios):
        where = f"scenarios[{scenario_index}]"
        scenario = _require_dict(scenario_raw, where)
        _require_str(scenario.get("name"), f"{where}.name")
        scenario.setdefault("enabled", True)
        scenario.setdefault("interval_seconds", 10)
        if not isinstance(scenario["enabled"], bool):
            raise ConfigError(f"{where}.enabled must be boolean")
        if not isinstance(scenario["interval_seconds"], (int, float)) or scenario["interval_seconds"] <= 0:
            raise ConfigError(f"{where}.interval_seconds must be greater than zero")
        metrics = _require_list(scenario.get("metrics"), f"{where}.metrics")
        triggers = _require_list(scenario.get("triggers"), f"{where}.triggers")
        if not metrics or not triggers:
            raise ConfigError(f"{where} requires metrics and triggers")
        metric_names: set[str] = set()
        for metric_index, metric_raw in enumerate(metrics):
            metric_where = f"{where}.metrics[{metric_index}]"
            metric = _require_dict(metric_raw, metric_where)
            _validate_metric(metric, config_dir, metric_where)
            name = metric["name"]
            if name in metric_names:
                raise ConfigError(f"{metric_where}.name duplicates metric {name!r}")
            metric_names.add(name)
        for trigger_index, trigger_raw in enumerate(triggers):
            trigger_where = f"{where}.triggers[{trigger_index}]"
            trigger = _require_dict(trigger_raw, trigger_where)
            _validate_trigger(trigger, config_dir, trigger_where)
            trigger.setdefault("enabled", True)
            trigger.setdefault("cooldown_seconds", 0)
            trigger.setdefault("once", False)
            trigger.setdefault("description", "")
            if not isinstance(trigger["enabled"], bool):
                raise ConfigError(f"{trigger_where}.enabled must be boolean")
    root["manager"] = manager
    root["scenarios"] = scenarios
    return root
