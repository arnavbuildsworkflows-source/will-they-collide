import numpy as np
import pandas as pd
import pytest

from will_they_collide.propagate import satrec, states

# Catalogue 00005 from the SGP4 verification set (Vallado et al. 2006, AIAA 2006-6753),
# written as OMM fields. TLE epoch 00179.78495062 is 2000-06-27T18:50:19.733568 UTC.
VANGUARD = pd.Series(
    {
        "OBJECT_ID": "1958-002B", "EPOCH": pd.Timestamp("2000-06-27T18:50:19.733568Z"),
        "MEAN_MOTION": 10.82419157, "ECCENTRICITY": 0.1859667, "INCLINATION": 34.2682,
        "RA_OF_ASC_NODE": 348.7242, "ARG_OF_PERICENTER": 331.7664, "MEAN_ANOMALY": 19.3264,
        "EPHEMERIS_TYPE": 0, "CLASSIFICATION_TYPE": "U", "NORAD_CAT_ID": 5,
        "ELEMENT_SET_NO": 475, "REV_AT_EPOCH": 41366, "BSTAR": 0.28098e-4,
        "MEAN_MOTION_DOT": 0.00000023, "MEAN_MOTION_DDOT": 0.0,
    }
)
PUBLISHED = {
    0: ([7022.46529266, -1400.08296755, 0.03995155], [1.893841015, 6.405893759, 4.534807250]),
    360: ([-7154.03120202, -3783.17682504, -3536.19412294], [4.741887409, -4.151817765, -2.093935425]),
}


@pytest.mark.parametrize("minutes", [0, 360])
def test_matches_published_vector(minutes):
    when = VANGUARD.EPOCH + pd.Timedelta(minutes=minutes)
    r, v = states(satrec(VANGUARD), pd.DatetimeIndex([when]))
    np.testing.assert_allclose(r[0], PUBLISHED[minutes][0], atol=1e-4)  # km
    np.testing.assert_allclose(v[0], PUBLISHED[minutes][1], atol=1e-7)  # km/s


def test_library_error_raises():
    bad = VANGUARD.copy()
    bad["MEAN_MOTION"] = 18.0  # semi-major axis below the Earth's radius
    with pytest.raises(ValueError, match="SGP4"):
        states(satrec(bad), pd.DatetimeIndex([bad.EPOCH]))
