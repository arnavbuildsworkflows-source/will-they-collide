"""One-driver-at-a-time sensitivity of the illustrative fleet loss."""

import pandas as pd

from will_they_collide.fleet import make_fleet
from will_they_collide.losses import simulate_losses, summarise

# Assumed for illustration only (decision D15). Not market data or observed pricing.
BASE = {
    "fleet_size": 40,
    "insured_value": 50_000_000.0,  # CAD per satellite
    "loss_share": 0.7,
    "annual_pc": 0.002,
    "rho": 0.0,
    "seed": 20261215,
}
GRIDS = {
    "fleet_size": [10, 40, 100],
    "insured_value": [10_000_000.0, 50_000_000.0, 200_000_000.0],
    "loss_share": [0.3, 0.7, 1.0],
    "rho": [0.0, 0.2, 0.5],
    "annual_pc": [0.0005, 0.002, 0.01],
}


def run(assumptions: dict, draws: int) -> dict:
    fleet = make_fleet(*(assumptions[k] for k in ("fleet_size", "insured_value", "loss_share", "annual_pc")))
    return summarise(simulate_losses(fleet, draws, seed=assumptions["seed"], rho=assumptions["rho"]))


def sensitivity(base: dict = BASE, draws: int = 200_000) -> dict[str, pd.DataFrame]:
    tables = {}
    for driver, grid in GRIDS.items():
        rows = []
        for value in grid:
            result = run(base | {driver: value}, draws)
            rows.append((value, result["el"], result["var995"], "illustrative"))
        tables[driver] = pd.DataFrame(rows, columns=["value", "el", "var995", "label"])
    return tables
