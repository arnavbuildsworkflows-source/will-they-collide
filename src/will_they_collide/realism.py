"""Do held-out residuals fall inside the 95% chi-square(3) ellipsoid as often as promised?"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from riskcore.report import Scorecard, TestResult
from riskcore.validate import coverage_share, mahalanobis_sq

from will_they_collide.covariance import AXES, MIN_CASES, CovarianceModel, lead_bin


@dataclass(frozen=True)
class Realism:
    n: int
    share: float | None
    unscored: int  # held-out cases with no usable training covariance
    by_bin: pd.DataFrame
    scorecard: Scorecard
    n_newer: int  # distinct (object, newer set) behind n; cases sharing one are dependent
    n_objects: int
    excluded_manoeuvre: int
    by_scope: list[dict]  # coverage pooled over cases, split by the covariance used
    evidence: str  # "insufficient" or "limited", separate from the percentage rating
    evidence_reason: str


def evidence(targets: int) -> tuple[str, str]:
    """How much a share can support. Rows that share a target are not independent evidence."""
    counted = f"{targets} distinct target{'' if targets == 1 else 's'}"
    if targets < MIN_CASES:
        return "insufficient", f"{counted}, fewer than {MIN_CASES}"
    return "limited", f"{counted}; dependence between them is not modelled"


def verdict(share: float) -> str:
    """Within 3 points of 95% passes, up to 8 watches, above fails (either side)."""
    gap = round(abs(share - 0.95), 9)
    return "pass" if gap <= 0.03 else "watch" if gap <= 0.08 else "fail"


def distances(model: CovarianceModel, test: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for case in test[~test.manoeuvre].itertuples():
        entry = model.lookup(case.id, case.lead_days)
        if entry is None or entry.singular:
            rows.append((lead_bin(case.lead_days), np.nan, None, case.id, None))
            continue
        error = np.array([getattr(case, axis) for axis in AXES]) - entry.mean
        rows.append((lead_bin(case.lead_days), mahalanobis_sq(error, entry.cov)[0], (case.id, case.newer),
                     case.id, entry.scope))
    return pd.DataFrame(rows, columns=["bin", "d2", "newer", "id", "scope"])


def assess(model: CovarianceModel, test: pd.DataFrame) -> Realism:
    d2 = distances(model, test)
    scored = d2.dropna(subset=["d2"])
    share = coverage_share(scored.d2)[1] if len(scored) else None
    n = len(scored)
    outcome = verdict(share) if n >= MIN_CASES else "unavailable"
    result = TestResult("coverage_95", share, None, "|share-0.95|<=0.03", outcome)
    rating = "watch" if outcome == "unavailable" else outcome
    by_bin = pd.DataFrame(
        [(int(k), *coverage_share(g.d2)[:2], g.newer.nunique(), g.id.nunique())
         for k, g in scored.groupby("bin")],
        columns=["bin", "n", "share", "targets", "objects"],
    )
    by_scope = [
        {"scope": k, "n": len(g), "share": float(coverage_share(g.d2)[1]), "targets": g.newer.nunique()}
        for k, g in scored.groupby("scope")
    ]
    targets = int(scored.newer.nunique())
    card = Scorecard("sgp4_residual_covariance", [result], rating)
    return Realism(
        n, share, len(d2) - n, by_bin, card, targets, int(scored.id.nunique()),
        int(test.manoeuvre.sum()), by_scope, *evidence(targets),
    )
