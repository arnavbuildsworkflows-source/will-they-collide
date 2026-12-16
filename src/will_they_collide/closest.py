"""Refine the time of closest approach: the root of r . v."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

Relative = Callable[[float], tuple[np.ndarray, np.ndarray]]


@dataclass(frozen=True)
class Approach:
    t: float
    miss_km: float
    rel_speed_kms: float
    at_endpoint: bool


def closest_approach(relative: Relative, t_low: float, t_high: float) -> Approach:
    """Minimum separation in a window short enough to hold one minimum."""

    def range_rate(t: float) -> float:
        r, v = relative(t)
        return float(r @ v)

    if range_rate(t_low) >= 0:
        t, endpoint = t_low, True
    elif range_rate(t_high) <= 0:
        t, endpoint = t_high, True
    else:
        t, endpoint = brentq(range_rate, t_low, t_high, xtol=1e-6), False
    r, v = relative(t)
    return Approach(float(t), float(np.linalg.norm(r)), float(np.linalg.norm(v)), endpoint)
