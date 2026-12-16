import numpy as np
import pytest
from scipy.stats import ncx2

from will_they_collide.probability import pc_2d

R = 0.01  # km


def rotate(angle):
    return np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])


def ray_reference(mu, sigma, radius=R, rays=4_000_000):
    """Independent form: whiten, then integrate the radial Gaussian mass along rays from the mean."""
    phi = (np.arange(rays) + 0.5) * 2 * np.pi / rays
    step = np.stack([sigma[0] * np.cos(phi), sigma[1] * np.sin(phi)])
    a, b = (step**2).sum(0), np.asarray(mu) @ step
    disc = b**2 - a * (np.dot(mu, mu) - radius**2)
    near, far = ((-b + s * np.sqrt(np.maximum(disc, 0))) / a for s in (-1, 1))
    mass = np.exp(-0.5 * np.maximum(near, 0) ** 2) - np.exp(-0.5 * np.maximum(far, 0) ** 2)
    return float(np.where(disc > 0, mass, 0).mean())


@pytest.mark.parametrize("offset,sigma", [(0.004, 1e-5), (0.01, 1e-5), (0.01004, 1e-5), (0.0, 1e-5),
                                          (0.004, 5e-3), (0.03, 4e-3), (0.5, 2.0)])
@pytest.mark.parametrize("angle", [0.0, 0.9])
def test_isotropic_regimes_match_noncentral_chi_square(offset, sigma, angle):
    exact = ncx2.cdf((R / sigma) ** 2, 2, (offset / sigma) ** 2)
    got = pc_2d(rotate(angle) @ [offset, 0], sigma**2 * np.eye(2), R)
    assert got == pytest.approx(exact, rel=1e-7)


@pytest.mark.parametrize(
    "mu,sigma,angle",
    [
        ((0.004, 0.003), (1e-5, 3e-3), 0.7),  # narrow, anisotropic, inside
        ((0.006, 0.008), (2e-5, 4e-4), 1.1),  # mean on the boundary
        ((0.002, 0.0098), (3e-3, 1e-5), 0.0),  # narrow across the far edge
        ((0.02, 0.005), (5e-5, 0.5), 0.4),  # needle outside
        ((1.0, -0.5), (2.0, 0.7), 0.3),  # broad
        ((0.03, 0.02), (8e-3, 5e-3), 2.0),  # outside
    ],
)
def test_anisotropic_regimes_match_the_ray_reference(mu, sigma, angle):
    q = rotate(angle)
    got = pc_2d(q @ mu, q @ np.diag(np.square(sigma)) @ q.T, R)
    assert got == pytest.approx(ray_reference(mu, sigma), rel=1e-5)


@pytest.mark.parametrize(
    "miss,cov",
    [
        ([0.004, 0], np.eye(2) * 1e-18),  # sigma far below the disc
        ([0.004, 0], np.eye(2) * 1e12),  # sigma far above the disc
        ([0.004, 0], np.diag([1e-8, 1e6])),  # ill-conditioned
        ([0.004, 0], np.array([[1.0, 0.5], [0.0, 1.0]])),  # not symmetric
        ([np.nan, 0], np.eye(2)),
        ([0.004, 0], np.diag([1.0, -1.0])),
    ],
)
def test_unsupported_regimes_are_refused(miss, cov):
    with pytest.raises(ValueError):
        pc_2d(miss, cov, R)
