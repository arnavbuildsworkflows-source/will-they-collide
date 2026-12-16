"""Forecast residuals: older element set propagated to a newer epoch, minus the newer state.

The newer state is a proxy for truth. Components are km in the newer state's RIC axes.
"""

import numpy as np
import pandas as pd

from will_they_collide.propagate import satrec, states
from will_they_collide.screen import MU

MAX_LEAD_DAYS = 7.0
MANOEUVRE_KM = 1.0


def ric_basis(r: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Rows are the radial, along-track and cross-track unit vectors in the inertial frame."""
    radial = r / np.linalg.norm(r)
    normal = np.cross(r, v)
    cross = normal / np.linalg.norm(normal)
    return np.vstack([radial, np.cross(cross, radial), cross])


def semi_major_axis(mean_motion: pd.Series) -> pd.Series:
    return (MU / (mean_motion * 2 * np.pi / 86400) ** 2) ** (1 / 3)


def residuals(history: pd.DataFrame) -> pd.DataFrame:
    """One row per (object, older set, newer set) with 0 < lead <= 7 days."""
    rows, failed = [], 0
    for cat_id, group in history.sort_values("EPOCH").groupby("NORAD_CAT_ID"):
        sats = [satrec(record) for _, record in group.iterrows()]
        axis = semi_major_axis(group.MEAN_MOTION).to_numpy()
        epochs = pd.DatetimeIndex(group.EPOCH)
        for new in range(1, len(group)):
            try:
                r, v = states(sats[new], epochs[new : new + 1])
            except ValueError:
                failed += int(sum(0 < (epochs[new] - e).days + (epochs[new] - e).seconds / 86400 <= MAX_LEAD_DAYS
                                  for e in epochs[:new]))
                continue
            basis = ric_basis(r[0], v[0])
            for old in range(new):
                lead = (epochs[new] - epochs[old]).total_seconds() / 86400
                if not 0 < lead <= MAX_LEAD_DAYS:
                    continue
                try:
                    predicted, _ = states(sats[old], epochs[new : new + 1])
                except ValueError:
                    failed += 1
                    continue
                radial, along, cross = basis @ (predicted[0] - r[0])
                manoeuvre = bool(abs(axis[new] - axis[old]) > MANOEUVRE_KM)
                rows.append((cat_id, epochs[old], epochs[new], lead, radial, along, cross, manoeuvre))
    names = ["id", "older", "newer", "lead_days", "radial", "along", "cross", "manoeuvre"]
    result = pd.DataFrame(rows, columns=names)
    result.attrs["pairs_not_propagated"] = failed
    return result
