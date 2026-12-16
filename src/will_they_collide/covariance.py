"""Training-only residual covariance (km^2) by forecast-lead bin."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

LEAD_EDGES = (0.0, 1.0, 2.0, 3.0, 5.0, 7.0)  # days, bins are (low, high]
AXES = ["radial", "along", "cross"]
MIN_CASES = 30
TRAIN_FRACTION = 0.7


@dataclass(frozen=True)
class Entry:
    mean: np.ndarray
    cov: np.ndarray
    n: int
    scope: str  # "object" or "pooled"
    singular: bool
    targets: int | None = None  # distinct (object, newer set) behind n dependent rows


def lead_bin(lead_days: float) -> int | None:
    index = int(np.searchsorted(LEAD_EDGES, lead_days, side="left")) - 1
    return index if 0 <= index < len(LEAD_EDGES) - 1 else None


def split_by_time(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Cut the observation span at 70%; later cases are held out."""
    cut = data.newer.min() + TRAIN_FRACTION * (data.newer.max() - data.newer.min())
    return data[data.newer < cut], data[data.newer >= cut], cut


def _entry(rows: pd.DataFrame, scope: str) -> Entry:
    values = rows[AXES].to_numpy()
    cov = np.cov(values, rowvar=False, ddof=1)
    eigen = np.linalg.eigvalsh(cov)
    singular = bool(eigen[0] <= 1e-10 * eigen[-1])
    targets = len(rows[["id", "newer"]].drop_duplicates())
    return Entry(values.mean(axis=0), cov, len(rows), scope, singular, targets)


@dataclass(frozen=True)
class CovarianceModel:
    entries: dict[tuple[int | None, int], Entry]

    def lookup(self, cat_id: int, lead_days: float) -> Entry | None:
        """The object's own estimate if it has enough cases, else pooled, else None."""
        index = lead_bin(lead_days)
        return self.entries.get((cat_id, index)) or self.entries.get((None, index))


def fit_covariance(train: pd.DataFrame, min_cases: int = MIN_CASES) -> CovarianceModel:
    """Objects in the "targeted" group get their own entries but never enter a pooled one."""
    usable = train[~train.manoeuvre]
    usable = usable.assign(bin=usable.lead_days.map(lead_bin)).dropna(subset=["bin"])
    entries = {}
    for index, rows in usable.groupby("bin"):
        pool = rows[rows.group != "targeted"] if "group" in rows else rows
        if len(pool) >= min_cases:
            entries[None, int(index)] = _entry(pool, "pooled")
        for cat_id, own in rows.groupby("id"):
            if len(own) >= min_cases:
                entries[int(cat_id), int(index)] = _entry(own, "object")
    return CovarianceModel(entries)
