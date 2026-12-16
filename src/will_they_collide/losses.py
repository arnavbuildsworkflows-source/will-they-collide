"""Annual fleet loss distribution with one-factor Gaussian dependence (rho=0: independent)."""

import numpy as np
import pandas as pd
from riskcore.dist import quantile
from riskcore.mc import stream
from scipy.stats import binom, norm

from will_they_collide.fleet import check

CHUNK = 100_000


def simulate_losses(fleet: pd.DataFrame, draws: int, seed: int = 20261215, rho: float = 0.0) -> np.ndarray:
    """Same seed gives the same shocks, so scenarios are compared on paired draws."""
    check(fleet)
    if not 0 <= rho < 1:
        raise ValueError("rho must be in [0, 1)")
    common = stream(seed, "common")
    own = [stream(seed, "own", sat) for sat in fleet.sat_id]
    threshold = norm.ppf(fleet.annual_pc.to_numpy())
    severity = (fleet.loss_share * fleet.insured_value).to_numpy()
    losses = []
    for start in range(0, draws, CHUNK):
        n = min(CHUNK, draws - start)
        shock = np.column_stack([rng.standard_normal(n) for rng in own])
        latent = np.sqrt(rho) * common.standard_normal((n, 1)) + np.sqrt(1 - rho) * shock
        losses.append((latent < threshold) @ severity)
    return np.concatenate(losses)


def summarise(losses: np.ndarray, level: float = 0.995) -> dict:
    """Mean and its standard error; quantile (linear) with a 95% order-statistic interval."""
    ordered, n = np.sort(losses), len(losses)
    ranks = np.clip(binom.ppf([0.025, 0.975], n, level).astype(int) + [-1, 0], 0, n - 1)
    return {
        "el": float(losses.mean()),
        "el_se": float(losses.std(ddof=1) / np.sqrt(n)),
        "var995": float(quantile(losses, level)),
        "var995_interval": tuple(float(x) for x in ordered[ranks]),
        "draws": n,
    }
