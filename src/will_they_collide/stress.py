"""Debris event in one band: multiply its collision hazard rate (illustrative assumption)."""

import pandas as pd


def stress_band(fleet: pd.DataFrame, band: str, multiplier: float) -> pd.DataFrame:
    """Hazard times m, so p becomes 1 - (1 - p)^m. Other bands are unchanged."""
    inside = fleet.band == band
    if not inside.any() or multiplier < 0:
        raise ValueError("unknown band or negative multiplier")
    stressed = fleet.copy()
    stressed.loc[inside, "annual_pc"] = 1 - (1 - fleet.annual_pc[inside]) ** multiplier
    return stressed
