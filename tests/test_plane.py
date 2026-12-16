import numpy as np
import pytest

from will_they_collide.plane import encounter

# SYNTHETIC geometry: two objects 2 km apart radially, crossing at right angles
R1, V1 = np.array([7000.0, 0, 0]), np.array([0.0, 7.5, 0])
R2, V2 = np.array([7002.0, 0, 0]), np.array([0.0, 0, 7.5])


def test_axes_are_orthonormal_and_perpendicular_to_relative_velocity():
    event = encounter(R1, V1, np.eye(3), R2, V2, np.eye(3))
    np.testing.assert_allclose(event.axes @ event.axes.T, np.eye(2), atol=1e-12)
    np.testing.assert_allclose(event.axes @ (V1 - V2), 0, atol=1e-12)


def test_identity_covariances_add_to_two_identity():
    event = encounter(R1, V1, np.eye(3), R2, V2, np.eye(3))
    np.testing.assert_allclose(event.cov, 2 * np.eye(2), atol=1e-12)
    np.testing.assert_allclose(event.miss, [2.0, 0.0], atol=1e-12)


def test_ric_covariance_is_rotated_before_adding():
    # along-track variance 4: along-track is +y for object 1, +z for object 2
    cov = np.diag([0.0, 4.0, 0.0])
    event = encounter(R1, V1, cov, R2, V2, cov)
    third = event.axes[1]  # in the y-z plane, perpendicular to (0, 1, -1)
    np.testing.assert_allclose(np.abs(third), [0, 2**-0.5, 2**-0.5])
    np.testing.assert_allclose(event.cov, [[0, 0], [0, 4.0]], atol=1e-12)


def test_degenerate_relative_velocity_is_refused():
    with pytest.raises(ValueError, match="relative velocity"):
        encounter(R1, V1, np.eye(3), R2, V1, np.eye(3))
