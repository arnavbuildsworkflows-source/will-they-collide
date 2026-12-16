"""Coarse screening: spatial search on a time grid, then a straight-line pre-filter."""

from collections.abc import Callable

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

MU, EARTH_RADIUS = 398600.8, 6378.135  # WGS-72, km^3/s^2 and km
MAX_REL_SPEED = 16.0  # km/s, above twice the LEO orbital speed
CURVATURE_MARGIN = 0.5  # km; 0.5 * 0.02 km/s^2 * (5 s)^2 = 0.25 km, doubled
States = Callable[[np.ndarray], tuple[np.ndarray, np.ndarray]]


def mean_altitude_km(elements: pd.DataFrame) -> pd.Series:
    rate = elements.MEAN_MOTION * 2 * np.pi / 86400
    return (MU / rate**2) ** (1 / 3) - EARTH_RADIUS


def band_mask(elements: pd.DataFrame, low_km: float, high_km: float) -> pd.Series:
    return mean_altitude_km(elements).between(low_km, high_km)


def screen(
    states_at: States, duration: float, threshold: float, step: float = 10.0, chunk: int = 360
) -> list[tuple[int, int, float]]:
    """Candidate (i, j, seconds) with i < j, one per encounter. Times are offsets in seconds."""
    times = np.arange(0.0, duration + step / 2, step)
    radius = threshold + CURVATURE_MARGIN + MAX_REL_SPEED * step / 2
    hits: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for start in range(0, len(times), chunk):
        block = times[start : start + chunk]
        r, v = states_at(block)
        for k, t in enumerate(block):
            usable = np.flatnonzero(np.isfinite(r[:, k]).all(axis=1))
            pairs = cKDTree(r[usable, k]).query_pairs(radius, output_type="ndarray")
            i, j = usable[pairs].T
            dr, dv = r[i, k] - r[j, k], v[i, k] - v[j, k]
            speed2 = np.maximum((dv**2).sum(1), 1e-12)
            lag = np.clip(-(dr * dv).sum(1) / speed2, -step / 2, step / 2)
            lag = np.clip(t + lag, 0.0, duration) - t
            miss = np.linalg.norm(dr + dv * lag[:, None], axis=1)
            for n in np.flatnonzero(miss <= threshold + CURVATURE_MARGIN):
                pair = (int(min(i[n], j[n])), int(max(i[n], j[n])))
                hits.setdefault(pair, []).append((float(t + lag[n]), float(miss[n])))
    return _one_per_encounter(hits, 2 * step)


def _one_per_encounter(hits: dict, gap: float) -> list[tuple[int, int, float]]:
    events = []
    for pair, samples in sorted(hits.items()):
        group = [samples[0]]
        for sample in [*samples[1:], (np.inf, 0.0)]:
            if sample[0] - group[-1][0] > gap:
                events.append((*pair, min(group, key=lambda s: s[1])[0]))
                group = []
            group.append(sample)
    return events
