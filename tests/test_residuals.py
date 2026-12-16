import numpy as np
import pandas as pd
import pytest
from fixtures_omm import row, write

from will_they_collide.load import read_omm
from will_they_collide.residuals import residuals, ric_basis

NOW = pd.Timestamp("2026-02-01", tz="UTC")


def load(tmp_path, *rows):
    return read_omm(write(tmp_path / "x.csv", *rows), NOW)[0]


def test_ric_basis_axes():
    basis = ric_basis(np.array([7000.0, 0, 0]), np.array([0, 7.5, 0]))
    np.testing.assert_allclose(basis, np.eye(3), atol=1e-12)


def test_newer_set_ahead_in_anomaly_gives_negative_along_track(tmp_path):
    # SYNTHETIC: one second apart, newer mean anomaly 0.01 deg ahead of pure mean motion
    n, ahead = 14.3, 0.01
    old = row(n=n, epoch="2026-01-01T00:00:00.000000", m=0.0)
    new = row(n=n, epoch="2026-01-01T00:00:01.000000", m=n * 360 / 86400 + ahead)
    result = residuals(load(tmp_path, old, new))
    a = (398600.8 / (n * 2 * np.pi / 86400) ** 2) ** (1 / 3)
    assert len(result) == 1
    assert result.along.iloc[0] == pytest.approx(-a * np.radians(ahead), rel=0.02)
    assert abs(result.radial.iloc[0]) < 0.05 and abs(result.cross.iloc[0]) < 0.05
    assert result.lead_days.iloc[0] == pytest.approx(1 / 86400)


def test_lead_limit_and_manoeuvre_exclusion(tmp_path):
    rows = [
        row(epoch="2026-01-01T00:00:00.000000", n=14.3),
        row(epoch="2026-01-02T00:00:00.000000", n=14.29),  # a changes by about 3 km
        row(epoch="2026-01-20T00:00:00.000000", n=14.3),  # beyond 7 days
    ]
    result = residuals(load(tmp_path, *rows))
    assert list(result.manoeuvre) == [True]


def test_a_pair_that_cannot_be_propagated_is_counted_not_fatal(tmp_path, monkeypatch):
    import will_they_collide.residuals as module

    rows = [row(epoch=f"2026-01-0{d}T00:00:00.000000") for d in (1, 2, 3)]
    history = load(tmp_path, *rows)
    real = module.states

    def fail_oldest(sat, times):
        if sat.jdsatepoch + sat.jdsatepochF < 2461042 and len(times) and times[0].day == 3:
            raise ValueError("SGP4 error 6")
        return real(sat, times)

    monkeypatch.setattr(module, "states", fail_oldest)
    result = residuals(history)
    assert len(result) == 2 and result.attrs["pairs_not_propagated"] == 1
