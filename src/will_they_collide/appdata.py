"""Read the saved run for the app. The app computes no results of its own."""

import json
from pathlib import Path

REQUIRED = ("mode", "source", "generated", "event", "realism", "insurance", "counts")


def load(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run: uv run python pipelines/run.py --demo")
    data = json.loads(path.read_text())
    missing = [key for key in REQUIRED if key not in data]
    if missing or "distribution" not in data.get("insurance", {}):
        raise ValueError(f"result file is from another version; missing {missing or 'distribution'}")
    return data
