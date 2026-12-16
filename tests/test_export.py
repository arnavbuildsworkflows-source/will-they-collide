import json

import pytest

from will_they_collide.export import export
from will_they_collide.pipeline import run


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    return run(tmp_path_factory.mktemp("out"), demo=True, mc_draws=2_000_000, loss_draws=20_000)


def test_export_matches_the_run(result, tmp_path):
    path = export(result, tmp_path / "scene3_orbit.json", commit="0" * 40)
    scene = json.loads(path.read_text())
    assert scene["meta"]["version"] == "demo" and "sample" in scene["meta"]["note"].lower()
    assert scene["event"]["pc_2d"] == result["event"]["pc_2d"]
    assert scene["realism"]["chi2_pass_rate"] == result["realism"]["share"]
    assert scene["insurance"]["el"] == result["insurance"]["base"]["el"]
    assert scene["insurance"]["stress"]["var995"] == result["insurance"]["stress"]["var995"]
    assert f"{result['event']['pc_2d']:.1e}" in scene["headline"]
    assert path.stat().st_size < 5_000_000


def test_uninformative_or_disagreeing_simulation_blocks_export(result, tmp_path):
    for outcome in (None, False):
        bad = result | {"event": result["event"] | {"mc_agrees": outcome}}
        with pytest.raises(ValueError, match="simulation"):
            export(bad, tmp_path / "x.json", commit="0" * 40)
    assert not (tmp_path / "x.json").exists()


def test_production_version_is_the_given_release_not_the_package(result, tmp_path):
    real = result | {"mode": "production"}
    path = export(real, tmp_path / "s.json", commit="0" * 40)
    assert json.loads(path.read_text())["meta"]["version"] == "unreleased"
