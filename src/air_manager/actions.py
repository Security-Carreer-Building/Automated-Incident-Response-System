import json
import subprocess
from typing import Any


def run_action(action: dict[str, Any], timeout: float) -> subprocess.CompletedProcess[str]:
    action_type = action["type"]
    path = action["path"]
    args = action.get("args", [])
    if action_type == "script":
        return subprocess.run([path, *args], capture_output=True, text=True, timeout=timeout, check=False)
    if action_type == "playbook":
        command = ["ansible-playbook", "-i", "localhost,", "-c", "local", path]
        extra_vars = action.get("extra_vars", {})
        if extra_vars:
            command.extend(["--extra-vars", json.dumps(extra_vars)])
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    raise ValueError(f"unsupported action type {action_type!r}")
