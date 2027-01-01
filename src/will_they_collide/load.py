"""Read OMM CSV element sets. Catalogue numbers may exceed five digits."""

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from will_they_collide.screen import band_mask

NUMERIC = [
    "MEAN_MOTION", "ECCENTRICITY", "INCLINATION", "RA_OF_ASC_NODE", "ARG_OF_PERICENTER",
    "MEAN_ANOMALY", "BSTAR", "MEAN_MOTION_DOT", "MEAN_MOTION_DDOT",
]
KEY = ["NORAD_CAT_ID", "EPOCH"]


def read_omm(path: Path, retrieved: datetime, keep_last_reissue: bool = False) -> tuple[pd.DataFrame, int]:
    """Return records and the number of duplicates removed. Corrupt input raises.

    Two different records for one object and epoch are refused unless `keep_last_reissue` is set:
    then the later row in the file is kept (a reissued element set) and the earlier one is counted.
    """
    frame = pd.read_csv(path, dtype={"OBJECT_NAME": str, "OBJECT_ID": str})
    frame[NUMERIC] = frame[NUMERIC].apply(pd.to_numeric)
    frame["EPOCH"] = pd.to_datetime(frame["EPOCH"], format="ISO8601", utc=True)
    if frame[NUMERIC + KEY].isna().any().any() or not np.isfinite(frame[NUMERIC]).all().all():
        raise ValueError(f"missing or non-finite element in {path}")
    if not ((frame.MEAN_MOTION > 0) & frame.ECCENTRICITY.between(0, 1, "left")).all():
        raise ValueError(f"element out of range in {path}")
    unique = frame.drop_duplicates()
    if keep_last_reissue:
        unique = unique.drop_duplicates(KEY, keep="last")
    if unique.duplicated(KEY).any():
        raise ValueError(f"conflicting records for one object and epoch in {path}")
    frame_out = unique.assign(retrieved=retrieved).reset_index(drop=True)
    return frame_out, len(frame) - len(unique)


def latest_in_band(frames: list[pd.DataFrame], low_km: float, high_km: float) -> pd.DataFrame:
    """Newest element set per object, restricted to the altitude band."""
    latest = pd.concat(frames).sort_values("EPOCH").drop_duplicates("NORAD_CAT_ID", keep="last")
    return latest[band_mask(latest, low_km, high_km)].reset_index(drop=True)
