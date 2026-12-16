"""Screen element sets with SGP4 and refine each encounter."""

import numpy as np
import pandas as pd
from sgp4.api import SatrecArray

from will_they_collide.closest import closest_approach
from will_they_collide.propagate import julian, satrec
from will_they_collide.screen import screen

COLUMNS = ["id1", "id2", "tca", "miss_km", "rel_speed_kms", "at_endpoint"]


def find_events(
    elements: pd.DataFrame, start: pd.Timestamp, duration_s: float, threshold_km: float
) -> pd.DataFrame:
    """One element set per object. Objects with SGP4 errors give no states at those times."""
    sats = [satrec(record) for _, record in elements.iterrows()]
    array = SatrecArray(sats)

    def at(seconds: np.ndarray) -> pd.DatetimeIndex:
        return start + pd.to_timedelta(np.atleast_1d(seconds), unit="s")

    def states_at(seconds: np.ndarray):
        error, r, v = array.sgp4(*julian(at(seconds)))
        r[error != 0] = np.nan
        return r, v

    rows = []
    for i, j, guess in screen(states_at, duration_s, threshold_km):

        def relative(t: float, i: int = i, j: int = j):
            jd, fraction = julian(at(t))
            _, r1, v1 = sats[i].sgp4(jd[0], fraction[0])
            _, r2, v2 = sats[j].sgp4(jd[0], fraction[0])
            return np.subtract(r1, r2), np.subtract(v1, v2)

        low, high = max(guess - 10, 0.0), min(guess + 10, duration_s)
        best = closest_approach(relative, low, high)
        if best.miss_km <= threshold_km:
            ids = sats[i].satnum, sats[j].satnum
            rows.append((*ids, at(best.t)[0], best.miss_km, best.rel_speed_kms, best.at_endpoint))
    return pd.DataFrame(rows, columns=COLUMNS)
