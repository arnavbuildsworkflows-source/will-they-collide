"""2D encounter-plane collision probability for one encounter (not an annual rate)."""

from typing import Self

import numpy as np
import pandas as pd
from riskcore.models import RiskModel
from riskcore.report import Scorecard
from scipy.integrate import quad
from scipy.special import ndtr

from will_they_collide.covariance import MIN_CASES, CovarianceModel, fit_covariance
from will_they_collide.plane import encounter
from will_they_collide.realism import assess
from will_they_collide.residuals import ric_basis

HARD_BODY_RADIUS_KM = 0.010


def pc_2d(miss, cov, radius: float) -> float:
    """Gaussian mass in the disc of given radius at the origin, mean at the miss vector."""
    if radius == 0:
        return 0.0
    values, vectors = np.linalg.eigh(np.asarray(cov, dtype=float))
    if values[0] <= 0:
        raise ValueError("covariance is not positive definite")
    mu, sigma = vectors.T @ np.asarray(miss, dtype=float), np.sqrt(values)

    def strip(angle: float) -> float:
        # x = radius sin(angle) removes the square-root singularity at the disc edge
        x, half = radius * np.sin(angle), radius * np.cos(angle)
        density = np.exp(-0.5 * ((x - mu[0]) / sigma[0]) ** 2) / (sigma[0] * np.sqrt(2 * np.pi))
        low, high = (-half - mu[1]) / sigma[1], (half - mu[1]) / sigma[1]
        if low > 0:  # use the lower tail to keep precision
            low, high = -high, -low
        return density * (ndtr(high) - ndtr(low)) * half

    return float(quad(strip, -np.pi / 2, np.pi / 2, epsabs=0, epsrel=1e-11, limit=200)[0])


class CollisionModel(RiskModel):
    name = "encounter_plane_pc"

    def __init__(self, radius_km: float = HARD_BODY_RADIUS_KM, min_cases: int = MIN_CASES):
        self.radius_km, self.min_cases = radius_km, min_cases
        self.covariance: CovarianceModel | None = None

    def fit(self, train: pd.DataFrame) -> Self:
        self.covariance = fit_covariance(train, self.min_cases)
        return self

    def event(self, row) -> tuple[np.ndarray, np.ndarray] | None:
        """(miss, cov) in the encounter plane, or None without a usable covariance.

        The training mean is a forecast bias, so it is subtracted from each forecast state.
        """
        sides = []
        for cat_id, lead, r, v in ((row.id1, row.lead1, row.r1, row.v1), (row.id2, row.lead2, row.r2, row.v2)):
            entry = self.covariance.lookup(cat_id, lead)
            if entry is None or entry.singular:
                return None
            sides.append((r - ric_basis(r, v).T @ entry.mean, v, entry.cov))
        plane = encounter(*sides[0], *sides[1])
        return plane.miss, plane.cov

    def predict(self, X: pd.DataFrame) -> pd.Series:
        events = [self.event(row) for row in X.itertuples()]
        values = [np.nan if e is None else pc_2d(*e, self.radius_km) for e in events]
        return pd.Series(values, index=X.index, name="pc_2d")

    def validate(self, test: pd.DataFrame) -> Scorecard:
        return assess(self.covariance, test).scorecard
