"""Monte Carlo check of the 2D integral. It does not test geometry or covariance realism."""

from dataclasses import dataclass

import numpy as np
from riskcore.mc import mvn_draws, stream
from riskcore.validate import wilson_interval

DRAWS = 10_000_000  # fixed budget, one seed, no retries
CHUNK = 1_000_000
MIN_HITS = 100  # about 10% relative standard error


@dataclass(frozen=True)
class Simulation:
    hits: int
    draws: int
    estimate: float
    low: float  # 99% Wilson interval
    high: float

    @property
    def conclusive(self) -> bool:
        return self.hits >= MIN_HITS

    def agrees(self, value: float) -> bool | None:
        return self.low <= value <= self.high if self.conclusive else None


def simulate(miss, cov, radius: float, draws: int = DRAWS, seed: int = 20261215) -> Simulation:
    rng = stream(seed, "pc_crosscheck")
    hits = 0
    for start in range(0, draws, CHUNK):
        points = mvn_draws(miss, cov, min(CHUNK, draws - start), rng)
        hits += int(np.count_nonzero((points**2).sum(axis=1) <= radius**2))
    low, high = wilson_interval(hits, draws, 0.99)
    return Simulation(hits, draws, hits / draws, low, high)
