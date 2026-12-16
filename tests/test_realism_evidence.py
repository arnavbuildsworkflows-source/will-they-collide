import numpy as np
import pandas as pd
import pytest
from test_covariance import synthetic

from will_they_collide.covariance import (
    CovarianceModel,
    Entry,
    fit_covariance,
    split_by_time,
)
from will_they_collide.export import export, headline
from will_they_collide.memo import findings, write_memo
from will_they_collide.pipeline import run
from will_they_collide.realism import assess

T0 = pd.Timestamp("2026-01-01", tz="UTC")


def one_target():
    """The audit case: 30 rows, 29 inside the bound, all against one newer element set."""
    model = CovarianceModel({(None, 0): Entry(np.zeros(3), np.eye(3), 40, "pooled", False)})
    sample = pd.DataFrame(
        {"id": 1, "newer": T0, "lead_days": np.linspace(0.1, 0.9, 30), "radial": [0.5] * 29 + [4.0],
         "along": 0.0, "cross": 0.0, "manoeuvre": False}
    )
    return assess(model, sample)


def test_one_target_keeps_the_raw_rating_but_cannot_support_validation():
    result = one_target()
    assert result.scorecard.rating == "pass"  # the PRD percentage rule is unchanged
    assert result.evidence == "insufficient" and "1 distinct target" in result.evidence_reason
    assert (result.n, result.n_newer, result.n_objects) == (30, 1, 1)


def test_dependent_counts_exclusions_and_coverage_by_scope_are_reported():
    train, test, _ = split_by_time(synthetic(400))
    extra = pd.concat([test.assign(lead_days=4.0).head(3), test.assign(manoeuvre=True).head(2)])
    result = assess(fit_covariance(train), pd.concat([test, extra]))
    assert result.evidence == "limited"  # never "validated": dependence is not modelled
    assert result.excluded_manoeuvre == 2 and result.unscored == 3
    assert result.by_bin.targets.sum() == result.n_newer
    assert sum(row["n"] for row in result.by_scope) == result.n


@pytest.fixture(scope="module")
def demo_result(tmp_path_factory):
    return run(tmp_path_factory.mktemp("out"), demo=True, mc_draws=2_000_000, loss_draws=20_000)


def weak(result):
    realism = result["realism"] | {"evidence": "insufficient", "n_newer": 1,
                                   "evidence_reason": "1 distinct target"}
    return result | {"realism": realism}


def test_headline_and_memo_withhold_an_unsupported_claim(demo_result):
    assert "not enough independent evidence" in headline(weak(demo_result))
    finding = next(f for f in findings(weak(demo_result)) if f.test.startswith("Covariance realism"))
    assert finding.verdict == "unavailable" and "raw rule: pass" in finding.number
    for text in ("1 distinct target", "object", "lead bin", "excluded", "pooled"):
        assert text in finding.number


def test_export_refuses_a_share_whose_test_is_unavailable(demo_result, tmp_path):
    bad = demo_result | {"realism": demo_result["realism"] | {"verdict": "unavailable"}}
    with pytest.raises(ValueError, match="realism"):
        export(bad, tmp_path / "x.json", commit="0" * 40)


def test_memo_can_be_written_with_no_scored_held_out_case(demo_result, tmp_path):
    empty = demo_result["realism"] | {"share": None, "n": 0, "verdict": "unavailable",
                                      "evidence": "insufficient", "by_bin": [], "by_scope": []}
    assert write_memo(demo_result | {"realism": empty}, tmp_path / "memo.pdf").exists()
