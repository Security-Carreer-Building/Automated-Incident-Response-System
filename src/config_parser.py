from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


class 


config_path = Path(__file__).resolve().parent.parent / "config" / "config.yaml"

with config_path.open("r", encoding="utf-8") as file:
    config = yaml.safe_load(file)

print(config)

