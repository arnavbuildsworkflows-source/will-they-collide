import numpy as np
import pytest

from will_they_collide.closest import closest_approach


def relative(t):
    return np.array([-10.0 + t, 2.0, 0.0]), np.array([1.0, 0.0, 0.0])


def test_interior_minimum():
    result = closest_approach(relative, 0.0, 20.0)
    assert result.t == pytest.approx(10.0)
    assert result.miss_km == pytest.approx(2.0)
    assert result.rel_speed_kms == pytest.approx(1.0)
    assert not result.at_endpoint


def test_window_ending_before_the_minimum_reports_endpoint():
    result = closest_approach(relative, 0.0, 6.0)
    assert (result.t, result.at_endpoint) == (6.0, True)
    assert result.miss_km == pytest.approx(np.hypot(4, 2))
