import numpy as np
import pandas as pd
import pytest
from test_covariance import synthetic

from will_they_collide.covariance import fit_covariance, split_by_time
from will_they_collide.realism import assess, verdict


@pytest.mark.parametrize(
    "share,expected",
    [(0.95, "pass"), (0.92, "pass"), (0.98, "pass"), (0.919, "watch"), (0.87, "watch"),
     (0.86, "fail"), (1.0, "watch")],
)
def test_thresholds(share, expected):
    assert verdict(share) == expected


def test_gaussian_residuals_pass_and_inflated_holdout_fails():
    train, test, _ = split_by_time(synthetic(4000))
    model = fit_covariance(train)
    good = assess(model, test)
    assert good.n == len(test) and good.scorecard.rating == "pass"
    assert good.share == pytest.approx(0.95, abs=0.015)
    wide = test.assign(along=(test.along - 0.5) * 3 + 0.5)
    assert assess(model, wide).scorecard.rating == "fail"


def test_small_holdout_is_unavailable_not_a_pass():
    train, test, _ = split_by_time(synthetic(200))
    result = assess(fit_covariance(train), test.head(10))
    assert result.scorecard.tests[0].verdict == "unavailable"
    assert result.scorecard.rating == "watch"


def test_cases_without_covariance_are_counted():
    train, test, _ = split_by_time(synthetic(200))
    result = assess(fit_covariance(train), pd.concat([test, test.assign(lead_days=4.0)]))
    assert result.n == len(test) and result.unscored == len(test)


def test_reports_distinct_newer_sets_behind_the_case_count():
    train, test, _ = split_by_time(synthetic(400))
    paired = pd.concat([test, test])  # two older sets against each newer set
    result = assess(fit_covariance(train), paired)
    assert result.n == 2 * len(test) and result.n_newer == len(test)
