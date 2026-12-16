"""Manually archive today's GP element sets and SOCRATES report. Run at most daily."""

import gzip
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from will_they_collide.snapshot import fetch

BASE = "https://celestrak.org"
GP = BASE + "/NORAD/elements/gp.php?FORMAT=csv&GROUP="
SOURCES = {
    "gp_active": GP + "active",
    "gp_fengyun1c": GP + "fengyun-1c-debris",
    "gp_iridium33": GP + "iridium-33-debris",
    "gp_cosmos2251": GP + "cosmos-2251-debris",
    "socrates": BASE + "/SOCRATES/sort-minRange.csv",
}
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def get(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            body = response.read()
            if response.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return response.status, body
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def main(names: list[str]) -> None:
    for name in names or SOURCES:
        path = fetch(name, SOURCES[name], RAW, get, datetime.now(timezone.utc))
        print(name, path.name, path.stat().st_size)
        time.sleep(3)


if __name__ == "__main__":
    main(sys.argv[1:])
