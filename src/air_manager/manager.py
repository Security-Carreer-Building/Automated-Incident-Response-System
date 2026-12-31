import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from .actions import run_action
from .config_parser import ConfigError, load_config
from .metrics import collect_metric
from .triggers import evaluate


def _configure_logging(log_file: str) -> logging.Logger:
    logger = logging.getLogger("air")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    logger.addHandler(console)
    try:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        logger.warning("cannot open log file %s: %s", log_file, exc)
    return logger


class Manager:
    def __init__(self, config: dict[str, Any], logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.manager = config["manager"]
        self.state_file = Path(self.manager["state_file"])
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        try:
            state = json.loads(self.state_file.read_text(encoding="utf-8"))
            if isinstance(state, dict):
                return state
        except (OSError, json.JSONDecodeError):
            pass
        return {"trigger_fired": {}}

    def _save_state(self) -> None:
        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.state_file.write_text(json.dumps(self.state, indent=2), encoding="utf-8")
        except OSError as exc:
            self.logger.error("cannot save state: %s", exc)

    def _collect(self, scenario: dict[str, Any]) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for metric in scenario["metrics"]:
            try:
                values[metric["name"]] = collect_metric(metric)
            except Exception as exc:
                self.logger.error("metric %s failed: %s", metric["name"], exc)
        return values

    def _fire(self, scenario: dict[str, Any], trigger: dict[str, Any], values: dict[str, Any]) -> None:
        trigger_id = f"{scenario['name']}:{trigger['name']}"
        now = time.time()
        state = self.state.setdefault("trigger_fired", {})
        last = state.get(trigger_id, 0)
        if trigger["once"] and trigger_id in state:
            return
        if now - last < trigger["cooldown_seconds"]:
            return
        try:
            matched = evaluate(trigger["expression"], values)
        except Exception as exc:
            self.logger.error("trigger %s expression failed: %s", trigger_id, exc)
            return
        if not matched:
            return
        self.logger.info("trigger %s matched; metrics=%s", trigger_id, values)
        action = trigger["action"]
        try:
            timeout = action.get("timeout", self.manager["action_timeout"])
            result = run_action(action, timeout)
            if result.returncode == 0:
                self.logger.info("action %s completed", trigger_id)
            else:
                self.logger.error("action %s failed (%s): %s", trigger_id, result.returncode, result.stderr.strip())
            if result.stdout.strip():
                self.logger.info("action %s output: %s", trigger_id, result.stdout.strip())
        except Exception as exc:
            self.logger.error("action %s failed: %s", trigger_id, exc)
        state[trigger_id] = now
        self._save_state()

    def run_scenario(self, scenario: dict[str, Any]) -> None:
        values = self._collect(scenario)
        for trigger in scenario["triggers"]:
            if trigger["enabled"]:
                self._fire(scenario, trigger, values)

    def run_once(self) -> None:
        for scenario in self.config["scenarios"]:
            if scenario["enabled"]:
                self.run_scenario(scenario)

    def run_loop(self) -> None:
        next_run: dict[str, float] = {}
        while True:
            now = time.monotonic()
            for scenario in self.config["scenarios"]:
                if not scenario["enabled"]:
                    continue
                name = scenario["name"]
                if now >= next_run.get(name, 0):
                    self.run_scenario(scenario)
                    next_run[name] = time.monotonic() + scenario["interval_seconds"]
            time.sleep(self.manager["poll_seconds"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AIR mini automation system")
    parser.add_argument("--config", default="/etc/air/config.yaml")
    parser.add_argument("--once", action="store_true", help="collect and evaluate once, then exit")
    parser.add_argument("--validate", action="store_true", help="validate configuration and exit")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2
    if args.validate:
        print(f"configuration valid: {args.config}")
        return 0
    logger = _configure_logging(config["manager"]["log_file"])
    logger.info("AIR manager starting")
    manager = Manager(config, logger)
    try:
        if args.once:
            manager.run_once()
        else:
            manager.run_loop()
    except KeyboardInterrupt:
        logger.info("AIR manager stopped")
    return 0
