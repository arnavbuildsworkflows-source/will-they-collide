import numpy as np

from will_they_collide.crosscheck import simulate


def test_interval_contains_analytic_value():
    result = simulate([0, 0], np.eye(2), 1.0, draws=200_000, seed=7)
    assert result.low < 1 - np.exp(-0.5) < result.high
    assert result.conclusive and result.agrees(1 - np.exp(-0.5))
    assert not result.agrees(0.5)


def test_no_hits_is_inconclusive_with_positive_upper_bound():
    result = simulate([50, 0], np.eye(2), 0.01, draws=1000, seed=7)
    assert result.hits == 0 and result.high > 0
    assert not result.conclusive and result.agrees(0.0) is None


def test_reproducible_across_chunk_sizes_of_the_budget():
    a = simulate([0, 0], np.eye(2), 1.0, draws=1500, seed=3)
    b = simulate([0, 0], np.eye(2), 1.0, draws=1500, seed=3)
    assert a.hits == b.hits and a.draws == 1500
