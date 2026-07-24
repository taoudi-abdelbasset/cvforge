from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULTS: dict[str, Any] = {
    "default_template": "modern-tech",
    "default_engine": "xelatex",
    "output_dir": "output",
    "naming_pattern": "{basename}",
}


def load_config(path: Path) -> dict[str, Any]:
    """Load config.yaml, falling back to DEFAULTS for any missing key."""
    config = dict(DEFAULTS)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            loaded = yaml.safe_load(f) or {}
        config.update(loaded)
    return config
