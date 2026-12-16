import numpy as np
import pandas as pd

from will_they_collide.covariance import fit_covariance, split_by_time


def synthetic(n=200, ids=(1,), seed=0):
    """SYNTHETIC Gaussian residuals with standard deviations (0.1, 1.0, 0.2) km, lead 0.5 d."""
    rng = np.random.default_rng(seed)
    e = rng.standard_normal((n, 3)) * [0.1, 1.0, 0.2] + [0.0, 0.5, 0.0]
    newer = pd.date_range("2026-01-01", periods=n, freq="1h", tz="UTC")
    return pd.DataFrame(e, columns=["radial", "along", "cross"]).assign(
        id=np.resize(ids, n), newer=newer, lead_days=0.5, manoeuvre=False
    )


def test_split_is_by_time():
    train, test, cut = split_by_time(synthetic())
    assert len(train) == 140 and train.newer.max() < cut <= test.newer.min()


def test_bias_removed_and_unbiased_covariance():
    data = synthetic(4)
    data[["radial", "along", "cross"]] = [[1, 0, 0], [3, 0, 0], [2, 1, 1], [2, -1, -1]]
    entry = fit_covariance(data, min_cases=4).lookup(1, 0.5)
    np.testing.assert_allclose(entry.mean, [2, 0, 0])
    np.testing.assert_allclose(entry.cov, [[2 / 3, 0, 0], [0, 2 / 3, 2 / 3], [0, 2 / 3, 2 / 3]])
    assert entry.singular  # along and cross are identical


def test_small_bins_and_manoeuvres_are_not_promoted():
    data = synthetic(29)
    assert fit_covariance(data).lookup(1, 0.5) is None
    data = synthetic(30)
    data.loc[0, "manoeuvre"] = True
    assert fit_covariance(data).lookup(1, 0.5) is None
    assert fit_covariance(synthetic(30)).lookup(1, 4.0) is None


def test_thin_object_falls_back_to_pooled():
    data = synthetic(100, ids=(1,))
    data.loc[:4, "id"] = 2
    model = fit_covariance(data)
    assert model.lookup(1, 0.5).scope == "object"
    assert model.lookup(2, 0.5).scope == "pooled"
    assert model.lookup(2, 0.5).n == 100


def test_entries_report_distinct_targets_behind_the_row_count():
    once = synthetic(40)
    entry = fit_covariance(pd.concat([once, once])).lookup(1, 0.5)
    assert entry.n == 2 * entry.targets
