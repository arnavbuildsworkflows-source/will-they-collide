"""SYNTHETIC inputs for the offline demonstration. Nothing here is observed data."""

import numpy as np
import pandas as pd
from riskcore.mc import stream

EPOCH = pd.Timestamp("2026-01-01T00:00:00Z")
PAIRS = 20


def elements() -> pd.DataFrame:
    """Pairs of circular orbits that meet at a shared node shortly after the epoch.

    Inclinations i and 180 - i give equal J2 radius offsets, so each pair passes closely.
    """
    rows = []
    for k in range(PAIRS):
        for side, (inclination, anomaly) in enumerate([(80.0, 0.0), (100.0, 0.003 * k)]):
            rows.append(
                {
                    "OBJECT_NAME": f"SYNTHETIC-{k}-{side}", "OBJECT_ID": "2000-001A", "EPOCH": EPOCH,
                    "MEAN_MOTION": 14.3, "ECCENTRICITY": 0.001, "INCLINATION": inclination,
                    "RA_OF_ASC_NODE": 9.0 * k, "ARG_OF_PERICENTER": 0.0, "MEAN_ANOMALY": anomaly,
                    "EPHEMERIS_TYPE": 0, "CLASSIFICATION_TYPE": "U",
                    "NORAD_CAT_ID": 100001 + 2 * k + side, "ELEMENT_SET_NO": 999,
                    "REV_AT_EPOCH": 1, "BSTAR": 0.0, "MEAN_MOTION_DOT": 0.0, "MEAN_MOTION_DDOT": 0.0,
                }
            )
    return pd.DataFrame(rows)


def residual_history(n: int = 4000) -> pd.DataFrame:
    """Gaussian forecast residuals (km) with standard deviations 0.5, 1.5, 0.5."""
    rng = stream(1, "demo_residuals")
    errors = rng.standard_normal((n, 3)) * [0.5, 1.5, 0.5]
    return pd.DataFrame(errors, columns=["radial", "along", "cross"]).assign(
        id=0,
        newer=pd.date_range(EPOCH - pd.Timedelta(days=200), periods=n, freq="1h"),
        lead_days=np.resize(np.linspace(0.01, 1.0, 50), n),
        manoeuvre=False,
    )
