import json

import pytest

from will_they_collide.pipeline import run


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    return out, run(out, demo=True, mc_draws=2_000_000, loss_draws=20_000)


def test_demo_is_labelled_and_checked(demo):
    out, result = demo
    assert result["mode"] == "demo" and "SYNTHETIC" in result["source"]
    assert result["event"]["mc_agrees"] is True
    assert result["realism"]["rating"] == "pass"
    assert result["counts"]["events"] >= 20
    saved = json.loads((out / "demo" / "result.json").read_text())
    assert saved["event"] == result["event"]


def test_demo_is_reproducible(demo, tmp_path):
    again = run(tmp_path, demo=True, mc_draws=2_000_000, loss_draws=20_000)
    drop = {"generated"}
    assert {k: v for k, v in again.items() if k not in drop} == {
        k: v for k, v in demo[1].items() if k not in drop
    }


def test_real_run_without_history_stops(tmp_path):
    with pytest.raises(SystemExit, match="history"):
        run(tmp_path, demo=False, raw=tmp_path)
    assert not (tmp_path / "production").exists()
