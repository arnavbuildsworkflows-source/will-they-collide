"""Held-out coverage by estimator, lead bin and level, and how much evidence stands behind it.

Separate from the percentage rating in realism.py, which it does not change.
"""

from math import ceil

import numpy as np
import pandas as pd
from riskcore.mc import stream
from riskcore.validate import coverage_share
from scipy.stats import chi2

from will_they_collide.covariance import LEAD_EDGES, CovarianceModel
from will_they_collide.realism import distances

LEVELS = (0.5, 0.9, 0.95, 0.99)
BLOCK_DAYS = 7  # at least the longest lead, so cases in different blocks share little history
MIN_OBJECTS = 30  # provisional: rule of thumb for resampling clusters
MIN_BLOCKS = 8  # provisional
RESAMPLES = 2000


def minimum_targets(half_width: float, share: float = 0.95) -> int:
    """Independent targets for a 95% normal interval of this half width around the share.

    A lower bound: dependence between targets raises the number needed.
    """
    return ceil(1.96**2 * share * (1 - share) / half_width**2)


def _row(cases: pd.DataFrame, estimator: str, lead_bin, level: float) -> dict:
    return {
        "estimator": estimator, "lead_bin": lead_bin, "level": level, "n": len(cases),
        "share": float(coverage_share(cases.d2, level=level)[1]),
        "targets": int(cases.newer.nunique()), "objects": int(cases.id.nunique()),
    }


def _coverage(estimators: dict[str, pd.DataFrame]) -> list[dict]:
    rows = []
    for name, cases in estimators.items():
        if cases.empty:
            continue
        groups = [("all", cases)] + [(int(k), g) for k, g in cases.groupby("bin")]
        rows += [_row(g, name, k, level) for k, g in groups for level in LEVELS]
    return rows


def _interval(cases: pd.DataFrame, cluster: pd.Series) -> list[float] | None:
    """95% interval for the 95% share, resampling whole clusters with replacement."""
    inside = (cases.d2 <= chi2.ppf(0.95, 3)).groupby(cluster.to_numpy()).agg(["sum", "size"]).to_numpy()
    if len(inside) < 2:
        return None
    picks = stream(1, "coverage_clusters").integers(len(inside), size=(RESAMPLES, len(inside)))
    totals = inside[picks].sum(axis=1)
    return [float(q) for q in np.quantile(totals[:, 0] / totals[:, 1], [0.025, 0.975])]


def _blocks(cases: pd.DataFrame) -> pd.Series:
    newer = pd.DatetimeIndex([target[1] for target in cases.newer])
    return pd.Series((newer - newer.min()).days // BLOCK_DAYS if len(newer) else [], dtype=int)


def _sufficiency(cases: pd.DataFrame, blocks: pd.Series) -> list[dict]:
    per_bin = cases.groupby("bin").newer.nunique()
    smallest = int(per_bin.reindex(range(len(LEAD_EDGES) - 1), fill_value=0).min())
    checks = [
        ("distinct targets", int(cases.newer.nunique()), minimum_targets(0.03),
         "95% interval of +/-3 points if targets were independent (lower bound)"),
        ("distinct objects", int(cases.id.nunique()), MIN_OBJECTS, "rule of thumb for cluster resampling"),
        ("smallest lead-bin targets", smallest, minimum_targets(0.05),
         "95% interval of +/-5 points in every lead bin if independent"),
        ("7-day time blocks", int(blocks.nunique()), MIN_BLOCKS, "judgement on serial dependence"),
    ]
    return [
        {"criterion": name, "observed": seen, "required": need, "met": seen >= need,
         "status": "provisional", "basis": basis}
        for name, seen, need, basis in checks
    ]


def assess_evidence(model: CovarianceModel, test: pd.DataFrame) -> dict:
    """Coverage as used, for object-specific entries, and for the pooled estimate on every case."""
    used = distances(model, test).dropna(subset=["d2"])
    pooled_model = CovarianceModel({k: v for k, v in model.entries.items() if k[0] is None})
    pooled = distances(pooled_model, test).dropna(subset=["d2"])
    estimators = {"as_used": used, "object": used[used.scope == "object"], "pooled": pooled}
    blocks = _blocks(used)
    checks = _sufficiency(used, blocks)
    return {
        "coverage": _coverage(estimators),
        "uncertainty": {
            "by_object": _interval(used, used.id) if len(used) else None,
            "by_time_block": _interval(used, blocks) if len(used) else None,
        },
        "sufficiency": checks,
        "sufficient": all(c["met"] for c in checks),
    }
