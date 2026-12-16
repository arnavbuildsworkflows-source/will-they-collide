"""Dated raw snapshots that respect the CelesTrak usage policy."""

import hashlib
import json
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

MIN_INTERVAL = timedelta(hours=2)


def fetch(
    name: str,
    url: str,
    directory: Path,
    get: Callable[[str], tuple[int, bytes]],
    now: datetime,
) -> Path:
    """Download once per update window; any non-200 response raises for a human."""
    manifest = directory / "manifest.jsonl"
    if manifest.exists():
        for line in reversed(manifest.read_text().splitlines()):
            entry = json.loads(line)
            if entry["url"] == url and now - datetime.fromisoformat(entry["retrieved"]) < MIN_INTERVAL:
                return directory / entry["file"]
    status, body = get(url)
    if status != 200:
        raise RuntimeError(f"HTTP {status} from {url}; stop and investigate: {body[:200]!r}")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}_{now:%Y%m%dT%H%M%SZ}.csv"
    path.write_bytes(body)
    record = {
        "file": path.name,
        "url": url,
        "retrieved": now.isoformat(),
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
    }
    with manifest.open("a") as handle:
        handle.write(json.dumps(record) + "\n")
    return path
