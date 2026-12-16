"""Geometry for the web scene: osculating elements, approach track and ellipse."""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from will_they_collide.plane import encounter
from will_they_collide.propagate import satrec, states
from will_they_collide.screen import MU

ELLIPSE_CONFIDENCE = 0.95


def elements_from_state(r: np.ndarray, v: np.ndarray) -> dict:
    """Osculating classical elements for an inclined, non-circular orbit."""
    radius = np.linalg.norm(r)
    h = np.cross(r, v)
    node = np.cross([0.0, 0.0, 1.0], h)
    ecc = np.cross(v, h) / MU - r / radius
    e = np.linalg.norm(ecc)
    normal = h / np.linalg.norm(h)

    def angle(a, b) -> float:
        """Angle from a to b about the orbit normal, in radians."""
        return np.arctan2(np.cross(a, b) @ normal, a @ b)

    nu = angle(ecc, r)
    anomaly = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    degrees = lambda x: float(np.degrees(x) % 360)
    return {
        "a_km": float(1 / (2 / radius - v @ v / MU)),
        "e": float(e),
        "i_deg": float(np.degrees(np.arccos(normal[2]))),
        "raan_deg": degrees(np.arctan2(node[1], node[0])),
        "argp_deg": degrees(angle(node, ecc)),
        "M0_deg": degrees(anomaly - e * np.sin(anomaly)),
    }


def approach(
    primary: pd.Series, secondary: pd.Series, tca: pd.Timestamp, step_s: int = 60, axes=None
) -> list[dict]:
    """Nominal positions in the encounter plane (km), origin at the primary's position at TCA.

    Pass the axes of the bias-corrected plane so that tracks and covariance share them.
    This is a projection: motion along the relative velocity is not visible.
    """
    offsets = np.arange(-1800, 1, step_s)
    times = pd.DatetimeIndex(tca + pd.to_timedelta(offsets, unit="s"))
    (r1, v1), (r2, v2) = (states(satrec(record), times) for record in (primary, secondary))
    if axes is None:
        axes = encounter(r1[-1], v1[-1], np.zeros((3, 3)), r2[-1], v2[-1], np.zeros((3, 3))).axes
    one, two = (r1 - r1[-1]) @ axes.T, (r2 - r1[-1]) @ axes.T
    return [
        {"t_s": int(t), "primary": p.round(6).tolist(), "secondary": s.round(6).tolist()}
        for t, p, s in zip(offsets, one, two)
    ]


def ellipse(cov: np.ndarray) -> dict:
    values, vectors = np.linalg.eigh(cov)
    scale = np.sqrt(chi2.ppf(ELLIPSE_CONFIDENCE, 2))
    major = vectors[:, 1]
    return {
        "a_km": float(scale * np.sqrt(values[1])),
        "b_km": float(scale * np.sqrt(values[0])),
        "rot_deg": float(np.degrees(np.arctan2(major[1], major[0])) % 180),
    }
