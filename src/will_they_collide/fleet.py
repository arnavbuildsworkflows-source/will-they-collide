"""Illustrative insured fleet. Every value here is an assumption, not observed pricing.

`annual_pc` is an assumed yearly collision probability. It is never derived from the
probability of a single screened encounter.
"""

import numpy as np
import pandas as pd
from riskcore.metrics import expected_loss

BANDS = ("750-800", "800-850", "850-900")


def make_fleet(
    size: int, insured_value: float, loss_share: float, annual_pc: float, currency: str = "CAD"
) -> pd.DataFrame:
    """Identical satellites spread evenly over the altitude sub-bands."""
    return pd.DataFrame(
        {
            "sat_id": range(size),
            "band": np.resize(BANDS, size),
            "insured_value": float(insured_value),
            "loss_share": float(loss_share),
            "annual_pc": float(annual_pc),
            "currency": currency,
            "source": "assumed",
        }
    )


def check(fleet: pd.DataFrame) -> None:
    if fleet.sat_id.duplicated().any():  # duplicates would share one random stream
        raise ValueError("sat_id must be unique")
    if fleet.currency.nunique() != 1:
        raise ValueError("fleet must be in a single currency")
    shares = fleet[["annual_pc", "loss_share"]]
    if not ((shares >= 0) & (shares <= 1)).all().all() or not (fleet.insured_value >= 0).all():
        raise ValueError("probabilities and loss shares must be in [0, 1], values non-negative")


def annual_expected_loss(fleet: pd.DataFrame) -> float:
    check(fleet)
    return float(np.sum(expected_loss(fleet.annual_pc, fleet.loss_share, fleet.insured_value)))
