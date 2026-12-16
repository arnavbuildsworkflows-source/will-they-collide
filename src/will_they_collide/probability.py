"""2D encounter-plane collision probability for one encounter (not an annual rate)."""

from typing import Self

import numpy as np
import pandas as pd
from riskcore.models import RiskModel
from riskcore.report import Scorecard
from scipy.integrate import quad
from scipy.special import ndtr

from will_they_collide.covariance import MIN_CASES, CovarianceModel, fit_covariance
from will_they_collide.plane import Encounter, Unsupported, encounter
from will_they_collide.realism import assess
from will_they_collide.residuals import ric_basis

HARD_BODY_RADIUS_KM = 0.010


# supported range of the principal standard deviations relative to the disc radius
SIGMA_RANGE = (1e-6, 1e7)
MAX_SIGMA_RATIO = 1e6
TAIL = 40.0  # standard deviations beyond which the density is zero in double precision
BREAKS = np.array([-8.0, -4.0, -1.0, 0.0, 1.0, 4.0, 8.0])


def _strips(mu, sigma, radius: float) -> float:
    """Integrate strips along the first principal axis, split where the integrand is sharp."""
    low, high = max(-radius, mu[0] - TAIL * sigma[0]), min(radius, mu[0] + TAIL * sigma[0])
    if low >= high:
        return 0.0
    edge = np.abs(mu[1]) + BREAKS * sigma[1]  # where the strip end crosses the second-axis mass
    edge = np.sqrt(radius**2 - edge[(edge > 0) & (edge < radius)] ** 2)
    scale = [sigma[0] / max(1.0, abs(end - mu[0]) / sigma[0]) for end in (low, high)]
    steep = np.array([1.0, 4.0, 16.0])  # a density tail cut by the disc decays on this scale
    points = np.concatenate(
        [mu[0] + BREAKS * sigma[0], edge, -edge, low + steep * scale[0], high - steep * scale[1]]
    )

    def strip(angle: float) -> float:
        # x = radius sin(angle) removes the square-root singularity at the disc edge
        x, half = radius * np.sin(angle), radius * np.cos(angle)
        density = np.exp(-0.5 * ((x - mu[0]) / sigma[0]) ** 2) / (sigma[0] * np.sqrt(2 * np.pi))
        lower, upper = (-half - mu[1]) / sigma[1], (half - mu[1]) / sigma[1]
        if lower > 0:  # use the lower tail to keep precision
            lower, upper = -upper, -lower
        return density * (ndtr(upper) - ndtr(lower)) * half

    start, end = np.arcsin(low / radius), np.arcsin(high / radius)
    inner = np.unique(np.arcsin(points[(points > low) & (points < high)] / radius))
    value, error = quad(
        strip, start, end, points=inner, epsabs=0, epsrel=1e-10, limit=500, full_output=1
    )[:2]
    if error > 1e-7 * value + 1e-20:
        raise Unsupported("integration_not_converged", "probability integral did not converge")
    return float(value)


def pc_2d(miss, cov, radius: float) -> float:
    """Gaussian mass in the disc of given radius at the origin, mean at the miss vector."""
    miss, cov = np.asarray(miss, dtype=float), np.asarray(cov, dtype=float)
    if not (np.isfinite(miss).all() and np.isfinite(cov).all() and 0 <= radius < np.inf):
        raise Unsupported("invalid_input", "miss, covariance and radius must be finite")
    if not np.allclose(cov, cov.T, rtol=1e-9, atol=0):
        raise Unsupported("invalid_input", "covariance is not symmetric")
    if radius == 0:
        return 0.0
    values, vectors = np.linalg.eigh(cov)
    if values[0] <= 0:
        raise Unsupported("unsupported_covariance", "covariance is not positive definite")
    mu, sigma = vectors.T @ miss, np.sqrt(values)
    low, high = SIGMA_RANGE
    if sigma[0] < low * radius or sigma[1] > high * radius or sigma[1] > MAX_SIGMA_RATIO * sigma[0]:
        raise Unsupported("unsupported_covariance", "standard deviations outside the supported range")
    value, other = _strips(mu, sigma, radius), _strips(mu[::-1], sigma[::-1], radius)
    if abs(value - other) > 1e-6 * max(value, other) + 1e-20:
        raise Unsupported("integration_not_converged", "the two integration orders disagree")
    return min(value, 1.0)


class CollisionModel(RiskModel):
    name = "encounter_plane_pc"

    def __init__(self, radius_km: float = HARD_BODY_RADIUS_KM, min_cases: int = MIN_CASES):
        self.radius_km, self.min_cases = radius_km, min_cases
        self.covariance: CovarianceModel | None = None

    def fit(self, train: pd.DataFrame) -> Self:
        self.covariance = fit_covariance(train, self.min_cases)
        return self

    def plane(self, row) -> Encounter:
        """Bias-corrected encounter plane for one event; raises Unsupported with a reason.

        The training mean is a forecast bias, so it is subtracted from each forecast state.
        """
        if getattr(row, "error", None) == "propagation_error":
            raise Unsupported("propagation_error", "state could not be propagated")
        if not np.isfinite([row.lead1, row.lead2]).all():
            raise Unsupported("no_forecast_lead", "element epoch is not before closest approach")
        sides = []
        for cat_id, lead, r, v in ((row.id1, row.lead1, row.r1, row.v1), (row.id2, row.lead2, row.r2, row.v2)):
            entry = self.covariance.lookup(cat_id, lead)
            if entry is None:
                raise Unsupported("no_covariance", f"no training covariance for {cat_id} at {lead} days")
            if entry.singular:
                raise Unsupported("singular_covariance", f"singular covariance for {cat_id}")
            sides.append((r - ric_basis(r, v).T @ entry.mean, v, entry.cov))
        return encounter(*sides[0], *sides[1])

    def score(self, X: pd.DataFrame) -> pd.DataFrame:
        """pc_2d per row, or NaN with the reason it is unavailable. Never a zero stand-in."""
        rows = []
        for row in X.itertuples():
            try:
                plane = self.plane(row)
                rows.append((pc_2d(plane.miss, plane.cov, self.radius_km), None))
            except Unsupported as error:
                rows.append((np.nan, error.code))
        return pd.DataFrame(rows, columns=["pc_2d", "reason"], index=X.index)

    def predict(self, X: pd.DataFrame) -> pd.Series:
        return self.score(X).pc_2d

    def validate(self, test: pd.DataFrame) -> Scorecard:
        return assess(self.covariance, test).scorecard
