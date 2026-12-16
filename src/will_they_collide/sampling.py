"""Seeded stratified sample of the archived band population, for history requests.

The representative draw sees only object IDs, source type and altitude. Close approaches enter
only the separate targeted list, which is taken from the objects the draw did not select.
"""

import numpy as np
import pandas as pd

from will_they_collide.screen import band_mask, mean_altitude_km

SUB_BANDS = (750, 800, 850, 900)  # km mean altitude; the lowest edge is included


def frame(groups: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per in-band object, stratified by source type and altitude sub-band."""
    rows = []
    for kind, elements in groups.items():
        inside = elements[band_mask(elements, SUB_BANDS[0], SUB_BANDS[-1])]
        altitude = mean_altitude_km(inside)
        index = np.clip(np.searchsorted(SUB_BANDS, altitude, side="left"), 1, len(SUB_BANDS) - 1)
        labels = [f"{kind} {SUB_BANDS[i - 1]}-{SUB_BANDS[i]}" for i in index]
        rows.append(pd.DataFrame({"id": inside.NORAD_CAT_ID.to_numpy(), "stratum": labels}))
    people = pd.concat(rows, ignore_index=True)
    if people.id.duplicated().any():
        raise ValueError("an object appears under more than one source type")
    return people


def allocate(sizes: pd.Series, n: int) -> pd.Series:
    """Proportional allocation by largest remainder, at least one object per stratum."""
    exact = sizes * n / sizes.sum()
    counts = np.floor(exact).astype(int)
    counts[(exact - counts).sort_values(ascending=False, kind="stable").index[: n - counts.sum()]] += 1
    for stratum in counts[counts == 0].index:
        counts[stratum] += 1
        counts[counts.idxmax()] -= 1
    return counts


def draw(people: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    """Simple random sample without replacement within each stratum."""
    sizes = people.groupby("stratum").size()
    counts, rng, rows = allocate(sizes, n), np.random.default_rng(seed), []
    for stratum, members in people.sort_values("id").groupby("stratum"):
        chosen = np.sort(rng.choice(members.id.to_numpy(), counts[stratum], replace=False))
        rows.append(pd.DataFrame({
            "id": chosen, "stratum": stratum, "size_stratum": sizes[stratum],
            "n_stratum": counts[stratum], "probability": counts[stratum] / sizes[stratum],
            "weight": sizes[stratum] / counts[stratum],
        }))
    return pd.concat(rows, ignore_index=True)


def targeted(events: pd.DataFrame, exclude: set, members: set, n: int) -> list[int]:
    """Objects of the closest events that are in the frame and not already chosen."""
    chosen: list[int] = []
    for event in events.sort_values(["miss_km", "id1", "id2"], kind="stable").itertuples():
        for cat_id in (event.id1, event.id2):
            if cat_id in members and cat_id not in exclude and cat_id not in chosen:
                chosen.append(int(cat_id))
        if len(chosen) >= n:
            return chosen[:n]
    raise ValueError(f"only {len(chosen)} of {n} targeted objects available")
