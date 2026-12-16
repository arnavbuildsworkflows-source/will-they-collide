import json

import pytest

from will_they_collide import outputs, pipeline
from will_they_collide.memo import findings
from will_they_collide.outputs import build


def test_one_pass_builds_json_and_two_page_memo_from_the_same_run(tmp_path):
    result, paths = build(tmp_path, demo=True, web=tmp_path / "web", mc_draws=2_000_000, loss_draws=20_000)
    scene = json.loads(paths["scene"].read_text())
    assert paths["scene"].is_relative_to(tmp_path / "demo")  # demo never touches web/
    assert not (tmp_path / "web").exists()
    assert paths["memo"].read_bytes().startswith(b"%PDF")  # the renderer enforces two pages
    text = " ".join(f"{f.number} {f.cause_or_limitation}" for f in findings(result))
    assert str(result["event"]["primary_id"]) in text
    assert f"{scene['event']['pc_2d']:.2e}" in text
    assert f"{scene['realism']['chi2_pass_rate']:.1%}" in text
    assert f"{scene['insurance']['var995']:,.0f}" in text


def test_loss_driver_is_computed_not_fixed(tmp_path):
    result, _ = build(tmp_path, demo=True, mc_draws=2_000_000, loss_draws=20_000)
    table = {name: [{"el": 1.0}, {"el": 1.0}] for name in result["insurance"]["sensitivity"]}
    table["loss_share"] = [{"el": 1.0}, {"el": 9.0}]
    result["insurance"]["sensitivity"] = table
    assert "loss share" in findings(result)[-1].number


def test_memo_discloses_pooled_covariance(tmp_path):
    result, _ = build(tmp_path, demo=True, mc_draws=2_000_000, loss_draws=20_000)
    assert [c["scope"] for c in result["event"]["covariance"]] == ["pooled", "pooled"]
    text = " ".join(f"{f.number} {f.cause_or_limitation}" for f in findings(result))
    assert "0 object-specific, 2 pooled" in text


@pytest.mark.parametrize("stage,left", [("run", set()), ("export", {"result.json"})])
def test_a_failed_rebuild_leaves_no_earlier_output_behind(tmp_path, monkeypatch, stage, left):
    web = tmp_path / "web"
    build(tmp_path, demo=True, web=web, mc_draws=2_000_000, loss_draws=20_000)
    folder = tmp_path / "demo"

    def fail(*args, **kwargs):
        raise ValueError(f"{stage} refused")

    monkeypatch.setattr(pipeline if stage == "run" else outputs, "analyse" if stage == "run" else "export", fail)
    with pytest.raises(ValueError, match="refused"):
        build(tmp_path, demo=True, web=web, mc_draws=2_000_000, loss_draws=20_000)
    assert {p.name for p in folder.iterdir()} == left


def test_a_failed_real_run_also_withdraws_the_published_scene(tmp_path, monkeypatch):
    web, folder = tmp_path / "web", tmp_path / "production"
    old = [folder / "result.json", folder / "memo.pdf", web / "scene3_orbit.json"]
    web.mkdir()
    folder.mkdir()
    for path in [*old, web / "scene3_orbit.schema.json"]:
        path.write_text("earlier")

    def dirty(root, demo):
        raise RuntimeError("commit all changes")

    monkeypatch.setattr(outputs, "release_version", dirty)
    with pytest.raises(RuntimeError):
        build(tmp_path, demo=False, web=web)
    assert not any(p.exists() for p in old)
    assert (web / "scene3_orbit.schema.json").exists()
