import numpy as np
import pandas as pd
import pytest
from scipy.stats import ncx2
from test_covariance import synthetic

from will_they_collide.probability import CollisionModel, pc_2d


def test_centred_unit_gaussian():
    assert pc_2d([0, 0], np.eye(2), 1.0) == pytest.approx(1 - np.exp(-0.5), rel=1e-10)
    assert pc_2d([1, 1], np.eye(2), 0.0) == 0.0


@pytest.mark.parametrize("miss,sigma,radius", [(2.0, 1.0, 1.0), (0.5, 0.2, 0.01), (3.0, 0.5, 0.01)])
def test_isotropic_offset_matches_noncentral_chi_square(miss, sigma, radius):
    exact = ncx2.cdf((radius / sigma) ** 2, 2, (miss / sigma) ** 2)
    assert pc_2d([miss, 0], sigma**2 * np.eye(2), radius) == pytest.approx(exact, rel=1e-7)


def test_anisotropic_matches_grid_sum_and_is_rotation_invariant():
    miss, cov, radius = np.array([0.6, -0.3]), np.array([[0.5, 0.2], [0.2, 0.3]]), 0.8
    step = 0.002
    x = np.arange(-radius + step / 2, radius, step)
    grid = np.stack(np.meshgrid(x, x), -1).reshape(-1, 2)
    grid = grid[(grid**2).sum(1) <= radius**2]
    d = grid - miss
    density = np.exp(-0.5 * np.sum(d @ np.linalg.inv(cov) * d, 1))
    expected = density.sum() * step**2 / (2 * np.pi * np.sqrt(np.linalg.det(cov)))
    value = pc_2d(miss, cov, radius)
    assert value == pytest.approx(expected, rel=1e-3)
    q = np.array([[np.cos(1), -np.sin(1)], [np.sin(1), np.cos(1)]])
    assert pc_2d(q @ miss, q @ cov @ q.T, radius) == pytest.approx(value, rel=1e-9)


def test_model_predicts_by_index_and_is_swap_invariant():
    train = synthetic(100)
    event = {
        "id1": 1, "id2": 2, "lead1": 0.5, "lead2": 0.5,
        "r1": np.array([7000.0, 0, 0]), "v1": np.array([0.0, 7.5, 0]),
        "r2": np.array([7000.5, 0, 0]), "v2": np.array([0.0, 0, 7.5]),
    }
    swapped = {k.translate(str.maketrans("12", "21")): v for k, v in event.items()}
    missing = event | {"lead1": 6.0}
    X = pd.DataFrame([event, swapped, missing], index=["a", "b", "c"])
    probability = CollisionModel().fit(train).predict(X)
    assert list(probability.index) == ["a", "b", "c"]
    assert probability["a"] == pytest.approx(probability["b"], rel=1e-9) and probability["a"] > 0
    assert np.isnan(probability["c"])
