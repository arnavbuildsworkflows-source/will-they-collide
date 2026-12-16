"""SGP4 propagation of OMM records to TEME position (km) and velocity (km/s)."""

import numpy as np
import pandas as pd
from sgp4 import omm
from sgp4.api import SGP4_ERRORS, Satrec

JD_UNIX_EPOCH = 2440587.5


def satrec(record: pd.Series) -> Satrec:
    fields = record.to_dict()
    fields["EPOCH"] = record["EPOCH"].strftime("%Y-%m-%dT%H:%M:%S.%f")
    sat = Satrec()
    omm.initialize(sat, fields)
    return sat


def julian(times: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """Split Julian date (whole, fraction) for UTC times."""
    seconds = times.as_unit("ns").asi8 / 1e9
    days, rest = np.divmod(seconds, 86400.0)
    return JD_UNIX_EPOCH + days, rest / 86400.0


def states(sat: Satrec, times: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    error, r, v = sat.sgp4_array(*julian(times))
    if error.any():
        code = int(error[error != 0][0])
        raise ValueError(f"SGP4 error {code} for {sat.satnum}: {SGP4_ERRORS.get(code)}")
    return r, v
