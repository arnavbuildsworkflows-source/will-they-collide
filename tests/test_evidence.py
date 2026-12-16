import numpy as np
import pandas as pd
import pytest
from test_covariance import synthetic

from will_they_collide.covariance import fit_covariance
from will_they_collide.evidence import assess_evidence

COLUMNS = ["radial", "along", "cross"]


def two_objects():
    """SYNTHETIC: object 2 has errors three times wider than object 1."""
    wide = synthetic(400, ids=(2,), seed=2)
    wide[COLUMNS] *= 3
    return synthetic(400, ids=(1,), seed=1), wide


def select(rows, **wanted):
    return [r for r in rows if all(r[k] == v for k, v in wanted.items())]


def test_coverage_is_reported_by_level_lead_bin_and_estimator_with_counts():
    narrow, wide = two_objects()
    data = pd.concat([narrow, wide])
    report = assess_evidence(fit_covariance(data), data)
    assert {r["level"] for r in report["coverage"]} == {0.5, 0.9, 0.95, 0.99}
    assert {r["estimator"] for r in report["coverage"]} == {"as_used", "object", "pooled"}
    row = select(report["coverage"], estimator="pooled", lead_bin="all", level=0.95)[0]
    assert (row["n"], row["objects"], row["targets"]) == (800, 2, 800)
    assert select(report["coverage"], estimator="pooled", lead_bin=0, level=0.5)


def test_pooled_covariance_is_tested_even_when_every_object_has_its_own():
    narrow, wide = two_objects()
    data = pd.concat([narrow, wide])
    model = fit_covariance(data)
    assert {model.lookup(i, 0.5).scope for i in (1, 2)} == {"object"}
    report = assess_evidence(model, narrow)
    own, pooled = (select(report["coverage"], estimator=e, lead_bin="all", level=0.5)[0]["share"]
                   for e in ("object", "pooled"))
    assert own == pytest.approx(0.5, abs=0.07) and pooled > 0.8  # pooled is too wide for object 1


def test_sufficiency_counts_objects_targets_bins_and_time_blocks():
    model = fit_covariance(synthetic(400))
    report = assess_evidence(model, synthetic(400))
    criteria = {c["criterion"]: c for c in report["sufficiency"]}
    assert criteria["distinct targets"]["observed"] == 400 and criteria["distinct targets"]["met"]
    assert criteria["distinct objects"]["observed"] == 1 and not criteria["distinct objects"]["met"]
    assert criteria["7-day time blocks"]["observed"] == 3 and not criteria["7-day time blocks"]["met"]
    assert criteria["smallest lead-bin targets"]["observed"] == 0  # four bins have no case
    assert criteria["distinct objects"]["status"] == "provisional"
    assert report["sufficient"] is False


def test_minimum_target_count_follows_from_the_interval_width():
    from will_they_collide.evidence import minimum_targets

    assert minimum_targets(0.03) == 203 and minimum_targets(0.05) == 73


def test_resampling_whole_objects_gives_a_wider_interval_than_their_rows_suggest():
    narrow, wide = two_objects()
    data = pd.concat([narrow, wide])
    report = assess_evidence(fit_covariance(data.assign(id=1)), data)
    low, high = report["uncertainty"]["by_object"]
    assert high - low > 2 * 1.96 * np.sqrt(0.95 * 0.05 / 800)
    assert report["uncertainty"]["by_time_block"][0] <= report["uncertainty"]["by_time_block"][1]
    single = assess_evidence(fit_covariance(narrow), narrow)
    assert single["uncertainty"]["by_object"] is None  # one object cannot show its own variation


def test_targeted_objects_never_enter_the_pooled_estimate():
    narrow, wide = two_objects()
    data = pd.concat([narrow.assign(group="representative"), wide.assign(group="targeted")])
    alone = fit_covariance(narrow).entries[None, 0].cov
    model = fit_covariance(data)
    np.testing.assert_allclose(model.entries[None, 0].cov, alone)
    assert model.lookup(2, 0.5).scope == "object"
