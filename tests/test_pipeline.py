import json

import pandas as pd
import pytest

from will_they_collide import demo as synthetic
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


def test_real_path_runs_end_to_end_on_synthetic_files(tmp_path):
    """SYNTHETIC files in the real layout: checks wiring only, the numbers mean nothing."""
    raw = tmp_path / "raw"
    (raw / "history").mkdir(parents=True)
    now = synthetic.elements().head(4)
    now.assign(EPOCH=now.EPOCH.dt.strftime("%Y-%m-%dT%H:%M:%S.%f")).to_csv(raw / "gp_synthetic.csv", index=False)
    older = []
    first = pd.Timestamp("2026-09-15", tz="UTC")  # spans the fixed development and holdout periods
    for day in range(92):
        epoch = first + pd.Timedelta(days=day)
        revolutions = day * now.MEAN_MOTION
        older.append(now.assign(EPOCH=epoch.strftime("%Y-%m-%dT%H:%M:%S.%f"),
                                MEAN_ANOMALY=(now.MEAN_ANOMALY + 360 * revolutions) % 360))
    pd.concat(older).to_csv(raw / "history" / "ids.csv", index=False)
    result = run(tmp_path / "out", demo=False, raw=raw, mc_draws=10_000, loss_draws=1_000)
    assert result["mode"] == "production" and len(result["inputs"]) == 2
    assert result["counts"]["test_cases"] > 0 and result["realism"]["n"] > 0
    assert (tmp_path / "out" / "production" / "result.json").exists()
