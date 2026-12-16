import json

import pytest

from will_they_collide.appdata import load
from will_they_collide.pipeline import run


def test_loads_a_run(tmp_path):
    run(tmp_path, demo=True, mc_draws=100_000, loss_draws=5_000)
    data = load(tmp_path / "demo" / "result.json")
    for name in ("base", "stress"):
        assert sum(r["share"] for r in data["insurance"]["distribution"][name]) == pytest.approx(1)


def test_missing_and_incomplete_files_are_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="pipelines/run.py"):
        load(tmp_path / "result.json")
    (tmp_path / "result.json").write_text(json.dumps({"mode": "demo"}))
    with pytest.raises(ValueError, match="missing"):
        load(tmp_path / "result.json")
