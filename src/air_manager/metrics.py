import json
import subprocess
import urllib.request
from pathlib import Path
from typing import Any


def _parse_output(output: str) -> Any:
    output = output.strip()
    if not output:
        return ""
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        pass
    try:
        return int(output)
    except ValueError:
        pass
    try:
        return float(output)
    except ValueError:
        return output


def _extract(value: Any, key: str | None) -> Any:
    if key is None:
        return value
    current = value
    for part in key.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(f"metric key {key!r} not found")
    return current


def collect_metric(metric: dict[str, Any]) -> Any:
    source = metric["source"]
    if source == "command":
        result = subprocess.run(metric["command"], capture_output=True, text=True, check=True)
        value = _parse_output(result.stdout)
    elif source == "docker":
        result = subprocess.run(
            ["docker", "inspect", "--format", "{{json .State}}", metric["target"]],
            capture_output=True,
            text=True,
            check=True,
        )
        value = _parse_output(result.stdout)
    elif source == "systemd":
        result = subprocess.run(
            ["systemctl", "show", metric["target"], "--property=ActiveState,SubState", "--value"],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = result.stdout.strip().splitlines()
        value = {
            "active": lines[0] if lines else "",
            "sub_state": lines[1] if len(lines) > 1 else "",
        }
    elif source == "http":
        with urllib.request.urlopen(metric["url"], timeout=metric.get("timeout", 5)) as response:
            value = _parse_output(response.read().decode("utf-8"))
    elif source == "file":
        value = _parse_output(Path(metric["path"]).read_text(encoding="utf-8"))
    else:
        raise ValueError(f"unsupported metric source {source!r}")
    return _extract(value, metric.get("key"))
