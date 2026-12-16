import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from will_they_collide.snapshot import fetch

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_writes_timestamped_file_with_checksum(tmp_path):
    path = fetch("gp", "u", tmp_path, lambda url: (200, b"a,b\n"), T0)
    assert path.read_bytes() == b"a,b\n"
    assert "20260101T000000Z" in path.name
    entry = json.loads((tmp_path / "manifest.jsonl").read_text())
    assert entry["sha256"] == hashlib.sha256(b"a,b\n").hexdigest()
    assert entry["url"] == "u"


def test_does_not_redownload_within_two_hours(tmp_path):
    first = fetch("gp", "u", tmp_path, lambda url: (200, b"x"), T0)

    def forbidden(url):
        raise AssertionError("requested again")

    assert fetch("gp", "u", tmp_path, forbidden, T0 + timedelta(hours=1)) == first


def test_non_200_stops_and_saves_nothing(tmp_path):
    with pytest.raises(RuntimeError, match="403"):
        fetch("gp", "u", tmp_path, lambda url: (403, b"blocked"), T0)
    assert list(tmp_path.iterdir()) == []
