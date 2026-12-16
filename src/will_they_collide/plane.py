"""Encounter plane at closest approach: perpendicular to the relative velocity.

Covariances are added, which assumes the two objects' errors are independent. Motion is
assumed straight during the encounter, so very slow relative speeds are refused.
"""

from dataclasses import dataclass

import numpy as np

from will_they_collide.residuals import ric_basis

MIN_REL_SPEED = 0.05  # km/s


class Unsupported(ValueError):
    """A case outside the model's domain; `code` is the reason recorded for it."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Encounter:
    miss: np.ndarray  # km, in plane coordinates
    cov: np.ndarray  # km^2, 2x2
    axes: np.ndarray  # rows: the two plane axes in TEME


def encounter(r1, v1, cov1_ric, r2, v2, cov2_ric) -> Encounter:
    """Object 2 relative to object 1; covariances are each object's own RIC frame."""
    relative, velocity = np.subtract(r2, r1), np.subtract(v2, v1)
    speed = np.linalg.norm(velocity)
    if speed < MIN_REL_SPEED:
        raise Unsupported("slow_relative_velocity", "relative velocity too small for an encounter plane")
    normal = velocity / speed
    across = relative - (relative @ normal) * normal
    if np.linalg.norm(across) < 1e-9:  # head-on: any perpendicular direction will do
        across = np.cross(normal, np.eye(3)[np.argmin(np.abs(normal))])
    x = across / np.linalg.norm(across)
    axes = np.vstack([x, np.cross(normal, x)])
    total = sum(
        ric_basis(np.asarray(r), np.asarray(v)).T @ cov @ ric_basis(np.asarray(r), np.asarray(v))
        for r, v, cov in ((r1, v1, cov1_ric), (r2, v2, cov2_ric))
    )
    return Encounter(axes @ relative, axes @ total @ axes.T, axes)
