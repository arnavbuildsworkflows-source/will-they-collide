"""Fixed study periods for real runs (PROPOSED, awaiting founder approval).

See docs/calibration_plan.md. Demo runs do not use these.
"""

import pandas as pd

# First and last element-epoch day, UTC, both included. PROPOSED.
DEVELOPMENT = ("2026-09-15", "2026-11-15")
HOLDOUT = ("2026-11-23", "2026-12-15")  # the week before it is an embargo
FINAL_UNTOUCHED = ("2027-01-01", "2027-02-28")  # never read by this code
# An element set is taken as available this long after its epoch (no publication time supplied).
AVAILABILITY_DELAY = pd.Timedelta(days=1)


def _inside(epochs: pd.Series, period: tuple[str, str]) -> pd.Series:
    first, last = (pd.Timestamp(day, tz="UTC") for day in period)
    return (epochs >= first) & (epochs < last + pd.Timedelta(days=1))


def within_periods(history: pd.DataFrame) -> pd.DataFrame:
    """Drop embargo, final-period and out-of-study records before any residual is computed."""
    return history[_inside(history.EPOCH, DEVELOPMENT) | _inside(history.EPOCH, HOLDOUT)]


def split_fixed(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Development pairs train, holdout pairs test; both sets of a pair lie in the period."""
    train, test = (
        data[_inside(data.older, period) & _inside(data.newer, period)]
        for period in (DEVELOPMENT, HOLDOUT)
    )
    for name, part in (("development", train), ("holdout", test)):
        if part.empty:
            raise ValueError(f"no residual pair in the {name} period; see docs/calibration_plan.md")
    return train, test, pd.Timestamp(HOLDOUT[0], tz="UTC")
