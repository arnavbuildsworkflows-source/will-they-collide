import sys
from pathlib import Path

import pytest

from will_they_collide import outputs
from will_they_collide.outputs import build
from will_they_collide.pipeline import run

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
import plot_readme

DRAWS = {"mc_draws": 2_000_000, "loss_draws": 5_000}


@pytest.fixture
def as_real(tmp_path, monkeypatch):
    """SYNTHETIC inputs pushed through the real-run output path."""
    real_run = outputs.run

    def fake(out, demo, **kwargs):
        result = real_run(out, True, **kwargs) | {"mode": "production"}
        (out / "production").mkdir(parents=True, exist_ok=True)
        (out / "production" / "result.json").write_text("new")
        return result

    monkeypatch.setattr(outputs, "run", fake)
    monkeypatch.setattr(outputs, "release_version", lambda root, demo: "unreleased")


def test_a_real_run_writes_every_output_to_the_private_folder(tmp_path, as_real):
    _, paths = build(tmp_path / "out", demo=False, web=tmp_path / "web", **DRAWS)
    assert all(p.is_relative_to(tmp_path / "out" / "production") for p in paths.values())
    assert not (tmp_path / "web").exists()


@pytest.mark.parametrize("folder", ["web", "docs", "public", "static"])
def test_a_real_run_refuses_a_public_output_folder_before_writing(tmp_path, folder):
    out = tmp_path / folder
    with pytest.raises(ValueError, match="public"):
        build(out, demo=False, web=tmp_path / "w")
    with pytest.raises(ValueError, match="public"):
        run(out, demo=False, raw=tmp_path)
    assert not out.exists()


def test_earlier_real_results_are_set_aside_not_deleted(tmp_path, as_real):
    folder, web = tmp_path / "out" / "production", tmp_path / "web"
    folder.mkdir(parents=True)
    web.mkdir()
    (folder / "memo.pdf").write_text("earlier memo")
    (web / "scene3_orbit.json").write_text("earlier scene")
    build(tmp_path / "out", demo=False, web=web, **DRAWS)
    kept = {p.read_text() for p in folder.glob("previous/*/*")}
    assert kept == {"earlier memo", "earlier scene"}
    assert not (web / "scene3_orbit.json").exists()


def test_the_committed_chart_is_drawn_from_demo_results_only(tmp_path):
    saved = tmp_path / "result.json"
    saved.write_text('{"mode": "production"}')
    with pytest.raises(ValueError, match="demo"):
        plot_readme.main(saved, tmp_path / "chart.svg")
    assert not (tmp_path / "chart.svg").exists()
