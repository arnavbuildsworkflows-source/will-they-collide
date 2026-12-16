import pandas as pd
import pytest

from will_they_collide import demo as synthetic
from will_they_collide.analysis import analyse
from will_they_collide.export import headline
from will_they_collide.memo import findings
from will_they_collide.pipeline import label_groups


@pytest.fixture(scope="module")
def result():
    """SYNTHETIC: one representative and one targeted object with their own residuals."""
    base = synthetic.residual_history()
    wide = base.assign(id=999)
    wide[["radial", "along", "cross"]] *= 3
    history = label_groups(pd.concat([base, wide]), {999})
    return analyse(synthetic.elements(), history, synthetic.EPOCH, 3600.0, 2_000_000, 5_000)


def test_targeted_cases_are_reported_apart_from_the_representative_ones(result):
    realism = result["realism"]
    assert realism["sample"] == "representative"
    assert realism["n_objects"] == 1 and realism["targeted"]["coverage"][0]["objects"] == 1
    assert any(r["estimator"] == "pooled" for r in realism["coverage"])
    assert realism["sufficient"] is False


def test_featured_probability_quotes_the_covariance_it_uses(result):
    pooled = next(r for r in result["realism"]["coverage"]
                  if (r["estimator"], r["lead_bin"], r["level"]) == ("pooled", "all", 0.95))
    text = headline(result | {"mode": "demo"})
    assert f"pooled covariance, which covered {pooled['share']:.1%}" in text
    assert "does not validate this probability" in text
    finding = next(f for f in findings(result) if f.test.startswith("Covariance realism"))
    assert f"pooled estimator {pooled['share']:.1%}" in finding.number


def test_combined_radius_sensitivity_is_reported_for_the_featured_event(result):
    rows = result["event"]["radius_sensitivity"]
    assert [r["radius_m"] for r in rows] == [5, 10, 20]
    assert rows[1]["pc_2d"] == result["event"]["pc_2d"]
    assert rows[0]["pc_2d"] < rows[1]["pc_2d"] < rows[2]["pc_2d"]


def test_history_without_a_sample_list_is_not_called_representative():
    history = label_groups(synthetic.residual_history(100), None)
    assert "group" not in history
