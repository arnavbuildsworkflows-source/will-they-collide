import json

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
