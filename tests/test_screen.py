import numpy as np
import pandas as pd
import pytest

from will_they_collide.screen import band_mask, screen


def straight_lines(r0, v):
    """SYNTHETIC straight-line states: r(t) = r0 + v t."""
    r0, v = np.array(r0, float), np.array(v, float)

    def states_at(t):
        r = r0[:, None, :] + v[:, None, :] * t[None, :, None]
        return r, np.broadcast_to(v[:, None, :], r.shape)

    return states_at


def test_crossing_between_samples_is_retained_once():
    # pass at t = 25 s, 1 km apart, 14 km/s: samples at 20 s and 30 s are 70 km away
    states_at = straight_lines([[-175, 0, 0], [175, 1, 0]], [[7, 0, 0], [-7, 0, 0]])
    found = screen(states_at, duration=60, threshold=5.0, step=10.0)
    assert [(i, j) for i, j, _ in found] == [(0, 1)]
    assert found[0][2] == pytest.approx(25.0)


def test_matches_exhaustive_reference_on_random_lines():
    rng = np.random.default_rng(1)
    r0, v = rng.uniform(-200, 200, (30, 3)), rng.uniform(-7, 7, (30, 3))
    found = {(i, j) for i, j, _ in screen(straight_lines(r0, v), 60, 20.0, 10.0)}
    expected = set()
    for i in range(30):
        for j in range(i + 1, 30):
            dr, dv = r0[i] - r0[j], v[i] - v[j]
            t = np.clip(-dr @ dv / (dv @ dv), 0, 60)
            if np.linalg.norm(dr + dv * t) <= 20.0:
                expected.add((i, j))
    assert expected and expected <= found


def test_band_uses_mean_altitude():
    # circular altitude h has n = sqrt(mu / (Re + h)^3); 800 km -> 14.27 rev/day
    n = np.sqrt(398600.8 / (6378.135 + np.array([500.0, 800.0, 1200.0])) ** 3) * 86400 / (2 * np.pi)
    assert list(band_mask(pd.DataFrame({"MEAN_MOTION": n}), 750, 900)) == [False, True, False]
