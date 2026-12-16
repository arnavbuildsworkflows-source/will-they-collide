import numpy as np
import pandas as pd
import pytest
from fixtures_omm import row, write

from will_they_collide.events import find_events
from will_they_collide.load import read_omm
from will_they_collide.propagate import satrec, states


def test_crossing_planes_meet_twice_per_revolution(tmp_path):
    # SYNTHETIC: equal circular orbits in different planes, both at the shared node at epoch
    rows = [row(1, raan=0, m=0, inc=60.0), row(2, raan=0, m=0, inc=100.0)]
    elements, _ = read_omm(write(tmp_path / "x.csv", *rows), pd.Timestamp("2026-01-01", tz="UTC"))
    start = pd.Timestamp("2025-12-31T23:30:00Z")
    found = find_events(elements, start, duration_s=3600, threshold_km=5.0)
    first = found.iloc[(found.tca - elements.EPOCH.iloc[0]).abs().argmin()]
    assert (first.id1, first.id2) == (1, 2)
    # independent reference: brute force on a 1 ms grid. J2 makes radii differ by a few km
    grid = first.tca + pd.to_timedelta(np.arange(-2000, 2001), unit="ms")
    r1, r2 = (states(satrec(record), grid)[0] for _, record in elements.iterrows())
    separation = np.linalg.norm(r1 - r2, axis=1)
    assert first.miss_km == pytest.approx(separation.min(), abs=1e-3)
    assert first.miss_km < 5.0
    assert abs((first.tca - elements.EPOCH.iloc[0]).total_seconds()) < 30
    # speed of a circular orbit ~7.46 km/s; planes 40 degrees apart: 2 v sin(20 deg)
    assert first.rel_speed_kms == pytest.approx(5.1, abs=0.1)
